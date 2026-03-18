"""End-to-end orchestration for consensus-pivot lattice WER.

This file is necessary because it coordinates input loading, consensus decode,
strict/lattice WER computation, report generation, and output export.
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from .alignment import WERResult
from .config import ALL_COLUMNS, INPUT_XLSX, MODEL_COLUMNS, OUTPUT_DIR, PIVOT_EQUIV_SIM
from .consensus import build_consensus_segment
from .io_utils import write_outputs
from .normalization import is_filler, phrase_similarity, tokenize


def build_parser(parser_cls):
    parser = parser_cls(description='Consensus-pivot lattice WER for Question 4.')
    parser.add_argument('--input-xlsx', default=str(INPUT_XLSX))
    parser.add_argument('--output-dir', default=str(OUTPUT_DIR))
    return parser


def wer_details_strict(ref_tokens, hyp_tokens) -> WERResult:
    n, m = len(ref_tokens), len(hyp_tokens)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
        back[i][0] = 'D'
    for j in range(1, m + 1):
        dp[0][j] = j
        back[0][j] = 'I'
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if phrase_similarity([ref_tokens[i - 1]], [hyp_tokens[j - 1]]) >= PIVOT_EQUIV_SIM:
                dp[i][j] = dp[i - 1][j - 1]
                back[i][j] = 'M'
                continue
            sub = dp[i - 1][j - 1] + 1
            delete = dp[i - 1][j] + 1
            insert = dp[i][j - 1] + 1
            best = min(sub, delete, insert)
            dp[i][j] = best
            back[i][j] = 'S' if best == sub else ('D' if best == delete else 'I')
    i, j = n, m
    subs = dels = ins = 0
    while i > 0 or j > 0:
        op = back[i][j]
        if op in {'M', 'S'}:
            if op == 'S':
                subs += 1
            i -= 1
            j -= 1
        elif op == 'D':
            dels += 1
            i -= 1
        elif op == 'I':
            ins += 1
            j -= 1
        else:
            break
    return WERResult(dp[n][m], subs, dels, ins, n)


def wer_details_lattice(ref_tokens, hyp_tokens) -> WERResult:
    n, m = len(ref_tokens), len(hyp_tokens)
    inf = 10 ** 9
    dp = [[inf] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            cur = dp[i][j]
            if cur == inf:
                continue
            if i < n and j < m:
                if phrase_similarity([ref_tokens[i]], [hyp_tokens[j]]) >= PIVOT_EQUIV_SIM and cur <= dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = cur
                    back[i + 1][j + 1] = 'M'
                elif cur + 1 < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = cur + 1
                    back[i + 1][j + 1] = 'S'
            if i < n:
                delete_cost = 0 if is_filler(ref_tokens[i]) else 1
                if cur + delete_cost < dp[i + 1][j]:
                    dp[i + 1][j] = cur + delete_cost
                    back[i + 1][j] = 'FD' if delete_cost == 0 else 'D'
            if j < m:
                insert_cost = 0 if is_filler(hyp_tokens[j]) else 1
                if cur + insert_cost < dp[i][j + 1]:
                    dp[i][j + 1] = cur + insert_cost
                    back[i][j + 1] = 'FI' if insert_cost == 0 else 'I'
            if i < n and j + 1 < m and phrase_similarity([ref_tokens[i]], hyp_tokens[j:j + 2]) >= PIVOT_EQUIV_SIM and cur <= dp[i + 1][j + 2]:
                dp[i + 1][j + 2] = cur
                back[i + 1][j + 2] = 'M12'
            if i + 1 < n and j < m and phrase_similarity(ref_tokens[i:i + 2], [hyp_tokens[j]]) >= PIVOT_EQUIV_SIM and cur <= dp[i + 2][j + 1]:
                dp[i + 2][j + 1] = cur
                back[i + 2][j + 1] = 'M21'
    i, j = n, m
    subs = dels = ins = 0
    while i > 0 or j > 0:
        op = back[i][j]
        if op == 'M':
            i -= 1
            j -= 1
        elif op == 'S':
            subs += 1
            i -= 1
            j -= 1
        elif op == 'D':
            dels += 1
            i -= 1
        elif op == 'I':
            ins += 1
            j -= 1
        elif op == 'FD':
            i -= 1
        elif op == 'FI':
            j -= 1
        elif op == 'M12':
            i -= 1
            j -= 2
        elif op == 'M21':
            i -= 2
            j -= 1
        else:
            break
    return WERResult(dp[n][m], subs, dels, ins, n)


def build_report(wer_df: pd.DataFrame, changed_count: int, total_segments: int) -> str:
    lines = [
        '# Question 4 Consensus-Pivot Lattice WER Report',
        '',
        '## How the improved method solves the task',
        '',
        '1. Build a consensus pivot per segment by choosing the transcript with minimum total distance to all others.',
        '2. Align every transcript to that pivot with match, substitution, insertion, deletion, split, and merge transitions.',
        '3. Store alternatives per slot/span and insertion position, along with supporting systems.',
        '4. Score alternatives using model agreement, human support, similarity, transliteration/merge-split equivalence, and ambiguity penalty.',
        '5. Decode a corrected reference using confidence bands instead of one hard rule.',
        '6. Report strict baseline WER against the original human transcript and lattice-corrected WER against the decoded consensus reference.',
        '',
        '## Theory for submission',
        '',
        '### Construct a lattice that captures all valid transcription alternatives',
        'A confusion network is used as a compact lattice. Each pivot-aligned slot stores all competing words or phrases proposed by the human and the ASR models. Split and merge alignment lets the lattice represent alternatives such as `सियाराम` vs `सिया राम` and `रक्षाबंधन` vs `रक्षा बंधन` without forcing a premature single-token decision.',
        '',
        '### Handle insertions, deletions, and substitutions fairly',
        'The method does not score every disagreement as a model error. Instead, insertions, deletions, substitutions, and split/merge mismatches are first represented inside the lattice. Equivalent or near-equivalent forms receive lower penalty, and filler-like insertions can be discounted in the corrected WER pass. This reduces unfair penalties when the human reference is the mistaken side of the mismatch.',
        '',
        '### Decide when to trust model agreement over the reference',
        'Human text is treated as one hypothesis, not absolute truth. For each slot/span, alternatives are scored by model support, whether the human supports them, similarity to the pivot, and ambiguity against competing paths. A confidence band is assigned: low-confidence slots keep the human wording, while medium/high-confidence consensus slots override it. This keeps corrections conservative and explainable.',
        '',
        '## Alignment unit choice',
        '',
        'Primary unit: word.',
        '- WER is word-based.',
        '- Most observed disagreements are insertions, deletions, substitutions, or split/merge tokenization differences.',
        '- Word-level outputs remain auditable.',
        '',
        'Secondary helper: character/subword similarity.',
        '- Used only to detect transliteration and split/merge equivalence.',
        '',
        '## WER summary',
        '',
        wer_df.to_markdown(index=False),
        '',
        f'Changed segments: {changed_count} / {total_segments}',
        '',
        '## Deliverables produced',
        '- `question4_wer_summary.csv`',
        '- `question4_changed_segments.csv`',
        '- `question4_slot_audit.csv`',
        '- `question4_segment_audit.csv`',
    ]
    return '\n'.join(lines)


def run_pipeline(args):
    df = pd.read_excel(Path(args.input_xlsx))
    segment_rows = []
    slot_rows = []
    totals = {model: {'baseline_distance': 0, 'baseline_ref_length': 0, 'corrected_distance': 0, 'corrected_ref_length': 0, 'baseline_s': 0, 'baseline_d': 0, 'baseline_i': 0, 'corrected_s': 0, 'corrected_d': 0, 'corrected_i': 0} for model in MODEL_COLUMNS}

    for idx, row in df.iterrows():
        raw_texts = {name: row[name] for name in ALL_COLUMNS}
        consensus = build_consensus_segment(raw_texts)
        normalized = {name: tokenize(row[name]) for name in ALL_COLUMNS}
        segment_record = {
            'segment_index': idx + 1,
            'segment_url_link': row['segment_url_link'],
            'pivot_name': consensus.pivot_name,
            'pivot_text': ' '.join(consensus.pivot_tokens),
            'human_raw': row['Human'],
            'human_normalized': ' '.join(consensus.human_tokens),
            'corrected_reference': ' '.join(consensus.corrected_tokens),
            'reference_changed': 'yes' if consensus.human_tokens != consensus.corrected_tokens else 'no',
            'change_log': json.dumps(consensus.change_log, ensure_ascii=False),
            'lattice_summary': json.dumps(consensus.lattice_summary, ensure_ascii=False),
        }
        for model in MODEL_COLUMNS:
            baseline = wer_details_strict(consensus.human_tokens, normalized[model])
            corrected = wer_details_lattice(consensus.corrected_tokens, normalized[model])
            totals[model]['baseline_distance'] += baseline.distance
            totals[model]['baseline_ref_length'] += baseline.ref_length
            totals[model]['corrected_distance'] += corrected.distance
            totals[model]['corrected_ref_length'] += corrected.ref_length
            totals[model]['baseline_s'] += baseline.substitutions
            totals[model]['baseline_d'] += baseline.deletions
            totals[model]['baseline_i'] += baseline.insertions
            totals[model]['corrected_s'] += corrected.substitutions
            totals[model]['corrected_d'] += corrected.deletions
            totals[model]['corrected_i'] += corrected.insertions
            segment_record[f'{model}_baseline_wer'] = round(baseline.wer, 4)
            segment_record[f'{model}_corrected_wer'] = round(corrected.wer, 4)
        segment_rows.append(segment_record)
        for change in consensus.change_log:
            slot_rows.append({
                'segment_index': idx + 1,
                'segment_url_link': row['segment_url_link'],
                'pivot_name': consensus.pivot_name,
                'change_type': change.get('type'),
                'start': change.get('start', change.get('position')),
                'end': change.get('end', change.get('position')),
                'pivot_phrase': change.get('pivot_phrase', ''),
                'human_phrase': change.get('human_phrase', ''),
                'chosen_phrase': change.get('chosen_phrase', ''),
                'confidence_band': change.get('confidence_band', ''),
                'score': change.get('score', ''),
                'asr_support_count': change.get('asr_support_count', ''),
                'human_support': change.get('human_support', ''),
                'reason': change.get('reason', ''),
                'alternatives': json.dumps(change.get('alternatives', {}), ensure_ascii=False),
            })

    segments_df = pd.DataFrame(segment_rows)
    changed_df = segments_df[segments_df['reference_changed'] == 'yes'][['segment_index', 'segment_url_link', 'pivot_name', 'pivot_text', 'human_normalized', 'corrected_reference', 'change_log']]
    slot_df = pd.DataFrame(slot_rows)

    wer_rows = []
    for model, t in totals.items():
        baseline = t['baseline_distance'] / max(t['baseline_ref_length'], 1)
        corrected = t['corrected_distance'] / max(t['corrected_ref_length'], 1)
        wer_rows.append({
            'model': model,
            'baseline_wer': round(baseline, 4),
            'corrected_wer': round(corrected, 4),
            'wer_delta': round(corrected - baseline, 4),
            'baseline_substitutions': t['baseline_s'],
            'baseline_deletions': t['baseline_d'],
            'baseline_insertions': t['baseline_i'],
            'corrected_substitutions': t['corrected_s'],
            'corrected_deletions': t['corrected_d'],
            'corrected_insertions': t['corrected_i'],
        })
    wer_df = pd.DataFrame(wer_rows).sort_values('model')
    report = build_report(wer_df, int((segments_df['reference_changed'] == 'yes').sum()), len(segments_df))
    write_outputs(Path(args.output_dir), wer_df, segments_df, changed_df, slot_df, report)
    return wer_df, segments_df, changed_df, slot_df
