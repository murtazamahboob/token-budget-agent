"""Deterministic token estimation (stdlib only, no tokenizer download).

The estimator counts word-like runs and standalone punctuation marks —
the same estimator used by the sister projects Token Squeezer (#6) and
Semantic Prompt Cache (#25), so savings are comparable across the
token-efficiency series. It is labelled an *estimate* everywhere it is
reported; the agent never claims it is a vendor's exact count. What
matters for the budget guarantee is that every component — prompt,
tool output, history, model output — is measured with this one
estimator, so "never exceeds the budget" is checkable in tests.
"""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+|[^\sA-Za-z0-9]")


def count_tokens(text: str) -> int:
    """Estimate the token count of *text*."""
    if not text:
        return 0
    return len(_TOKEN_RE.findall(text))


def estimate_cost_usd(tokens: int, price_per_1k_usd: float) -> float:
    """Cost in USD for *tokens* at *price_per_1k_usd* dollars per 1k tokens."""
    if tokens < 0:
        raise ValueError("tokens must be >= 0")
    if price_per_1k_usd < 0:
        raise ValueError("price must be >= 0")
    return round(tokens / 1000.0 * price_per_1k_usd, 6)
