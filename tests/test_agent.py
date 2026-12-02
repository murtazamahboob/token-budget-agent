from tokbudget.agent import TokenBudgetAgent, run_task
from tokbudget.tasks import BY_ID


def test_alpha_q1_completes_with_correct_total():
    report = TokenBudgetAgent(800).run(BY_ID["alpha-q1-total"])
    assert report.completed is True
    assert report.partial is False
    assert "4280" in report.answer
    assert report.spent == 449
    assert report.spent <= 800


def test_strongest_region_and_orion_complete_at_800():
    region = TokenBudgetAgent(800).run(BY_ID["strongest-region-march"])
    assert region.completed and "2100" in region.answer
    assert region.spent == 299
    orion = TokenBudgetAgent(800).run(BY_ID["orion-launch-summary"])
    assert orion.completed and "12 March" in orion.answer
    assert orion.spent == 320


def test_agent_always_cheaper_than_naive():
    for task in BY_ID.values():
        report = TokenBudgetAgent(2000).run(task)
        assert report.spent < report.naive_spent, task.id
        assert report.tokens_saved > 0


def test_never_exceeds_budget_at_any_budget():
    for budget_total in (2000, 800, 350, 200):
        for task in BY_ID.values():
            report = TokenBudgetAgent(budget_total).run(task)
            assert report.spent <= budget_total, (budget_total, task.id)


def test_tight_budget_degrades_to_partial_not_failure():
    report = TokenBudgetAgent(350).run(BY_ID["alpha-q1-total"])
    assert report.completed is False
    assert report.partial is True
    assert report.spent <= 350
    assert "Partial answer" in report.answer
    # It still reports the evidence it did gather.
    assert "1200" in report.answer


def test_deterministic_twice():
    first = TokenBudgetAgent(800).run(BY_ID["alpha-q1-total"])
    second = TokenBudgetAgent(800).run(BY_ID["alpha-q1-total"])
    assert first.spent == second.spent
    assert first.answer == second.answer


def test_compaction_fires_on_the_long_task():
    report = TokenBudgetAgent(2000).run(BY_ID["orion-deep-dive"])
    assert report.completed is True
    assert report.compactions >= 1
    assert "Orion" in report.answer


def test_arbitrary_prompt_uses_keyword_planner():
    report = run_task("Which region sold the most units in March?", 800)
    assert "2100" in report.answer
    assert report.spent <= 800
