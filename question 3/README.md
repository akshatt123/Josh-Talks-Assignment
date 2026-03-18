# Hindi Spell Classification Pipeline

Run the classifier:

```powershell
python hindi_spell_classifier.py --output-dir outputs
```

Optional context fetch smoke test:

```powershell
python hindi_spell_classifier.py --output-dir outputs_fetch --fetch-context --fetch-word-limit 10 --fetch-per-word-limit 1
```

## Structure
- `hindi_spell_classifier.py`: thin compatibility wrapper
- `spell_pipeline/config.py`: thresholds and defaults
- `spell_pipeline/normalization.py`: Unicode, punctuation, script checks
- `spell_pipeline/indexing.py`: manifest/context indexing
- `spell_pipeline/classification.py`: rule-based baseline classifier
- `spell_pipeline/evaluation.py`: metrics, review sets, candidate ranking
- `spell_pipeline/io_utils.py`: file loading and output writing
- `spell_pipeline/pipeline.py`: end-to-end orchestration

## Current classification logic
Incorrect spelling when the word is clearly noise, mixed-script corruption, tokenization artifact, repetition artifact, non-Devanagari residue, or invalid Devanagari shape.

Correct spelling when it survives those checks and is frequent in corpus, seen multiple times, a valid hyphenated compound, a plausible transliteration/name-like form, a short conservative keep, or a general valid-looking Devanagari token.

## Outputs
Legacy outputs preserved:
- `hindi_spell_labels.csv`
- `hindi_spell_labels.xlsx`
- `hindi_spell_audit.csv`
- `hindi_spell_review_samples.csv`
- `hindi_spell_report.json`

New evaluation outputs:
- `hindi_spell_metrics.json`
- `hindi_spell_reason_summary.csv`
- `hindi_spell_review_annotation.csv`
- `hindi_spell_retranscription_candidates.csv`
- `hindi_spell_evaluation_summary.csv`
