from tokbudget.memory import Transcript


def _long_transcript() -> Transcript:
    transcript = Transcript()
    transcript.add("task", "What is Alpha's total Q1 sales in units?")
    transcript.add("step", "Alpha sold 1200 units in January. The total so far is 1200.")
    transcript.add("step", "Alpha sold 1450 units in February. Revenue is growing.")
    transcript.add("step", "Alpha sold 1630 units in March. North sold 2100 units.")
    return transcript


def test_no_compaction_below_threshold():
    transcript = _long_transcript()
    before = transcript.tokens
    assert transcript.compact(threshold=10_000) is False
    assert transcript.tokens == before
    assert transcript.compactions == 0


def test_compaction_reduces_tokens_and_counts():
    transcript = _long_transcript()
    before = transcript.tokens
    assert transcript.compact(threshold=10) is True
    assert transcript.tokens < before
    assert transcript.compactions == 1
    assert transcript.entries[0].role == "summary"


def test_compaction_preserves_figures():
    transcript = _long_transcript()
    transcript.compact(threshold=10)
    summary = transcript.entries[0].text
    assert "1200" in summary
    # 2100 lives in the newest exchange, which is always kept whole.
    assert "2100" in transcript.entries[-1].text


def test_compaction_keeps_newest_exchange_whole():
    transcript = _long_transcript()
    transcript.compact(threshold=10)
    assert "1630" in transcript.entries[-1].text


def test_summary_is_capped():
    transcript = _long_transcript()
    transcript.compact(threshold=10, summary_cap=10)
    # cap (10 words of facts) + the 4-word "Summary of earlier steps:" prefix.
    assert len(transcript.entries[0].text.split()) <= 14
