# outputs_modular file guide

This folder stores generated outputs from the modular Hindi spell pipeline.

- `hindi_spell_labels.csv`: final two-column deliverable (`word`, `label`).
- `hindi_spell_audit.csv`: detailed audit table with confidence, reason code, suggestions, and context refs.
- `hindi_spell_review_samples.csv`: stratified QA sample for human review.
- `hindi_spell_review_annotation.csv`: review template/table for reviewer labels and notes.
- `hindi_spell_reason_summary.csv`: grouped summary by reason code, label, and review bucket.
- `hindi_spell_retranscription_candidates.csv`: high-priority flagged items sorted for retranscription review.
- `hindi_spell_evaluation_summary.csv`: concise KPI-style evaluation summary rows.
- `hindi_spell_metrics.json`: machine-readable metric dictionary.
- `hindi_spell_report.json`: run metadata, counts, and runtime details.
- `hindi_spell_labels.xlsx`: multi-sheet workbook combining key outputs.

Note: comments cannot be added at the start of CSV/JSON/XLSX files without breaking their expected data format, so this README documents their purpose.
