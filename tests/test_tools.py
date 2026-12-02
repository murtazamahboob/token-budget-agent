import pytest

from tokbudget.tools import TOOL_SPECS, calculate, lookup_sales, search_docs


def test_search_finds_orion_launch():
    result = search_docs("orion launch notes")
    assert "12 March" in result
    assert "49 dollars" in result


def test_search_no_match_is_short():
    assert search_docs("quantum zebras") == "No document matches that query."


def test_lookup_exact_figures():
    assert "1630" in lookup_sales("alpha", "march")
    assert "2100" in lookup_sales("north", "march")


def test_lookup_unknown_is_short():
    assert "No sales figure" in lookup_sales("delta", "march")


def test_calculate_addition_and_division():
    assert calculate("1200 + 1450 + 1630") == "1200 + 1450 + 1630 = 4280"
    assert calculate("10 / 4") == "10 / 4 = 2.5"


def test_calculate_rejects_code_and_bad_input():
    with pytest.raises(ValueError):
        calculate("__import__('os')")
    with pytest.raises(ValueError):
        calculate("1 / 0")
    with pytest.raises(ValueError):
        calculate("two plus two")


def test_every_tool_has_a_spec():
    assert set(TOOL_SPECS) == {"search_docs", "lookup_sales", "calculate"}
