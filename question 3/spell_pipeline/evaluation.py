"""Evaluation and prioritization utilities for audit outputs.

This module adds derived columns (review buckets, priority, context counts),
builds QA samples, and computes summary metrics used to measure pipeline
quality and guide retranscription work.
"""

import json
import random

import pandas as pd

from .config import HIGH_CONF_THRESHOLD, REVIEW_SAMPLE_PER_BUCKET, STRONG_ARTIFACT_REASONS, TOP_RETRANSCRIPTION_CANDIDATES
from .indexing import count_impacted_segments


def _count_context_refs(value: str) -> int:
    try:
        refs = json.loads(value) if value else []
    except Exception:
        refs = []
    return len(refs)


def add_evaluation_columns(audit_df: pd.DataFrame, assign_review_bucket, candidate_for_retranscription, compute_priority_score) -> pd.DataFrame:
    audit_df = audit_df.copy()
    audit_df["context_ref_count"] = audit_df["example_segment_refs"].fillna("").apply(_count_context_refs)
    audit_df["review_bucket"] = audit_df.apply(assign_review_bucket, axis=1)
    audit_df["candidate_for_retranscription"] = audit_df.apply(candidate_for_retranscription, axis=1)
    audit_df["priority_score"] = audit_df.apply(compute_priority_score, axis=1)
    return audit_df


def build_review_sample(audit_df: pd.DataFrame, seed: int) -> pd.DataFrame:
    random.seed(seed)
    samples = []
    for bucket in ["high_conf_incorrect", "low_conf_incorrect", "high_conf_correct", "low_conf_correct", "transliteration_or_name", "artifact_or_noise"]:
        frame = audit_df[audit_df["review_bucket"] == bucket]
        if frame.empty:
            continue
        take = min(REVIEW_SAMPLE_PER_BUCKET, len(frame))
        sampled = frame.sample(n=take, random_state=seed).copy()
        sampled["review_label"] = ""
        sampled["review_notes"] = ""
        sampled["reviewer"] = ""
        samples.append(sampled)
    if not samples:
        return pd.DataFrame()
    return pd.concat(samples, ignore_index=True)


def build_reason_summary(audit_df: pd.DataFrame) -> pd.DataFrame:
    grouped = audit_df.groupby(["reason_code", "label", "review_bucket"], dropna=False).agg(
        count=("original_word", "size"),
        avg_confidence=("confidence", "mean"),
        avg_priority_score=("priority_score", "mean"),
        with_suggestion=("suggested_correction", lambda s: int(s.fillna("").astype(str).str.len().gt(0).sum())),
        with_context=("context_ref_count", lambda s: int((s > 0).sum())),
    ).reset_index()
    grouped["avg_confidence"] = grouped["avg_confidence"].round(4)
    grouped["avg_priority_score"] = grouped["avg_priority_score"].round(2)
    return grouped.sort_values(["count", "avg_confidence"], ascending=[False, False])


def _safe_ratio(numerator: int, denominator: int) -> float:
    return 0.0 if denominator == 0 else numerator / denominator


def build_metrics(audit_df: pd.DataFrame) -> dict:
    total = len(audit_df)
    incorrect = int((audit_df["label"] == "incorrect spelling").sum())
    high_conf_incorrect = int(((audit_df["label"] == "incorrect spelling") & (audit_df["confidence"] >= HIGH_CONF_THRESHOLD)).sum())
    suggestion_coverage = _safe_ratio(int(((audit_df["label"] == "incorrect spelling") & audit_df["suggested_correction"].fillna("").astype(str).str.len().gt(0)).sum()), incorrect)
    context_coverage = _safe_ratio(int(((audit_df["label"] == "incorrect spelling") & (audit_df["context_ref_count"] > 0)).sum()), incorrect)
    impacted_segments = count_impacted_segments(audit_df.loc[audit_df["candidate_for_retranscription"], "example_segment_refs"].tolist())
    top_candidates = audit_df.sort_values(["candidate_for_retranscription", "priority_score"], ascending=[False, False]).head(TOP_RETRANSCRIPTION_CANDIDATES)
    top_proxy_hits = int(top_candidates["reason_code"].isin(STRONG_ARTIFACT_REASONS).sum())
    return {
        "total_words": total,
        "correct_spelling_count": int((audit_df["label"] == "correct spelling").sum()),
        "incorrect_spelling_count": incorrect,
        "flag_rate": round(_safe_ratio(incorrect, total), 6),
        "high_conf_flag_rate": round(_safe_ratio(high_conf_incorrect, total), 6),
        "suggestion_coverage": round(suggestion_coverage, 6),
        "context_coverage": round(context_coverage, 6),
        "segment_impact_estimate": impacted_segments,
        "top_n_review_yield_proxy": round(_safe_ratio(top_proxy_hits, len(top_candidates)), 6),
        "confidence_band_distribution": {
            "lt_0_8": int((audit_df["confidence"] < 0.8).sum()),
            "0_8_to_0_9": int(((audit_df["confidence"] >= 0.8) & (audit_df["confidence"] < 0.9)).sum()),
            "gte_0_9": int((audit_df["confidence"] >= 0.9).sum()),
        },
        "review_bucket_distribution": audit_df["review_bucket"].value_counts().to_dict(),
        "reason_code_distribution": audit_df["reason_code"].value_counts().to_dict(),
        "candidate_for_retranscription_count": int(audit_df["candidate_for_retranscription"].sum()),
    }


def build_retranscription_candidates(audit_df: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "original_word",
        "normalized_word",
        "label",
        "confidence",
        "reason_code",
        "suggested_correction",
        "corpus_frequency",
        "context_ref_count",
        "priority_score",
        "review_bucket",
        "candidate_for_retranscription",
        "example_segment_refs",
    ]
    return audit_df[audit_df["candidate_for_retranscription"]].sort_values(["priority_score", "confidence"], ascending=[False, False])[cols]


def build_evaluation_summary(metrics: dict, reason_summary_df: pd.DataFrame) -> pd.DataFrame:
    rows = [
        {"metric": "total_words", "value": metrics["total_words"]},
        {"metric": "flag_rate", "value": metrics["flag_rate"]},
        {"metric": "high_conf_flag_rate", "value": metrics["high_conf_flag_rate"]},
        {"metric": "suggestion_coverage", "value": metrics["suggestion_coverage"]},
        {"metric": "context_coverage", "value": metrics["context_coverage"]},
        {"metric": "segment_impact_estimate", "value": metrics["segment_impact_estimate"]},
        {"metric": "top_n_review_yield_proxy", "value": metrics["top_n_review_yield_proxy"]},
        {"metric": "recommended_review_order", "value": "high_conf_incorrect -> artifact_or_noise -> transliteration_or_name -> low_conf_incorrect"},
        {"metric": "largest_reason_bucket", "value": reason_summary_df.iloc[0]["reason_code"] if not reason_summary_df.empty else ""},
    ]
    return pd.DataFrame(rows)
