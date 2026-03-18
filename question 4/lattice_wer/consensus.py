"""Consensus lattice construction and decoding logic.

This file is necessary because it builds per-segment vote structures from all
transcripts, scores competing alternatives, and outputs a corrected reference
with an auditable change log.
"""

import json
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Tuple

from .alignment import AlignmentStep, align_sequences, sequence_distance
from .config import ALL_COLUMNS, HIGH_CONF_MARGIN, HIGH_CONF_SUPPORT, MEDIUM_CONF_MARGIN, MEDIUM_CONF_SUPPORT, MODEL_COLUMNS, PIVOT_EQUIV_SIM
from .normalization import is_equivalent_phrase, phrase_key, phrase_similarity, tokenize, transliteration_equivalent


@dataclass
class AlternativeDecision:
    span_type: str
    start: int
    end: int
    chosen_phrase: str
    chosen_tokens: List[str]
    confidence_band: str
    score: float
    asr_support_count: int
    total_support_count: int
    human_support: bool
    pivot_support: bool
    competing_phrase: str
    competing_support_count: int
    reason: str
    alternatives: Dict[str, List[str]]


@dataclass
class SegmentConsensus:
    pivot_name: str
    pivot_tokens: List[str]
    corrected_tokens: List[str]
    human_tokens: List[str]
    change_log: List[dict]
    lattice_summary: dict


def choose_pivot(sequences: Dict[str, List[str]]) -> str:
    scores = {}
    for name, tokens in sequences.items():
        scores[name] = sum(sequence_distance(tokens, other_tokens) for other_name, other_tokens in sequences.items() if other_name != name)
    return min(scores, key=lambda name: (scores[name], 0 if name == "Human" else 1, name))


def _add_support(container: Dict[str, set], phrase: str, system_name: str) -> None:
    if phrase not in container:
        container[phrase] = set()
    container[phrase].add(system_name)


def _score_phrase(phrase: str, supporters: set, options: Dict[str, set], pivot_phrase: str) -> Tuple[float, int, int, bool, str, int]:
    asr_support = len([s for s in supporters if s in MODEL_COLUMNS])
    total_support = len(supporters)
    human_support = "Human" in supporters
    similarity = phrase_similarity(pivot_phrase.split(), phrase.split()) if pivot_phrase else 0.0
    translit = bool(pivot_phrase and phrase and transliteration_equivalent(pivot_phrase.split(), phrase.split()) and phrase != pivot_phrase)
    merge_split = bool(pivot_phrase and phrase and similarity >= PIVOT_EQUIV_SIM and phrase != pivot_phrase)
    competing_support = max((len(v) for k, v in options.items() if k != phrase), default=0)
    score = asr_support * 1.4 + total_support * 0.25 + similarity * 0.6 + (0.25 if translit or merge_split else 0.0) - competing_support * 0.35
    reason = "strong_model_agreement"
    if translit:
        reason = "transliteration_equivalence"
    elif merge_split:
        reason = "merge_split_or_spacing_equivalence"
    return score, asr_support, total_support, human_support, reason, competing_support


def _confidence_band(asr_support: int, margin: int, human_support: bool, reason: str, competing_support: int, equivalent_to_human: bool) -> str:
    if equivalent_to_human:
        return "low"
    if asr_support >= 5 and margin >= HIGH_CONF_MARGIN and not human_support and competing_support <= 2:
        return "high"
    if asr_support >= HIGH_CONF_SUPPORT and margin >= HIGH_CONF_MARGIN and not human_support and reason in {"transliteration_equivalence", "merge_split_or_spacing_equivalence"}:
        return "high"
    if asr_support >= HIGH_CONF_SUPPORT and margin >= HIGH_CONF_MARGIN and not human_support:
        return "medium"
    return "low"


def build_consensus_segment(raw_texts: Dict[str, str]) -> SegmentConsensus:
    sequences = {name: tokenize(text) for name, text in raw_texts.items()}
    pivot_name = choose_pivot(sequences)
    pivot_tokens = sequences[pivot_name]
    human_tokens = sequences["Human"]

    span_votes: Dict[Tuple[int, int], Dict[str, set]] = defaultdict(dict)
    insertion_votes: Dict[int, Dict[str, set]] = defaultdict(dict)

    for idx, token in enumerate(pivot_tokens):
        _add_support(span_votes[(idx, idx + 1)], token, pivot_name)

    for system_name, tokens in sequences.items():
        if system_name == pivot_name:
            continue
        for step in align_sequences(pivot_tokens, tokens):
            phrase = " ".join(tokens[step.hyp_start:step.hyp_end])
            if step.op in {"match", "split", "merge"}:
                _add_support(span_votes[(step.ref_start, step.ref_end)], phrase, system_name)
            elif step.op == "insert":
                _add_support(insertion_votes[step.ref_start], phrase, system_name)
            elif step.op == "delete":
                _add_support(span_votes[(step.ref_start, step.ref_end)], "", system_name)

    human_on_pivot = align_sequences(pivot_tokens, human_tokens)
    human_span_map = {(step.ref_start, step.ref_end): " ".join(human_tokens[step.hyp_start:step.hyp_end]) for step in human_on_pivot if step.op in {"match", "split", "merge"}}
    human_insertions = {step.ref_start: " ".join(human_tokens[step.hyp_start:step.hyp_end]) for step in human_on_pivot if step.op == "insert"}

    decisions: List[AlternativeDecision] = []

    for span, options in span_votes.items():
        pivot_phrase = " ".join(pivot_tokens[span[0]:span[1]])
        if pivot_phrase not in options:
            _add_support(options, pivot_phrase, pivot_name)
        best_phrase = None
        best_payload = None
        for phrase, supporters in options.items():
            payload = _score_phrase(phrase, supporters, options, pivot_phrase)
            if best_payload is None or payload[0] > best_payload[0]:
                best_phrase = phrase
                best_payload = payload
        if best_phrase is None:
            continue
        score, asr_support, total_support, human_support, reason, competing_support = best_payload
        human_phrase = human_span_map.get(span, pivot_phrase)
        equivalent_to_human = bool(human_phrase and best_phrase and is_equivalent_phrase(human_phrase.split(), best_phrase.split(), 0.98))
        confidence = _confidence_band(asr_support, asr_support - competing_support, human_support, reason, competing_support, equivalent_to_human)
        if confidence == "low":
            chosen_phrase = human_phrase
            chosen_reason = "kept_human_equivalent_variant" if equivalent_to_human else "kept_human_due_to_low_confidence"
        else:
            chosen_phrase = best_phrase
            chosen_reason = reason
        decisions.append(
            AlternativeDecision(
                span_type="span",
                start=span[0],
                end=span[1],
                chosen_phrase=chosen_phrase,
                chosen_tokens=[t for t in chosen_phrase.split() if t],
                confidence_band=confidence,
                score=round(score, 4),
                asr_support_count=asr_support,
                total_support_count=total_support,
                human_support=human_support,
                pivot_support=(pivot_name in options.get(best_phrase, set())),
                competing_phrase=max((k for k in options if k != best_phrase), key=lambda k: len(options[k]), default=""),
                competing_support_count=competing_support,
                reason=chosen_reason,
                alternatives={phrase: sorted(voters) for phrase, voters in options.items()},
            )
        )

    for position, options in insertion_votes.items():
        if position in human_insertions:
            _add_support(options, human_insertions[position], "Human")
        best_phrase = None
        best_payload = None
        for phrase, supporters in options.items():
            payload = _score_phrase(phrase, supporters, options, "")
            if best_payload is None or payload[0] > best_payload[0]:
                best_phrase = phrase
                best_payload = payload
        if best_phrase is None:
            continue
        score, asr_support, total_support, human_support, reason, competing_support = best_payload
        human_phrase = human_insertions.get(position, "")
        equivalent_to_human = bool(human_phrase and best_phrase and is_equivalent_phrase(human_phrase.split(), best_phrase.split(), 0.98))
        confidence = _confidence_band(asr_support, asr_support - competing_support, human_support, reason, competing_support, equivalent_to_human)
        chosen_phrase = best_phrase if confidence != "low" else human_phrase
        if human_phrase and all(token in {"\u0939\u092e\u094d\u092e", "\u0939\u092e\u092e", "\u0939\u094d\u092e\u094d\u092e", "\u0939\u092e\u092e\u092e", "\u0939\u092e\u092e\u094d"} for token in human_phrase.split()):
            omission_support = len(MODEL_COLUMNS) - asr_support
            if omission_support >= 4:
                chosen_phrase = ""
                confidence = "high"
                reason = "human_only_filler_insertion"
        if chosen_phrase or human_phrase:
            decisions.append(
                AlternativeDecision(
                    span_type="insertion",
                    start=position,
                    end=position,
                    chosen_phrase=chosen_phrase,
                    chosen_tokens=chosen_phrase.split(),
                    confidence_band=confidence,
                    score=round(score, 4),
                    asr_support_count=asr_support,
                    total_support_count=total_support,
                    human_support=human_support,
                    pivot_support=False,
                    competing_phrase=max((k for k in options if k != best_phrase), key=lambda k: len(options[k]), default=""),
                    competing_support_count=competing_support,
                    reason=(reason if confidence != "low" else "kept_human_due_to_low_confidence"),
                    alternatives={phrase: sorted(voters) for phrase, voters in options.items()},
                )
            )

    corrected_tokens: List[str] = []
    change_log: List[dict] = []
    insertion_by_pos = [d for d in decisions if d.span_type == "insertion"]
    span_by_start = {d.start: d for d in decisions if d.span_type == "span"}
    insert_map = defaultdict(list)
    for d in insertion_by_pos:
        insert_map[d.start].append(d)

    i = 0
    while i <= len(pivot_tokens):
        for ins in sorted(insert_map.get(i, []), key=lambda d: d.score, reverse=True):
            corrected_tokens.extend(ins.chosen_tokens)
            if ins.chosen_phrase or ins.reason == "human_only_filler_insertion":
                change_log.append({
                    "type": ins.span_type,
                    "position": i,
                    "chosen_phrase": ins.chosen_phrase,
                    "confidence_band": ins.confidence_band,
                    "score": ins.score,
                    "asr_support_count": ins.asr_support_count,
                    "human_support": ins.human_support,
                    "reason": ins.reason,
                    "alternatives": ins.alternatives,
                })
        if i == len(pivot_tokens):
            break
        decision = span_by_start.get(i)
        if decision is None:
            corrected_tokens.append(pivot_tokens[i])
            i += 1
            continue
        corrected_tokens.extend(decision.chosen_tokens)
        original_pivot_phrase = " ".join(pivot_tokens[decision.start:decision.end])
        human_phrase = human_span_map.get((decision.start, decision.end), original_pivot_phrase)
        if decision.chosen_phrase != human_phrase:
            change_log.append({
                "type": decision.span_type,
                "start": decision.start,
                "end": decision.end,
                "pivot_phrase": original_pivot_phrase,
                "human_phrase": human_phrase,
                "chosen_phrase": decision.chosen_phrase,
                "confidence_band": decision.confidence_band,
                "score": decision.score,
                "asr_support_count": decision.asr_support_count,
                "human_support": decision.human_support,
                "reason": decision.reason,
                "alternatives": decision.alternatives,
            })
        i = decision.end

    lattice_summary = {
        "pivot_name": pivot_name,
        "pivot_tokens": pivot_tokens,
        "human_tokens": human_tokens,
        "span_votes": {f"{a}:{b}": {k: sorted(v) for k, v in opts.items()} for (a, b), opts in span_votes.items()},
        "insertion_votes": {str(pos): {k: sorted(v) for k, v in opts.items()} for pos, opts in insertion_votes.items()},
        "decisions": [decision.__dict__ for decision in decisions],
        "change_log": change_log,
    }
    return SegmentConsensus(pivot_name, pivot_tokens, corrected_tokens, human_tokens, change_log, lattice_summary)
