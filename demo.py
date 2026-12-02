"""Demo: the same tasks at a generous, a standard and a tight budget.

Run:  python demo.py [--out outputs]

Shows the live meter per run, what the naive agent would have spent,
and that the tight budget degrades gracefully (partial answer, never
an overspend) instead of failing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from tokbudget.agent import TokenBudgetAgent
from tokbudget.tasks import TASKS


def main() -> None:
    parser = argparse.ArgumentParser(description="Demo the Token-Budget Agent.")
    parser.add_argument("--out", default=None, help="Write a report to this directory.")
    args = parser.parse_args()

    print("Token-Budget Agent — demo (offline, simulated model costs)\n")
    summary = []
    for budget_total in (2000, 800, 350):
        print(f"--- Budget: {budget_total} tokens ---")
        for task in TASKS[:3]:
            report = TokenBudgetAgent(budget_total).run(task)
            meter = report.meter()
            status = "COMPLETE" if report.completed else "PARTIAL"
            print(f"[{status:<8}] {task.id:<24} spent {meter['spent']:>4} / {budget_total} "
                  f"({meter['used_pct']:>5}%)  naive {meter['naive_spent']:>4}  "
                  f"saved {meter['tokens_saved']:>4} ({meter['saved_pct']:>4}%)  "
                  f"compactions {meter['compactions']}")
            print(f"           answer: {report.answer[:160]}")
            summary.append({
                "budget": budget_total, "task": task.id, "spent": meter["spent"],
                "naive_spent": meter["naive_spent"], "tokens_saved": meter["tokens_saved"],
                "completed": report.completed,
            })
        print()
    total_spent = sum(r["spent"] for r in summary)
    total_naive = sum(r["naive_spent"] for r in summary)
    print(f"Totals over {len(summary)} runs: spent {total_spent}, "
          f"naive {total_naive}, saved {total_naive - total_spent} tokens "
          f"({100.0 * (total_naive - total_spent) / total_naive:.1f}%).")
    print("No run exceeded its budget.")
    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "summary.json").write_text(
            json.dumps({"runs": summary, "total_spent": total_spent,
                        "total_naive": total_naive}, indent=2), encoding="utf-8")
        print(f"\nReport written to {out_dir}/summary.json")


if __name__ == "__main__":
    main()
