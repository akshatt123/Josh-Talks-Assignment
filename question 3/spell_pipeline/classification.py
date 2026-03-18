"""Rule-based Hindi spelling classification helpers.

This module contains the decision logic that labels tokens as
`correct spelling` or `incorrect spelling`, plus helper utilities used
to assign review buckets and ranking priority for downstream QA.
"""

import re
from dataclasses import dataclass

from .config import CORPUS_FREQ_HIGH, CORPUS_FREQ_MED, NAME_LIKE_SUFFIXES, TRANSLITERATION_CHARS
from .normalization import has_invalid_devanagari_shape, is_devanagari_char, is_repeated_noise, normalize_token, raw_token_kind, split_inner_parts


@dataclass
class Classification:
    label: str
    confidence: float
    reason_code: str
    suggested_correction: str


def choose_suggestion(original: str, normalized: str, corpus_counts) -> str:
    if normalized and normalized != original:
        return normalized
    parts = split_inner_parts(normalized)
    if len(parts) == 1 and parts[0] != normalized:
        return parts[0]
    if len(parts) >= 2 and len(set(parts)) == 1:
        return parts[0]
    if normalized in corpus_counts:
        return normalized
    return ""


def classify_word(original_word: str, normalized_word: str, corpus_counts) -> Classification:
    kind = raw_token_kind(original_word)
    corpus_freq = corpus_counts.get(normalized_word, 0)

    if kind in {"empty", "punct_only"} or not normalized_word:
        return Classification("incorrect spelling", 0.99, "non_lexical_token", "")
    if kind in {"latin", "digit", "other_script", "mixed_devanagari_latin", "mixed_digit_devanagari"}:
        suggestion = choose_suggestion(original_word, normalized_word, corpus_counts)
        return Classification("incorrect spelling", 0.97, f"script_or_numeric_noise:{kind}", suggestion)
    if len(normalized_word) > 80:
        return Classification("incorrect spelling", 0.98, "runaway_repetition", choose_suggestion(original_word, normalized_word, corpus_counts))
    if is_repeated_noise(original_word):
        return Classification("incorrect spelling", 0.95, "repetition_or_tokenization_noise", choose_suggestion(original_word, normalized_word, corpus_counts))

    parts = split_inner_parts(original_word)
    if len(parts) >= 2:
        clean_parts = [normalize_token(part) for part in parts if normalize_token(part)]
        if len(clean_parts) >= 2:
            if all(sep not in original_word for sep in [",", ".", "_", "/"]) and any(sep in original_word for sep in ["-", "–", "—"]) and all(all(is_devanagari_char(ch) for ch in part) for part in clean_parts):
                return Classification("correct spelling", 0.9, "valid_hyphenated_compound", "")
            if len(set(clean_parts)) == 1:
                return Classification("incorrect spelling", 0.95, "duplicated_word_sequence", clean_parts[0])
            return Classification("incorrect spelling", 0.9, "multi_word_tokenization_artifact", " ".join(clean_parts[:4]))

    if any(sep in original_word for sep in ["-", "–", "—"]) and all(sep not in original_word for sep in [",", ".", "_", "/"]):
        clean_parts = [normalize_token(part) for part in re.split(r"[-–—]+", original_word) if normalize_token(part)]
        if len(clean_parts) >= 2 and all(all(is_devanagari_char(ch) for ch in part) for part in clean_parts):
            return Classification("correct spelling", 0.9, "valid_hyphenated_compound", "")

    if any(not is_devanagari_char(ch) for ch in normalized_word):
        return Classification("incorrect spelling", 0.94, "non_devanagari_residue", choose_suggestion(original_word, normalized_word, corpus_counts))
    if has_invalid_devanagari_shape(normalized_word):
        return Classification("incorrect spelling", 0.92, "invalid_devanagari_shape", choose_suggestion(original_word, normalized_word, corpus_counts))

    if corpus_freq >= CORPUS_FREQ_HIGH:
        return Classification("correct spelling", 0.98, "seen_frequently_in_corpus", "")
    if corpus_freq >= CORPUS_FREQ_MED:
        return Classification("correct spelling", 0.93, "seen_multiple_times_in_corpus", "")
    if len(normalized_word) <= 1:
        return Classification("correct spelling", 0.55, "short_token_conservative_keep", "")
    if any(ch in normalized_word for ch in TRANSLITERATION_CHARS):
        return Classification("correct spelling", 0.88, "plausible_devanagari_transliteration", "")
    if normalized_word.endswith(NAME_LIKE_SUFFIXES):
        return Classification("correct spelling", 0.74, "possible_transliteration_or_name", "")
    return Classification("correct spelling", 0.7, "valid_devanagari_conservative_keep", "")


def assign_review_bucket(row) -> str:
    if row["label"] == "incorrect spelling" and row["confidence"] >= 0.93:
        return "high_conf_incorrect"
    if row["label"] == "incorrect spelling":
        return "low_conf_incorrect"
    if row["reason_code"] in {"possible_transliteration_or_name", "plausible_devanagari_transliteration"}:
        return "transliteration_or_name"
    if any(key in row["reason_code"] for key in ["tokenization", "repetition", "non_lexical", "script_or_numeric_noise"]):
        return "artifact_or_noise"
    if row["confidence"] >= 0.93:
        return "high_conf_correct"
    return "low_conf_correct"


def candidate_for_retranscription(row) -> bool:
    return bool(row["label"] == "incorrect spelling" and row.get("context_ref_count", 0) > 0 and row["confidence"] >= 0.9)


def compute_priority_score(row) -> float:
    score = 0.0
    if row["label"] == "incorrect spelling":
        score += 100
    score += row["confidence"] * 100
    score += min(int(row.get("corpus_frequency", 0)), 25)
    score += min(int(row.get("context_ref_count", 0)) * 3, 15)
    if row.get("suggested_correction"):
        score += 5
    if candidate_for_retranscription(row):
        score += 20
    return round(score, 2)
