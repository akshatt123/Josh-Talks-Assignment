"""Unit tests for evaluation metric calculations.

This test module checks derived metric logic on small synthetic dataframes,
including expected flag-rate behavior for mixed correct/incorrect labels.
"""

import pandas as pd

from spell_pipeline.evaluation import add_evaluation_columns, build_metrics


def test_metrics_flag_rate():
    df = pd.DataFrame([
        {"original_word": "a", "example_segment_refs": "[]", "label": "incorrect spelling", "confidence": 0.95, "reason_code": "non_lexical_token", "suggested_correction": "", "corpus_frequency": 0},
        {"original_word": "b", "example_segment_refs": "[]", "label": "correct spelling", "confidence": 0.70, "reason_code": "valid_devanagari_conservative_keep", "suggested_correction": "", "corpus_frequency": 0},
    ])
    df = add_evaluation_columns(df, lambda row: "high_conf_incorrect" if row["label"] == "incorrect spelling" else "low_conf_correct", lambda row: row["label"] == "incorrect spelling", lambda row: 1.0)
    metrics = build_metrics(df)
    assert metrics["flag_rate"] == 0.5
