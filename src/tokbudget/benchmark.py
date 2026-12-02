"""Benchmark: every bundled task at three budgets.

Generous (2000) should complete everything. Standard (800) should
complete everything. Tight (350) should *not* overspend — tasks that
do not fit finish partial, with the shortfall stated in the report.
The benchmark scores each run against its ground-truth substring.
"""

from __future__ import annotations

from .agent import TokenBudgetAgent
from .tasks import TASKS

BUDGETS = (2000, 800, 350)


def run_benchmark(budgets: tuple[int, ...] = BUDGETS) -> list[dict]:
    rows: list[dict] = []
    for budget_total in budgets:
        for task in TASKS:
            report = TokenBudgetAgent(budget_total).run(task)
            rows.append({
                "budget": budget_total,
                "task": task.id,
                "completed": report.completed,
                "spent": report.spent,
                "naive_spent": report.naive_spent,
                "tokens_saved": report.tokens_saved,
                "saved_pct": report.saved_pct,
                "compactions": report.compactions,
                "answer_correct": task.expected in report.answer,
                "within_budget": report.spent <= budget_total,
            })
    return rows


def summarise(rows: list[dict]) -> dict:
    return {
        "runs": len(rows),
        "completed": sum(1 for r in rows if r["completed"]),
        "correct": sum(1 for r in rows if r["answer_correct"]),
        "within_budget": sum(1 for r in rows if r["within_budget"]),
        "total_spent": sum(r["spent"] for r in rows),
        "total_naive": sum(r["naive_spent"] for r in rows),
        "total_saved": sum(r["tokens_saved"] for r in rows),
    }
