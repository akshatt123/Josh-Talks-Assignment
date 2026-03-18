# Outputs Folder Purpose

This file explains what each generated output is doing and why it is necessary.

- question4_wer_summary.csv: model-level baseline vs corrected WER table; necessary to quantify method impact.
- question4_changed_segments.csv: only segments where corrected reference differs from human text; necessary for focused review.
- question4_slot_audit.csv: per-change slot evidence (support, confidence, alternatives); necessary for auditability.
- question4_segment_audit.csv: full segment-level trace including lattice summary; necessary for debugging and reproducibility.
- question4_report.md: narrative methodology and final WER summary; necessary for submission-ready documentation.
- question4_results.xlsx: multi-sheet workbook combining core outputs; necessary for easier manual inspection.

Note: CSV/XLSX are strict data formats, so adding comment headers inside each file can break parsers. This README provides the requested file-level explanation safely.
