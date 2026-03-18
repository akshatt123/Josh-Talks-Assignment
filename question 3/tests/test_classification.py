"""Unit tests for core token classification behavior.

These tests verify representative rule outcomes, including noisy numeric
tokens being flagged incorrect and frequent valid tokens being kept correct.
"""

from collections import Counter

from spell_pipeline.classification import classify_word


def test_classify_noise_as_incorrect():
    verdict = classify_word("100.0", "100.0", Counter())
    assert verdict.label == "incorrect spelling"


def test_classify_frequent_word_as_correct():
    verdict = classify_word("है", "है", Counter({"है": 10}))
    assert verdict.label == "correct spelling"
