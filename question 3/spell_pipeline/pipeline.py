"""End-to-end orchestration for the modular Hindi spell pipeline.

This module wires together loading, indexing, classification, optional context
fetching, evaluation, and output writing into a single `run_pipeline` flow.
"""

import json
import time
from pathlib import Path

import pandas as pd

from .classification import assign_review_bucket, candidate_for_retranscription, classify_word, compute_priority_score
from .config import DEFAULT_MANIFEST_CSV, DEFAULT_OUTPUT_DIR, DEFAULT_WORDS_XLSX
from .evaluation import add_evaluation_columns, build_evaluation_summary, build_metrics, build_reason_summary, build_retranscription_candidates, build_review_sample
from .indexing import build_segment_index, maybe_fetch_segment_context
from .io_utils import load_unique_words, write_outputs
from .normalization import normalize_token


def build_parser(parser_cls):
    parser = parser_cls(description="Classify Hindi unique words into correct/incorrect spelling buckets.")
    parser.add_argument("--words-xlsx", default=str(DEFAULT_WORDS_XLSX))
    parser.add_argument("--manifest-csv", default=str(DEFAULT_MANIFEST_CSV))
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    parser.add_argument("--sample-refs-per-word", type=int, default=3)
    parser.add_argument("--fetch-context", action="store_true")
    parser.add_argument("--fetch-word-limit", type=int, default=50)
    parser.add_argument("--fetch-per-word-limit", type=int, default=2)
    parser.add_argument("--request-timeout-sec", type=float, default=15.0)
    parser.add_argument("--random-seed", type=int, default=42)
    return parser


def run_pipeline(args) -> dict:
    started = time.time()
    words_path = Path(args.words_xlsx)
    manifest_path = Path(args.manifest_csv) if args.manifest_csv else None
    output_dir = Path(args.output_dir)

    words = load_unique_words(words_path)
    corpus_counts, sample_refs, manifest_stats = build_segment_index(manifest_path, args.sample_refs_per_word)

    audit_rows = []
    for original_word in words:
        normalized_word = normalize_token(original_word)
        verdict = classify_word(original_word, normalized_word, corpus_counts)
        refs = sample_refs.get(normalized_word, [])
        audit_rows.append(
            {
                "original_word": original_word,
                "normalized_word": normalized_word,
                "label": verdict.label,
                "confidence": verdict.confidence,
                "reason_code": verdict.reason_code,
                "suggested_correction": verdict.suggested_correction,
                "corpus_frequency": corpus_counts.get(normalized_word, 0),
                "example_segment_refs": json.dumps(refs, ensure_ascii=False),
            }
        )

    audit_df = pd.DataFrame(audit_rows)

    if args.fetch_context:
        flagged_words = audit_df[audit_df["label"] == "incorrect spelling"].sort_values(["confidence"], ascending=[False])["normalized_word"].dropna().astype(str).tolist()
        enriched_context = maybe_fetch_segment_context(flagged_words[: args.fetch_word_limit], sample_refs, args.fetch_per_word_limit, args.request_timeout_sec)
        if enriched_context:
            lookup = {word: json.dumps(refs, ensure_ascii=False) for word, refs in enriched_context.items()}
            audit_df["example_segment_refs"] = audit_df.apply(lambda row: lookup.get(row["normalized_word"], row["example_segment_refs"]), axis=1)

    audit_df = add_evaluation_columns(audit_df, assign_review_bucket, candidate_for_retranscription, compute_priority_score)
    labels_df = audit_df[["original_word", "label"]].rename(columns={"original_word": "word"})
    review_df = build_review_sample(audit_df, args.random_seed)
    reason_summary_df = build_reason_summary(audit_df)
    metrics = build_metrics(audit_df)
    evaluation_summary_df = build_evaluation_summary(metrics, reason_summary_df)
    annotation_df = review_df.copy()
    candidate_df = build_retranscription_candidates(audit_df)

    report = {
        "input_words_path": str(words_path),
        "manifest_path": str(manifest_path) if manifest_path else None,
        "total_words": int(len(labels_df)),
        "correct_spelling_count": int((labels_df["label"] == "correct spelling").sum()),
        "incorrect_spelling_count": int((labels_df["label"] == "incorrect spelling").sum()),
        "reason_code_breakdown": audit_df["reason_code"].value_counts().to_dict(),
        "manifest_stats": manifest_stats,
        "fetched_context": bool(args.fetch_context),
        "runtime_seconds": round(time.time() - started, 2),
        "current_classification_logic": {
            "incorrect_if": [
                "empty_or_punctuation_only",
                "script_or_numeric_noise",
                "runaway_or_repeated_noise",
                "duplicated_or_multiword_tokenization_artifact",
                "non_devanagari_residue",
                "invalid_devanagari_shape",
            ],
            "correct_if": [
                "frequent_in_corpus",
                "seen_multiple_times_in_corpus",
                "valid_hyphenated_compound",
                "plausible_transliteration",
                "possible_transliteration_or_name",
                "short_token_conservative_keep",
                "valid_devanagari_conservative_keep",
            ],
        },
    }

    write_outputs(output_dir, labels_df, audit_df, review_df, report, metrics, reason_summary_df, annotation_df, candidate_df, evaluation_summary_df)
    return {"report": report, "metrics": metrics, "output_dir": str(output_dir)}
