## File Purpose

This report documents the method, WER outcomes, and produced artifacts.
It is necessary as a human-readable summary for assignment submission and QA.

# Question 4 Consensus-Pivot Lattice WER Report

## How the improved method solves the task

1. Build a consensus pivot per segment by choosing the transcript with minimum total distance to all others.
2. Align every transcript to that pivot with match, substitution, insertion, deletion, split, and merge transitions.
3. Store alternatives per slot/span and insertion position, along with supporting systems.
4. Score alternatives using model agreement, human support, similarity, transliteration/merge-split equivalence, and ambiguity penalty.
5. Decode a corrected reference using confidence bands instead of one hard rule.
6. Report strict baseline WER against the original human transcript and lattice-corrected WER against the decoded consensus reference.

## Theory for submission

### Construct a lattice that captures all valid transcription alternatives
A confusion network is used as a compact lattice. Each pivot-aligned slot stores all competing words or phrases proposed by the human and the ASR models. Split and merge alignment lets the lattice represent alternatives such as `सियाराम` vs `सिया राम` and `रक्षाबंधन` vs `रक्षा बंधन` without forcing a premature single-token decision.

### Handle insertions, deletions, and substitutions fairly
The method does not score every disagreement as a model error. Instead, insertions, deletions, substitutions, and split/merge mismatches are first represented inside the lattice. Equivalent or near-equivalent forms receive lower penalty, and filler-like insertions can be discounted in the corrected WER pass. This reduces unfair penalties when the human reference is the mistaken side of the mismatch.

### Decide when to trust model agreement over the reference
Human text is treated as one hypothesis, not absolute truth. For each slot/span, alternatives are scored by model support, whether the human supports them, similarity to the pivot, and ambiguity against competing paths. A confidence band is assigned: low-confidence slots keep the human wording, while medium/high-confidence consensus slots override it. This keeps corrections conservative and explainable.

## Alignment unit choice

Primary unit: word.
- WER is word-based.
- Most observed disagreements are insertions, deletions, substitutions, or split/merge tokenization differences.
- Word-level outputs remain auditable.

Secondary helper: character/subword similarity.
- Used only to detect transliteration and split/merge equivalence.

## WER summary

| model   |   baseline_wer |   corrected_wer |   wer_delta |   baseline_substitutions |   baseline_deletions |   baseline_insertions |   corrected_substitutions |   corrected_deletions |   corrected_insertions |
|:--------|---------------:|----------------:|------------:|-------------------------:|---------------------:|----------------------:|--------------------------:|----------------------:|-----------------------:|
| Model H |         0.0269 |          0.0257 |     -0.0012 |                       13 |                    4 |                     5 |                        13 |                     3 |                      5 |
| Model i |         0      |          0      |      0      |                        0 |                    0 |                     0 |                         0 |                     0 |                      0 |
| Model k |         0.0489 |          0.0379 |     -0.011  |                       19 |                    7 |                    14 |                        15 |                     3 |                     13 |
| Model l |         0.066  |          0.0551 |     -0.0109 |                       39 |                    9 |                     6 |                        35 |                     4 |                      6 |
| Model m |         0.1271 |          0.1016 |     -0.0255 |                       84 |                   19 |                     1 |                        74 |                     9 |                      0 |
| Model n |         0.0807 |          0.0636 |     -0.017  |                       52 |                    9 |                     5 |                        44 |                     4 |                      4 |

Changed segments: 1 / 46

## Deliverables produced
- `question4_wer_summary.csv`
- `question4_changed_segments.csv`
- `question4_slot_audit.csv`
- `question4_segment_audit.csv`