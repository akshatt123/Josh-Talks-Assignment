"""Text normalization and token-equivalence helpers.

This file is necessary to standardize transcript text, map transliteration
variants to canonical forms, and compute phrase similarity used by alignment
and consensus scoring.
"""

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Sequence

from .config import FILLER_KEYS, LATIN_TO_CANONICAL, PUNCT_TRANSLATION, TOKEN_TO_CANONICAL


def normalize_text(text: str) -> str:
    text = "" if text is None else str(text)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u200c", "").replace("\u200d", "")
    text = text.translate(PUNCT_TRANSLATION)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> list[str]:
    text = normalize_text(text)
    return [token for token in text.split(" ") if token]


def simplify_token(token: str) -> str:
    token = unicodedata.normalize("NFC", token)
    token = token.lower()
    token = token.replace("ड़", "ड़").replace("ढ़", "ढ़")
    token = token.replace("क़", "क").replace("ख़", "ख").replace("ग़", "ग").replace("ज़", "ज").replace("फ़", "फ")
    token = token.replace("ॉ", "ो").replace("ॅ", "े")
    token = re.sub(r"[़्ँंः]", "", token)
    return token


def canonical_token(token: str) -> str:
    base = token.strip().lower()
    if base in LATIN_TO_CANONICAL:
        return LATIN_TO_CANONICAL[base]
    if token in TOKEN_TO_CANONICAL:
        return TOKEN_TO_CANONICAL[token]
    simple = simplify_token(token)
    for known, canonical in TOKEN_TO_CANONICAL.items():
        if simplify_token(known) == simple:
            return canonical
    return simple


def phrase_key(tokens: Sequence[str]) -> str:
    return " ".join(canonical_token(token) for token in tokens)


def joined_phrase_key(tokens: Sequence[str]) -> str:
    return "".join(canonical_token(token) for token in tokens)


def phrase_similarity(a_tokens: Sequence[str], b_tokens: Sequence[str]) -> float:
    if not a_tokens and not b_tokens:
        return 1.0
    if not a_tokens or not b_tokens:
        return 0.0
    a_key = phrase_key(a_tokens)
    b_key = phrase_key(b_tokens)
    if a_key == b_key:
        return 1.0
    if joined_phrase_key(a_tokens) == joined_phrase_key(b_tokens):
        return 0.98
    return SequenceMatcher(None, joined_phrase_key(a_tokens), joined_phrase_key(b_tokens)).ratio()


def is_equivalent_phrase(a_tokens: Sequence[str], b_tokens: Sequence[str], threshold: float = 0.98) -> bool:
    return phrase_similarity(a_tokens, b_tokens) >= threshold


def transliteration_equivalent(a_tokens: Sequence[str], b_tokens: Sequence[str]) -> bool:
    return phrase_key(a_tokens) == phrase_key(b_tokens)


def is_filler(token: str) -> bool:
    key = canonical_token(token)
    return key in FILLER_KEYS or simplify_token(token) in FILLER_KEYS
