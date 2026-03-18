"""Unit tests for normalization and Devanagari shape checks.

These tests cover token cleanup, token-kind detection, and a basic valid
Devanagari-form check used by downstream classification rules.
"""

from spell_pipeline.normalization import has_invalid_devanagari_shape, normalize_token, raw_token_kind


def test_normalize_token_strips_edges():
    assert normalize_token("है,") == "है"


def test_raw_token_kind_digit():
    assert raw_token_kind("100.0") == "digit"


def test_valid_devanagari_shape():
    assert has_invalid_devanagari_shape("है") is False
