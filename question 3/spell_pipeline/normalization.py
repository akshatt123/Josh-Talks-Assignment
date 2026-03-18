"""Token normalization and script-shape validation utilities.

This module standardizes raw tokens (Unicode cleanup, punctuation trimming),
detects token types, and validates Devanagari structure/noise patterns before
classification rules are applied.
"""

import re
import unicodedata
from typing import List

from .config import DEVANAGARI_END, DEVANAGARI_START, EDGE_PUNCT_CHARS, HALANT, NUKTA, PRIMARY_MATRAS

EDGE_PUNCT_RE = re.compile(rf"^[{re.escape(EDGE_PUNCT_CHARS)}]+|[{re.escape(EDGE_PUNCT_CHARS)}]+$")
PUNCT_ONLY_RE = re.compile(rf"^[{re.escape(EDGE_PUNCT_CHARS)}]+$")
INNER_SPLIT_RE = re.compile(r"[,;|/_]+|[.]{2,}|[।]{2,}|[-]{2,}")
MULTISPACE_RE = re.compile(r"\s+")
REPEATED_CHAR_RE = re.compile(r"(.)\1{3,}")
REPEATED_PAIR_RE = re.compile(r"(.{2,4})\1{3,}")


def is_devanagari_char(ch: str) -> bool:
    return DEVANAGARI_START <= ch <= DEVANAGARI_END


def normalize_token(token: str) -> str:
    token = "" if token is None else str(token)
    token = unicodedata.normalize("NFC", token)
    token = token.replace("\u200c", "").replace("\u200d", "")
    token = token.replace("\ufeff", "").replace("\xa0", " ")
    token = MULTISPACE_RE.sub(" ", token).strip()
    return EDGE_PUNCT_RE.sub("", token)


def raw_token_kind(token: str) -> str:
    token = "" if token is None else str(token)
    if not token.strip():
        return "empty"
    if PUNCT_ONLY_RE.fullmatch(token):
        return "punct_only"
    has_dev = any(is_devanagari_char(ch) for ch in token)
    has_latin = any(("A" <= ch <= "Z") or ("a" <= ch <= "z") for ch in token)
    has_digit = any(ch.isdigit() for ch in token)
    has_other_letter = any(ch.isalpha() and not is_devanagari_char(ch) and not (("A" <= ch <= "Z") or ("a" <= ch <= "z")) for ch in token)
    has_symbol = any((not ch.isalnum()) and not ch.isspace() and not is_devanagari_char(ch) for ch in token)
    if has_other_letter:
        return "other_script"
    if has_latin and has_dev:
        return "mixed_devanagari_latin"
    if has_latin:
        return "latin"
    if has_digit and has_dev:
        return "mixed_digit_devanagari"
    if has_digit:
        return "digit"
    if has_symbol:
        return "punctuated"
    if has_dev:
        return "devanagari"
    return "unknown"


def split_inner_parts(token: str) -> List[str]:
    return [part for part in INNER_SPLIT_RE.split(token) if part]


def is_combining_mark(ch: str) -> bool:
    return unicodedata.category(ch) in {"Mn", "Mc"}


def has_invalid_devanagari_shape(token: str) -> bool:
    if not token:
        return True
    if is_combining_mark(token[0]) or token[0] in PRIMARY_MATRAS or token[0] in {HALANT, NUKTA}:
        return True
    if token[-1] == HALANT:
        return True
    for ch in token:
        if not is_devanagari_char(ch):
            return True
    if re.search(r"[{}]{{2,}}".format(re.escape("".join(sorted(PRIMARY_MATRAS)))), token):
        return True
    if HALANT * 2 in token:
        return True
    if re.search(r"{}[{}]".format(re.escape(HALANT), re.escape("".join(sorted(PRIMARY_MATRAS)))), token):
        return True
    return False


def is_repeated_noise(token: str) -> bool:
    plain = re.sub(r"[\W_]+", "", token)
    if len(plain) >= 4 and REPEATED_CHAR_RE.search(plain):
        return True
    if len(plain) >= 8 and REPEATED_PAIR_RE.search(plain):
        return True
    parts = split_inner_parts(token)
    if len(parts) >= 3 and len(set(parts)) == 1:
        return True
    return False
