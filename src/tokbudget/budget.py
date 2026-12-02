"""A hard token budget with a protected reserve for the final answer.

The budget is the one rule the agent cannot break: every spend is
recorded against it, and :meth:`Budget.can_afford` is consulted
*before* a step runs, never after. The reserve is ring-fenced for the
final answer, so the agent can never spend itself into a corner where
it has evidence but no tokens left to report it.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Budget:
    """Token ledger for one agent run."""

    total: int
    reserve: int = 90
    spent: int = 0
    # Per-category spend, for the meter and the report.
    by_category: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.total <= 0:
            raise ValueError("total budget must be positive")
        if self.reserve < 0:
            raise ValueError("reserve must be >= 0")
        if self.reserve >= self.total:
            raise ValueError("reserve must be smaller than the total budget")

    @property
    def remaining(self) -> int:
        return self.total - self.spent

    @property
    def usable(self) -> int:
        """Tokens available for work (total minus the protected reserve)."""
        return self.total - self.reserve

    @property
    def used_pct(self) -> float:
        return round(100.0 * self.spent / self.total, 1) if self.total else 0.0

    @property
    def status(self) -> str:
        """green / amber / red — for the live meter."""
        if self.used_pct < 60:
            return "green"
        if self.used_pct < 85:
            return "amber"
        return "red"

    def can_afford(self, cost: int, *, keep_reserve: bool = True) -> bool:
        """True if *cost* fits without breaking the reserve (when asked)."""
        if cost < 0:
            raise ValueError("cost must be >= 0")
        limit = self.usable if keep_reserve else self.total
        return self.spent + cost <= limit

    def spend(self, cost: int, category: str) -> int:
        """Record a spend. Raises BudgetExceeded instead of overspending."""
        if cost < 0:
            raise ValueError("cost must be >= 0")
        if self.spent + cost > self.total:
            raise BudgetExceeded(
                f"spending {cost} tokens in {category!r} would exceed the "
                f"budget: {self.spent} spent of {self.total} total"
            )
        self.spent += cost
        self.by_category[category] = self.by_category.get(category, 0) + cost
        return self.spent

    def meter(self) -> dict:
        """Live meter snapshot, safe to print at any point in a run."""
        return {
            "total": self.total,
            "spent": self.spent,
            "remaining": self.remaining,
            "reserve": self.reserve,
            "used_pct": self.used_pct,
            "status": self.status,
            "by_category": dict(self.by_category),
        }


class BudgetExceeded(Exception):
    """Raised when a spend would take the run over its hard budget."""
