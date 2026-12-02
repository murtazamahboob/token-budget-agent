"""Minimal library example: run one task under a hard budget."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from tokbudget.agent import TokenBudgetAgent, run_task
from tokbudget.tasks import BY_ID

# A bundled task, with a ground-truth answer to check against.
report = TokenBudgetAgent(800).run(BY_ID["alpha-q1-total"])
print(report.answer)
print(report.meter())
assert "4280" in report.answer
assert report.spent <= 800

# An arbitrary prompt — the keyword planner picks the tools.
report = run_task("Which region sold the most units in March?", 800)
print(report.answer)
assert "2100" in report.answer
