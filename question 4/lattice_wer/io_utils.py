"""Output writers for Question 4 result artifacts.

This file is necessary to centralize persistence of CSV, Markdown, and Excel
deliverables so the pipeline has one consistent export path.
"""

import json
from pathlib import Path

import pandas as pd


def write_outputs(output_dir: Path, wer_df: pd.DataFrame, segments_df: pd.DataFrame, changed_df: pd.DataFrame, slot_df: pd.DataFrame, report_md: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    wer_df.to_csv(output_dir / 'question4_wer_summary.csv', index=False, encoding='utf-8-sig')
    segments_df.to_csv(output_dir / 'question4_segment_audit.csv', index=False, encoding='utf-8-sig')
    changed_df.to_csv(output_dir / 'question4_changed_segments.csv', index=False, encoding='utf-8-sig')
    slot_df.to_csv(output_dir / 'question4_slot_audit.csv', index=False, encoding='utf-8-sig')
    (output_dir / 'question4_report.md').write_text(report_md, encoding='utf-8')
    with pd.ExcelWriter(output_dir / 'question4_results.xlsx', engine='openpyxl') as writer:
        wer_df.to_excel(writer, index=False, sheet_name='wer_summary')
        changed_df.to_excel(writer, index=False, sheet_name='changed_segments')
        slot_df.to_excel(writer, index=False, sheet_name='slot_audit')
        segments_df.to_excel(writer, index=False, sheet_name='segment_audit')
