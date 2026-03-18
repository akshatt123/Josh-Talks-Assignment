# Josh Talks Assignment 2 - Results Summary

## Q1. Whisper Fine-Tuning Data Preparation

- Loaded the provided dataset and inspected schema fields needed for ASR training (recording IDs, duration, audio URLs, transcription URLs).
- Fixed broken storage links by rewriting original dataset URLs into the required `upload_goai` format.
- Downloaded transcription JSON per selected recording and reconstructed full transcripts by concatenating timestamped segments in chronological order.
- Downloaded matching audio and converted all files to Whisper-ready format: 16 kHz, mono WAV.
- Applied light transcript normalization (mainly whitespace cleanup) while preserving Hindi/Devanagari text.
- Built a structured dataframe of audio-text pairs (one row per training sample).
- Converted the dataframe to Hugging Face Dataset format and cast the audio column for direct Whisper feature extraction.
- Transformed audio-text pairs into Whisper training features by extracting audio input features and tokenizing transcript labels.
- Prepared final training-ready batches with proper label padding and padding-token masking for stable fine-tuning loss.

## Q2. Disfluency Detection and Audio Clipping

- **How disfluencies were detected:**
	Used the provided disfluency list as the primary reference and matched transcript segments to 5 target categories using strict phrase-level rules. Broad substring matching was avoided, ambiguous short terms were filtered, matches were scored by strength, and the strongest disfluency was kept per segment unless multiple strong disfluencies were clearly present.

- **How audio clips were created:**
	Used `start` and `end` timestamps from transcription JSON for each detected segment, extracted exact spans from full recordings, and saved them as separate `.wav` clips.

- **Preprocessing/normalization applied:**
	Rewrote broken storage URLs into working format, normalized transcript spacing/punctuation, lightly normalized disfluency lexicon for matching, and removed weak/highly ambiguous matches to improve precision.

- Google Sheet (results):
	https://docs.google.com/spreadsheets/d/1k9cIZngrcRiiyDU2FcG54qiQpSnM6lh75br-ksukb0Q/edit?usp=sharing

- Clipped audio folder:
	https://drive.google.com/drive/folders/1H33zpTPozM_2quxRoaK8aZ6YUSpOUcTh?usp=sharing

- Clip naming/path format:
	`/content/drive/MyDrive/disfluency_clips_clipped/recording_id_startTime_endTime.wav`

- Drive structure note:
	The Drive contains folder `disfluency_clips_clipped`, and clips are saved as `/recording_id_startTime_endTime.wav` inside it.

## Q3. Hindi Spell Classification Summary

- Total words: **177,508**
- Correct spelling count: **166,827**
- Incorrect spelling count: **10,681**

- Google Sheet (unique words with correct/incorrect labels):
	https://docs.google.com/spreadsheets/d/1MEBOSeRnXgbzZIJR1wZmZxG1igu2b1381ZcL98TUF-I/edit?usp=sharing

## Q4. Lattice-Based WER and Reference Correction

### Lattice Construction

To capture valid transcription alternatives, outputs are represented as a word-level confusion network (compact lattice). For each segment, the human transcript and all ASR outputs are normalized so punctuation/formatting differences do not dominate alignment.

Instead of anchoring directly to the human reference, a consensus pivot transcript is selected: the hypothesis with the smallest total edit distance to all others. This reduces bias when the human transcript is noisy.

Each system output is aligned to the pivot via dynamic programming. Alignment supports substitutions, insertions, deletions, and split/merge mappings (for example, one token to two tokens). Each pivot position becomes a lattice slot of competing alternatives and supporting systems. Insertions are represented in insertion slots between pivot positions.

### Fair Handling of Insertions, Deletions, and Substitutions

In standard WER, human reference text is treated as always correct. That is unsafe when the human transcript may contain errors. Here, mismatches are first treated as candidate disagreements inside the lattice rather than immediate ASR errors.

Substitutions use graded similarity, not strict exact matching. Near-equivalent normalized/transliterated forms are treated as near matches. Split/merge cases (for example, `सियाराम` vs `सिया राम`) use low penalties when character sequence is effectively the same.

Insertions and deletions are also represented as competing lattice paths. A mismatch is counted against a model only after deciding whether it is likely an ASR error or a human-reference issue.

Two evaluation scores are reported:

- Strict baseline WER against original human transcript
- Lattice-corrected WER against decoded consensus reference

### When Model Agreement Overrides Human Reference

The human transcript is treated as one hypothesis, not absolute truth. But simple majority voting is avoided because multiple models can agree on the same wrong output.

Each lattice alternative is scored using:

- Number of ASR models supporting it
- Human-reference support
- Similarity to pivot
- Split/merge consistency
- Transliteration equivalence
- Ambiguity from competing alternatives

Each slot is assigned a confidence band (low/medium/high). Low-confidence cases retain human wording. Medium/high-confidence cases may override human text only when model-supported alternatives are clearly stronger and human alternatives are weak/isolated.

### Alignment Unit Choice

Primary unit: **word-level alignment**.

Why this choice:

- WER is word-level by definition.
- Most differences in this dataset are word insertions, deletions, substitutions, and split/merge cases.
- Word-level alignment is easier to audit and explain in confusion-network output.
- Pure subword alignment is less interpretable for final reporting, while phrase-level alignment is too coarse.

To improve robustness, a secondary character/subword equivalence layer is added to handle cases like:

- `सियाराम` vs `सिया राम`
- `रक्षाबंधन` vs `रक्षा बंधन`
- Devanagari transliterations vs Latin spellings of the same spoken English word

Final method: **word-level alignment with subword-aware equivalence support**.

### Q4 Model-Wise WER Results


| model   |   baseline_wer |   corrected_wer |   wer_delta |
| :---    |      :---:     |      :---:      |    :---:    |
| Model H |         0.0269 |          0.0257 |     -0.0012 |
| Model i |         0      |          0      |      0      |
| Model k |         0.0489 |          0.0379 |     -0.011  |
| Model l |         0.066  |          0.0551 |     -0.0109 |
| Model m |         0.1271 |          0.1016 |     -0.0255 |
| Model n |         0.0807 |          0.0636 |     -0.017  |