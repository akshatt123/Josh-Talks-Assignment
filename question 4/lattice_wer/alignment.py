"""Alignment primitives for strict and lattice-aware token comparison.

This file is necessary because the pipeline depends on dynamic-programming
alignment steps and distance scoring to compute WER and support consensus
decisions across split, merge, insertion, and substitution cases.
"""

from dataclasses import dataclass
from typing import List, Sequence, Tuple

from .config import MERGE_SPLIT_SIM, PIVOT_EQUIV_SIM, SUB_LOW_COST_SIM, SUB_MED_COST_SIM, SUB_SOFT_SIM
from .normalization import phrase_similarity


@dataclass
class AlignmentStep:
    op: str
    ref_start: int
    ref_end: int
    hyp_start: int
    hyp_end: int


@dataclass
class WERResult:
    distance: int
    substitutions: int
    deletions: int
    insertions: int
    ref_length: int

    @property
    def wer(self) -> float:
        return 0.0 if self.ref_length == 0 else self.distance / self.ref_length


def substitution_cost(a_tokens: Sequence[str], b_tokens: Sequence[str]) -> float:
    similarity = phrase_similarity(a_tokens, b_tokens)
    if similarity >= PIVOT_EQUIV_SIM:
        return 0.0
    if similarity >= SUB_LOW_COST_SIM:
        return 0.15
    if similarity >= SUB_MED_COST_SIM:
        return 0.35
    if similarity >= SUB_SOFT_SIM:
        return 0.60
    return 1.0


def align_sequences(ref_tokens: List[str], hyp_tokens: List[str]) -> List[AlignmentStep]:
    n = len(ref_tokens)
    m = len(hyp_tokens)
    inf = float("inf")
    dp = [[inf] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0

    for i in range(n + 1):
        for j in range(m + 1):
            cur = dp[i][j]
            if cur == inf:
                continue
            if i < n and j < m:
                cost = cur + substitution_cost([ref_tokens[i]], [hyp_tokens[j]])
                if cost < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = cost
                    back[i + 1][j + 1] = ("match", 1, 1)
            if i < n:
                cost = cur + 1.0
                if cost < dp[i + 1][j]:
                    dp[i + 1][j] = cost
                    back[i + 1][j] = ("delete", 1, 0)
            if j < m:
                cost = cur + 1.0
                if cost < dp[i][j + 1]:
                    dp[i][j + 1] = cost
                    back[i][j + 1] = ("insert", 0, 1)
            if i < n and j + 1 < m:
                sim = phrase_similarity([ref_tokens[i]], hyp_tokens[j:j + 2])
                if sim >= MERGE_SPLIT_SIM:
                    cost = cur + (1.0 - sim)
                    if cost < dp[i + 1][j + 2]:
                        dp[i + 1][j + 2] = cost
                        back[i + 1][j + 2] = ("split", 1, 2)
            if i + 1 < n and j < m:
                sim = phrase_similarity(ref_tokens[i:i + 2], [hyp_tokens[j]])
                if sim >= MERGE_SPLIT_SIM:
                    cost = cur + (1.0 - sim)
                    if cost < dp[i + 2][j + 1]:
                        dp[i + 2][j + 1] = cost
                        back[i + 2][j + 1] = ("merge", 2, 1)

    steps: List[AlignmentStep] = []
    i, j = n, m
    while i > 0 or j > 0:
        step = back[i][j]
        if step is None:
            raise RuntimeError(f"Alignment backtrace failed at {(i, j)}")
        op, di, dj = step
        steps.append(AlignmentStep(op, i - di, i, j - dj, j))
        i -= di
        j -= dj
    steps.reverse()
    return steps


def sequence_distance(ref_tokens: List[str], hyp_tokens: List[str]) -> float:
    return sum(
        substitution_cost(ref_tokens[s.ref_start:s.ref_end], hyp_tokens[s.hyp_start:s.hyp_end]) if s.op in {"match", "split", "merge"} else 1.0
        for s in align_sequences(ref_tokens, hyp_tokens)
    )
