## File Purpose

This file explains how to run Question 4 and why each module/output exists.
It is necessary as the quick-start and navigation guide for the folder.

# Question 4

Run:

```powershell
python "F:\Project\Josh talks Assignment 2\question 4\question4_lattice_wer.py"
```

Main outputs:
- `outputs/question4_report.md`
- `outputs/question4_wer_summary.csv`
- `outputs/question4_changed_segments.csv`
- `outputs/question4_slot_audit.csv`
- `outputs/question4_segment_audit.csv`
- `outputs/question4_results.xlsx`

Structure:
- `question4_lattice_wer.py`: thin wrapper
- `lattice_wer/config.py`: defaults and thresholds
- `lattice_wer/normalization.py`: normalization and equivalence helpers
- `lattice_wer/alignment.py`: dynamic-programming aligner and distances
- `lattice_wer/consensus.py`: consensus pivot, lattice votes, and decoding
- `lattice_wer/io_utils.py`: output writers
- `lattice_wer/pipeline.py`: end-to-end orchestration
