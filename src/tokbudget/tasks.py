"""Bundled tasks with ground truth, so runs are scored, not vibes.

Each task carries an explicit plan — the tool calls needed to answer
it — because the point of this project is *budgeting*, not guessing
which tool to call. The agent's planner derives the same plans from
keywords for arbitrary tasks (see :func:`plan_for`); the bundled
tasks pin the plan down so the benchmark is reproducible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PRODUCTS = ("alpha", "beta", "gamma")
MONTHS = ("january", "february", "march")


@dataclass
class Task:
    id: str
    prompt: str
    plan: list[dict]  # each: {"tool": ..., "args": {...}}
    expected: str  # substring the final answer must contain
    kind: str = "general"


TASKS: list[Task] = [
    Task(
        id="alpha-q1-total",
        prompt="What is Alpha's total Q1 sales in units? Add January, February and March sales together.",
        plan=[
            {"tool": "lookup_sales", "args": {"product": "alpha", "month": "january"}},
            {"tool": "lookup_sales", "args": {"product": "alpha", "month": "february"}},
            {"tool": "lookup_sales", "args": {"product": "alpha", "month": "march"}},
            {"tool": "calculate", "args": {"expression": "{alpha_january} + {alpha_february} + {alpha_march}"}},
        ],
        expected="4280",
        kind="total",
    ),
    Task(
        id="strongest-region-march",
        prompt="Which region sold the most units in March, and how many?",
        plan=[
            {"tool": "search_docs", "args": {"query": "regional sales March"}},
            {"tool": "lookup_sales", "args": {"product": "north", "month": "march"}},
        ],
        expected="2100",
        kind="compare",
    ),
    Task(
        id="orion-launch-summary",
        prompt="Summarise the Project Orion launch: date, price and first-month target.",
        plan=[
            {"tool": "search_docs", "args": {"query": "orion launch notes"}},
            {"tool": "search_docs", "args": {"query": "orion specifications"}},
        ],
        expected="12 March",
        kind="summary",
    ),
    Task(
        id="orion-deep-dive",
        prompt="Deep dive on Project Orion: launch, specs, pricing and support topics.",
        plan=[
            {"tool": "search_docs", "args": {"query": "orion launch notes"}},
            {"tool": "search_docs", "args": {"query": "orion specifications"}},
            {"tool": "search_docs", "args": {"query": "pricing alpha beta gamma"}},
            {"tool": "search_docs", "args": {"query": "support topics battery charging"}},
        ],
        expected="Orion",
        kind="summary",
    ),
]

BY_ID = {t.id: t for t in TASKS}


def plan_for(prompt: str) -> list[dict]:
    """Derive a tool plan for an arbitrary prompt from keywords."""
    text = prompt.lower()
    if "total" in text or "sum" in text or "add" in text:
        product = next((p for p in PRODUCTS if p in text), "alpha")
        return [
            {"tool": "lookup_sales", "args": {"product": product, "month": m}}
            for m in MONTHS
        ] + [
            {"tool": "calculate", "args": {
                "expression": " + ".join(
                    f"{{{product}_{m}}}" for m in MONTHS
                )
            }}
        ]
    if "strongest" in text or "most" in text or "region" in text:
        return [
            {"tool": "search_docs", "args": {"query": "regional sales March"}},
            {"tool": "lookup_sales", "args": {"product": "north", "month": "march"}},
        ]
    if "orion" in text:
        return [
            {"tool": "search_docs", "args": {"query": "orion launch notes"}},
            {"tool": "search_docs", "args": {"query": "orion specifications"}},
        ]
    return [{"tool": "search_docs", "args": {"query": prompt}}]
