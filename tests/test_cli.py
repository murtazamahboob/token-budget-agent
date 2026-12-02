import json

from tokbudget.benchmark import run_benchmark, summarise
from tokbudget.cli import main


def test_cli_run_task(capsys):
    assert main(["run", "--task", "alpha-q1-total", "--budget", "800"]) == 0
    out = capsys.readouterr().out
    assert "4280" in out
    assert "COMPLETE" in out


def test_cli_run_json(capsys):
    assert main(["run", "--task", "strongest-region-march", "--budget", "800", "--json"]) == 0
    meter = json.loads(capsys.readouterr().out)
    assert meter["spent"] == 299
    assert meter["budget"] == 800


def test_cli_unknown_task_exits_2():
    assert main(["run", "--task", "no-such-task"]) == 2


def test_cli_benchmark(capsys):
    assert main(["benchmark"]) == 0
    assert "Summary" in capsys.readouterr().out


def test_benchmark_never_exceeds_and_scores():
    rows = run_benchmark()
    assert len(rows) == 12  # 4 tasks x 3 budgets
    assert all(row["within_budget"] for row in rows)
    summary = summarise(rows)
    assert summary["within_budget"] == 12
    assert summary["total_saved"] > 0
    # Generous and standard budgets complete every task.
    assert all(row["completed"] for row in rows if row["budget"] in (2000, 800))
    assert all(row["answer_correct"] for row in rows if row["budget"] in (2000, 800))
