"""Input/output helpers for modular spell-classification artifacts.

This module loads input words from Excel and writes all pipeline deliverables
including labels, audit tables, review sheets, summaries, and metrics files.
"""

import json
from pathlib import Path
from typing import Dict, List

import pandas as pd


def load_unique_words(words_path: Path) -> List[str]:
    frame = pd.read_excel(words_path)
    if "word" not in frame.columns:
        raise ValueError(f"Expected a 'word' column in {words_path}")
    return [str(value) for value in frame["word"].tolist() if not pd.isna(value) and str(value).strip()]


def write_outputs(output_dir: Path, labels_df: pd.DataFrame, audit_df: pd.DataFrame, review_df: pd.DataFrame, report: Dict, metrics: Dict, reason_summary_df: pd.DataFrame, annotation_df: pd.DataFrame, candidate_df: pd.DataFrame, evaluation_summary_df: pd.DataFrame) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    labels_df.to_csv(output_dir / "hindi_spell_labels.csv", index=False, encoding="utf-8-sig")
    audit_df.to_csv(output_dir / "hindi_spell_audit.csv", index=False, encoding="utf-8-sig")
    review_df.to_csv(output_dir / "hindi_spell_review_samples.csv", index=False, encoding="utf-8-sig")
    reason_summary_df.to_csv(output_dir / "hindi_spell_reason_summary.csv", index=False, encoding="utf-8-sig")
    annotation_df.to_csv(output_dir / "hindi_spell_review_annotation.csv", index=False, encoding="utf-8-sig")
    candidate_df.to_csv(output_dir / "hindi_spell_retranscription_candidates.csv", index=False, encoding="utf-8-sig")
    evaluation_summary_df.to_csv(output_dir / "hindi_spell_evaluation_summary.csv", index=False, encoding="utf-8-sig")
    (output_dir / "hindi_spell_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "hindi_spell_metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    with pd.ExcelWriter(output_dir / "hindi_spell_labels.xlsx", engine="openpyxl") as writer:
        labels_df.to_excel(writer, index=False, sheet_name="labels")
        audit_df.to_excel(writer, index=False, sheet_name="audit")
        review_df.to_excel(writer, index=False, sheet_name="review_samples")
        reason_summary_df.to_excel(writer, index=False, sheet_name="reason_summary")
        annotation_df.to_excel(writer, index=False, sheet_name="review_annotation")
        candidate_df.to_excel(writer, index=False, sheet_name="retranscription")
        evaluation_summary_df.to_excel(writer, index=False, sheet_name="evaluation")
