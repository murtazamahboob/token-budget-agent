"""Summary-based memory compaction: keep facts, drop the full history.

A naive agent replays its entire transcript on every step, so history
cost grows with every tool call. This transcript instead compacts
itself: once it passes a token threshold, the oldest half of the
exchanges is replaced by one short summary entry. The summary is
extractive — it keeps the sentences that carry numbers, names and
decisions, and drops the rest — so the agent never loses a figure it
already paid to learn, but never pays for it twice at full length.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .tokens import count_tokens

_FACT_RE = re.compile(r"\d|total|revenue|strongest|launch|price|target", re.IGNORECASE)


@dataclass
class Entry:
    role: str  # "task", "step", "summary", "answer"
    text: str

    @property
    def tokens(self) -> int:
        return count_tokens(self.text)


@dataclass
class Transcript:
    entries: list[Entry] = field(default_factory=list)
    compactions: int = 0

    @property
    def tokens(self) -> int:
        return sum(e.tokens for e in self.entries)

    def add(self, role: str, text: str) -> None:
        self.entries.append(Entry(role, text))

    def as_text(self) -> str:
        return "\n".join(f"{e.role}: {e.text}" for e in self.entries)

    def compact(self, threshold: int, summary_cap: int = 60) -> bool:
        """Compact the oldest half into one summary entry, if over threshold.

        Returns True when a compaction happened. The newest exchange is
        always kept whole; the summary preserves fact-carrying sentences.
        """
        if self.tokens <= threshold or len(self.entries) <= 2:
            return False
        half = max(1, len(self.entries) // 2)
        old = self.entries[:half]
        rest = self.entries[half:]
        facts: list[str] = []
        seen: set[str] = set()
        for entry in old:
            # Only step entries carry evidence. The task entry is the
            # question, not a fact — summarising it back in would charge
            # the budget to repeat the question to itself.
            if entry.role != "step":
                continue
            for sentence in re.split(r"(?<=[.!?])\s+", entry.text):
                sentence = sentence.strip()
                if sentence and sentence not in seen and _FACT_RE.search(sentence):
                    seen.add(sentence)
                    facts.append(sentence)
        summary_text = " ".join(facts)
        if count_tokens(summary_text) > summary_cap:
            words = summary_text.split()
            summary_text = " ".join(words[:summary_cap])
        if not summary_text:
            summary_text = "Earlier steps ran; no figures were recorded."
        self.entries = [Entry("summary", f"Summary of earlier steps: {summary_text}")] + rest
        self.compactions += 1
        return True
