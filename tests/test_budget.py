import pytest

from tokbudget.budget import Budget, BudgetExceeded


def test_remaining_and_usable():
    budget = Budget(total=800, reserve=90)
    assert budget.remaining == 800
    assert budget.usable == 710


def test_spend_tracks_categories():
    budget = Budget(total=800, reserve=90)
    budget.spend(100, "tool:search_docs")
    budget.spend(50, "final_answer")
    assert budget.spent == 150
    assert budget.by_category == {"tool:search_docs": 100, "final_answer": 50}
    assert budget.remaining == 650


def test_can_afford_protects_reserve():
    budget = Budget(total=800, reserve=90)
    budget.spend(700, "work")
    assert not budget.can_afford(20, keep_reserve=True)   # only 10 usable left
    assert budget.can_afford(20, keep_reserve=False)      # 100 total left


def test_spend_past_total_raises_instead_of_overspending():
    budget = Budget(total=100, reserve=10)
    with pytest.raises(BudgetExceeded):
        budget.spend(101, "work")
    assert budget.spent == 0  # nothing was recorded


def test_meter_status_thresholds():
    budget = Budget(total=100, reserve=10)
    assert budget.status == "green"
    budget.spend(60, "work")
    assert budget.status == "amber"
    budget.spend(25, "work")
    assert budget.status == "red"
    assert budget.meter()["used_pct"] == 85.0


def test_invalid_budgets_rejected():
    with pytest.raises(ValueError):
        Budget(total=0)
    with pytest.raises(ValueError):
        Budget(total=100, reserve=100)
    with pytest.raises(ValueError):
        Budget(total=100, reserve=-1)
