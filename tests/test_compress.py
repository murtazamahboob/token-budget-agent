from tokbudget.compress import compress_tool_result
from tokbudget.tokens import count_tokens

DOC = ("[sales-regions] Regional sales in March. North sold 2100 units. "
       "South sold 1750 units. East sold 1420 units. West sold 980 units. "
       "North is the strongest region in March.")


def test_under_cap_is_unchanged():
    assert compress_tool_result("Alpha sold 1200 units.", "alpha", 80) == "Alpha sold 1200 units."


def test_cap_is_enforced():
    compressed = compress_tool_result(DOC, "regional sales March", 20)
    assert count_tokens(compressed) <= 20


def test_figure_sentences_survive_compression():
    # "North sold 2100 units." shares no query word, but it carries the
    # figure the agent paid to learn — it must survive a tight cap.
    compressed = compress_tool_result(DOC, "regional sales March", 30)
    assert "2100" in compressed


def test_duplicate_lines_are_dropped():
    text = "Alpha sold 1200 units.\nAlpha sold 1200 units.\nBeta sold 900 units."
    compressed = compress_tool_result(text, "alpha", 80)
    assert compressed.count("Alpha sold 1200 units.") == 1


def test_boilerplate_lines_are_stripped():
    text = "Source: sales table\nAlpha sold 1200 units."
    assert compress_tool_result(text, "alpha", 80) == "Alpha sold 1200 units."


def test_empty_and_zero_cap():
    assert compress_tool_result("", "alpha", 40) == ""
    assert compress_tool_result(DOC, "regional", 0) == ""
