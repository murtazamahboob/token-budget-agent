import pytest

from tokbudget.tokens import count_tokens, estimate_cost_usd


def test_empty_is_zero():
    assert count_tokens("") == 0


def test_words_and_punctuation():
    assert count_tokens("hello world") == 2
    assert count_tokens("1200 + 1450 = 2650") == 5  # 3 numbers + 2 operators


def test_cost_math():
    assert estimate_cost_usd(1000, 2.0) == 2.0
    assert estimate_cost_usd(0, 2.0) == 0.0


def test_cost_rejects_negatives():
    with pytest.raises(ValueError):
        estimate_cost_usd(-1, 2.0)
    with pytest.raises(ValueError):
        estimate_cost_usd(10, -1.0)
