"""Corpus indexing and context enrichment helpers.

This module builds token frequency counts and sample segment references from
the manifest, optionally fetches remote segment context, and estimates how
many unique segments are impacted by flagged words.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pandas as pd
import requests

from .normalization import normalize_token


def build_segment_index(manifest_path: Optional[Path], sample_refs_per_word: int) -> Tuple[Counter, Dict[str, List[dict]], Dict[str, int]]:
    counts: Counter = Counter()
    refs: Dict[str, List[dict]] = defaultdict(list)
    stats = {"rows_seen": 0, "rows_with_text": 0, "tokens_indexed": 0}
    if not manifest_path or not manifest_path.exists():
        return counts, refs, stats

    for chunk in pd.read_csv(manifest_path, usecols=["recording_id", "text", "source_transcription_url"], chunksize=2000):
        stats["rows_seen"] += len(chunk)
        for row in chunk.itertuples(index=False):
            text = getattr(row, "text", None)
            if not isinstance(text, str) or not text.strip():
                continue
            stats["rows_with_text"] += 1
            recording_id = getattr(row, "recording_id", None)
            source_url = getattr(row, "source_transcription_url", None)
            for raw in text.split():
                normalized = normalize_token(raw)
                if not normalized:
                    continue
                counts[normalized] += 1
                stats["tokens_indexed"] += 1
                if len(refs[normalized]) < sample_refs_per_word:
                    refs[normalized].append(
                        {
                            "recording_id": None if pd.isna(recording_id) else int(recording_id),
                            "source_transcription_url": None if pd.isna(source_url) else str(source_url),
                            "text_snippet": text[:220],
                        }
                    )
    return counts, refs, stats


def maybe_fetch_segment_context(focus_words: Sequence[str], sample_refs: Dict[str, List[dict]], per_word_limit: int, timeout_sec: float) -> Dict[str, List[dict]]:
    enriched: Dict[str, List[dict]] = defaultdict(list)
    for word in focus_words:
        seen_urls = set()
        urls = []
        for ref in sample_refs.get(word, []):
            url = ref.get("source_transcription_url")
            if url and url not in seen_urls:
                urls.append(url)
                seen_urls.add(url)
        for url in urls[:per_word_limit]:
            try:
                response = requests.get(url, timeout=timeout_sec)
                response.raise_for_status()
                payload = response.json()
            except Exception:
                continue
            if not isinstance(payload, list):
                continue
            for segment in payload:
                text = segment.get("text")
                if not isinstance(text, str):
                    continue
                segment_tokens = {normalize_token(part) for part in text.split()}
                if word in segment_tokens:
                    enriched[word].append(
                        {
                            "start": segment.get("start"),
                            "end": segment.get("end"),
                            "speaker_id": segment.get("speaker_id"),
                            "text": text,
                            "source_transcription_url": url,
                        }
                    )
                    break
    return enriched


def count_impacted_segments(example_segment_refs: Sequence[str]) -> int:
    segments = set()
    for item in example_segment_refs:
        try:
            refs = json.loads(item) if isinstance(item, str) and item else []
        except Exception:
            refs = []
        for ref in refs:
            key = (ref.get("recording_id"), ref.get("source_transcription_url"), ref.get("start"), ref.get("end"))
            if any(part is not None for part in key):
                segments.add(key)
    return len(segments)
