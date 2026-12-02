"""The simulated model: fixed, documented output costs, no API call.

In a real deployment the agent calls a model and pays per output
token. Here the model is simulated with fixed costs so the whole
system runs offline and deterministically:

- ``STEP_TOKENS`` (32) — one short reasoning step: pick the next tool.
- ``FINAL_TOKENS`` (90) — the final answer, capped at the reserve.

These are *simulated* model costs, labelled as such in the report.
The budget guarantee does not depend on them being a vendor's real
prices — it depends on every spend, simulated or measured, going
through the same :class:`Budget` ledger.
"""

from __future__ import annotations

STEP_TOKENS = 32
FINAL_TOKENS = 90


def compose_answer(task: str, evidence: list[str], *, partial: bool = False) -> str:
    """Compose the final answer from the collected evidence lines."""
    lines = [e.strip() for e in evidence if e.strip()]
    if not lines:
        return (
            "I could not gather evidence within the token budget, so I have "
            "no answer to report. Raise the budget and retry."
        )
    body = " ".join(lines)
    prefix = (
        "Partial answer (budget ran out before all steps finished): "
        if partial
        else "Answer: "
    )
    return f"{prefix}{body}"
