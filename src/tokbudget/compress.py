"""Tool-call compression: shrink a tool result before it enters history.

A naive agent pastes every tool result into the prompt verbatim, so
the same document is paid for on every later step. This module does
three deterministic things, in order:

1. strip boilerplate lines (headers, repeated labels);
2. drop exact duplicate lines;
3. keep only the sentences most relevant to the query, up to a token cap.

Compression never invents text — it only selects and truncates. The
original result is kept in the step log, so the compression itself is
auditable.
"""

from __future__ import annotations

import re

from .tokens import count_tokens

_BOILERPLATE = ("note:", "source:", "retrieved:", "---")


def _sentences(text: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    return parts


def _relevance(sentence: str, query_words: set[str]) -> int:
    words = set(re.findall(r"[a-z0-9]+", sentence.lower()))
    score = len(words & query_words)
    # Facts are what the agent paid to learn: a sentence carrying a
    # figure is worth keeping even when it shares no query word
    # (e.g. "North sold 2100 units." for the query "regional sales").
    if re.search(r"\d", sentence):
        score += 2
    return score


def compress_tool_result(text: str, query: str, max_tokens: int) -> str:
    """Compress *text* to at most *max_tokens*, favouring *query* terms."""
    if not text:
        return ""
    if max_tokens <= 0:
        return ""
    # 1. strip boilerplate lines, 2. drop exact duplicates (keep order).
    lines: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.lower().startswith(_BOILERPLATE):
            continue
        if stripped in seen:
            continue
        seen.add(stripped)
        lines.append(stripped)
    cleaned = " ".join(lines)
    if count_tokens(cleaned) <= max_tokens:
        return cleaned
    # 3. relevance-ranked sentences, then restore original order.
    query_words = set(re.findall(r"[a-z0-9]+", query.lower()))
    query_words = {w for w in query_words if len(w) > 2}
    scored = [
        (idx, sent, _relevance(sent, query_words))
        for idx, sent in enumerate(_sentences(cleaned))
    ]
    # Highest relevance first; ties keep the earlier sentence.
    ranked = sorted(scored, key=lambda item: (-item[2], item[0]))
    kept: list[tuple[int, str]] = []
    total = 0
    for idx, sent, _score in ranked:
        cost = count_tokens(sent)
        if kept and total + cost > max_tokens:
            continue
        kept.append((idx, sent))
        total += cost
        if total >= max_tokens:
            break
    if not kept:
        # Even the best sentence is over the cap: truncate it by words.
        first = ranked[0][1] if ranked else cleaned
        words = first.split()
        kept_text = " ".join(words[: max(1, max_tokens)])
        return kept_text
    kept.sort(key=lambda item: item[0])
    return " ".join(sent for _idx, sent in kept)
