"""CLI: ``tokbudget run`` / ``tokbudget benchmark`` / ``tokbudget meter``."""

from __future__ import annotations

import argparse
import json
import sys

from .agent import TokenBudgetAgent, run_task
from .benchmark import run_benchmark, summarise
from .tasks import BY_ID


def _print_report(report) -> None:
    meter = report.meter()
    print(f"Task: {report.task_id}")
    print(f"Budget: {meter['budget']} tokens  |  Spent: {meter['spent']}  |  "
          f"Remaining: {meter['remaining']}  |  Used: {meter['used_pct']}%")
    print(f"Naive cost: {meter['naive_spent']} tokens  |  Saved: "
          f"{meter['tokens_saved']} ({meter['saved_pct']}%)  |  "
          f"Compactions: {meter['compactions']}")
    print(f"Status: {'COMPLETE' if report.completed else 'PARTIAL — budget ran out'}")
    print(f"Answer: {report.answer}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tokbudget", description="Token-Budget Agent — multi-step work under a hard token budget.")
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Run one task under a token budget.")
    run_p.add_argument("--task", help="Bundled task id (e.g. alpha-q1-total).")
    run_p.add_argument("--prompt", help="Arbitrary prompt (keyword planner).")
    run_p.add_argument("--budget", type=int, default=800, help="Hard token budget (default 800).")
    run_p.add_argument("--json", action="store_true", help="Print the meter as JSON.")

    bench_p = sub.add_parser("benchmark", help="Run all tasks at 2000 / 800 / 350 tokens.")
    bench_p.add_argument("--json", action="store_true", help="Print rows as JSON.")

    args = parser.parse_args(argv)
    if args.command == "run":
        if args.task:
            if args.task not in BY_ID:
                print(f"unknown task: {args.task} (try: {', '.join(BY_ID)})", file=sys.stderr)
                return 2
            report = TokenBudgetAgent(args.budget).run(BY_ID[args.task])
        elif args.prompt:
            report = run_task(args.prompt, args.budget)
        else:
            print("give --task or --prompt", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(report.meter(), indent=2))
        else:
            _print_report(report)
        return 0
    if args.command == "benchmark":
        rows = run_benchmark()
        if args.json:
            print(json.dumps({"rows": rows, "summary": summarise(rows)}, indent=2))
            return 0
        print("budget  task                    spent  naive  saved   done  correct")
        for row in rows:
            print(f"{row['budget']:<7} {row['task']:<24} {row['spent']:<6} "
                  f"{row['naive_spent']:<6} {row['tokens_saved']:<7} "
                  f"{str(row['completed']):<5} {row['answer_correct']}")
        print(f"\nSummary: {summarise(rows)}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
