"""The Token-Budget Agent: multi-step work under a hard token budget.

The loop, per step:

1. Price the step *before* running it: model reasoning + the prompt
   (task + compacted history + tool spec) + a capped, compressed
   observation.
2. If it does not fit inside the usable budget (total minus the
   final-answer reserve), first compact memory, then shrink the
   observation cap. If it still does not fit, stop early and report a
   partial answer — never overspend.
3. Run the tool, compress its result, record the compressed text in
   history, and compact history when it passes its threshold.

The naive baseline (:func:`naive_cost`) prices the same plan the way
a careless agent would run it — full tool results pasted verbatim,
full history replayed every step, no compaction — so the savings the
report claims are measured, not asserted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .budget import Budget, BudgetExceeded
from .compress import compress_tool_result
from .memory import Transcript
from .model import FINAL_TOKENS, STEP_TOKENS, compose_answer
from .tasks import Task, plan_for
from .tokens import count_tokens
from .tools import TOOL_SPECS, TOOLS

_INT_RE = re.compile(r"(\d[\d,]*)")


@dataclass
class StepRecord:
    tool: str
    args: dict
    raw_tokens: int
    compressed_tokens: int
    spent: int


@dataclass
class Report:
    task_id: str
    task: str
    budget_total: int
    spent: int
    naive_spent: int
    completed: bool
    partial: bool
    answer: str
    steps: list[StepRecord] = field(default_factory=list)
    compactions: int = 0

    @property
    def tokens_saved(self) -> int:
        return max(0, self.naive_spent - self.spent)

    @property
    def saved_pct(self) -> float:
        return round(100.0 * self.tokens_saved / self.naive_spent, 1) if self.naive_spent else 0.0

    def meter(self) -> dict:
        return {
            "budget": self.budget_total,
            "spent": self.spent,
            "remaining": self.budget_total - self.spent,
            "used_pct": round(100.0 * self.spent / self.budget_total, 1),
            "naive_spent": self.naive_spent,
            "tokens_saved": self.tokens_saved,
            "saved_pct": self.saved_pct,
            "completed": self.completed,
            "compactions": self.compactions,
        }


def _resolve_placeholders(args: dict, context: dict) -> dict:
    resolved = {}
    for key, value in args.items():
        if isinstance(value, str):
            try:
                resolved[key] = value.format(**context)
            except KeyError:
                resolved[key] = value
        else:
            resolved[key] = value
    return resolved


def _parse_sales_number(text: str) -> int | None:
    match = _INT_RE.search(text.replace(",", ""))
    return int(match.group(1)) if match else None


def naive_cost(task: Task, budget_total: int) -> int:
    """Price *task*'s plan the naive way: no compression, no compaction."""
    history_tokens = count_tokens(task.prompt)
    total = 0
    context: dict = {}
    for step in task.plan:
        args = _resolve_placeholders(step["args"], context)
        tool = TOOLS[step["tool"]]
        try:
            result = tool(**args)
        except ValueError:
            result = "tool error"
        raw = count_tokens(result)
        prompt = history_tokens + count_tokens(TOOL_SPECS[step["tool"]])
        total += prompt + STEP_TOKENS + raw
        history_tokens += raw + count_tokens(str(args))
        if step["tool"] == "lookup_sales":
            value = _parse_sales_number(result)
            if value is not None:
                context[f"{args['product']}_{args['month']}"] = value
    return total + FINAL_TOKENS


class TokenBudgetAgent:
    """Runs a task under *budget_total* tokens, never exceeding it."""

    def __init__(self, budget_total: int, reserve: int = FINAL_TOKENS) -> None:
        self.budget = Budget(total=budget_total, reserve=reserve)
        self.transcript = Transcript()

    def run(self, task: Task) -> Report:
        budget = self.budget
        self.transcript.add("task", task.prompt)
        evidence: list[str] = []
        context: dict = {}
        steps: list[StepRecord] = []
        completed = True
        partial = False
        # Observation cap scales with the budget; compaction threshold
        # is the smaller of 120 tokens and 40% of the budget.
        obs_cap = max(25, min(40, budget.usable // 10))
        compact_threshold = min(120, max(40, int(budget.total * 0.4)))

        for step in task.plan:
            args = _resolve_placeholders(step["args"], context)
            tool_name = step["tool"]
            tool = TOOLS[tool_name]
            query = str(args.get("query", args.get("expression", task.prompt)))
            prompt_tokens = self.transcript.tokens + count_tokens(TOOL_SPECS[tool_name])
            projected = prompt_tokens + STEP_TOKENS + obs_cap
            if not budget.can_afford(projected, keep_reserve=True):
                # Cheaper first: compact memory, then shrink the cap.
                self.transcript.compact(compact_threshold)
                prompt_tokens = self.transcript.tokens + count_tokens(TOOL_SPECS[tool_name])
                projected = prompt_tokens + STEP_TOKENS + obs_cap
                if not budget.can_afford(projected, keep_reserve=True):
                    obs_cap = 25
                    projected = prompt_tokens + STEP_TOKENS + obs_cap
                if not budget.can_afford(projected, keep_reserve=True):
                    completed = False
                    partial = True
                    break
            try:
                result = tool(**args)
            except ValueError as exc:
                result = f"Tool error: {exc}"
            raw_tokens = count_tokens(result)
            compressed = compress_tool_result(result, query, obs_cap)
            compressed_tokens = count_tokens(compressed)
            step_spent = prompt_tokens + STEP_TOKENS + compressed_tokens
            try:
                budget.spend(step_spent, category=f"tool:{tool_name}")
            except BudgetExceeded:
                completed = False
                partial = True
                break
            # History stores only the compressed text: the tool name and
            # args are already in the step log, and replaying them every
            # step would charge the budget for bookkeeping, not evidence.
            self.transcript.add("step", compressed)
            self.transcript.compact(compact_threshold)
            evidence.append(compressed)
            steps.append(StepRecord(tool_name, dict(args), raw_tokens, compressed_tokens, step_spent))
            if tool_name == "lookup_sales":
                value = _parse_sales_number(result)
                if value is not None:
                    context[f"{args['product']}_{args['month']}"] = value

        final_cost = min(FINAL_TOKENS, budget.remaining)
        if final_cost < FINAL_TOKENS:
            partial = True
        if final_cost > 0:
            budget.spend(final_cost, category="final_answer")
        answer = compose_answer(task.prompt, evidence, partial=partial)
        return Report(
            task_id=task.id,
            task=task.prompt,
            budget_total=budget.total,
            spent=budget.spent,
            naive_spent=naive_cost(task, budget.total),
            completed=completed and not partial,
            partial=partial,
            answer=answer,
            steps=steps,
            compactions=self.transcript.compactions,
        )


def run_task(prompt: str, budget_total: int, task_id: str = "adhoc") -> Report:
    """Run an arbitrary prompt through the keyword planner."""
    task = Task(id=task_id, prompt=prompt, plan=plan_for(prompt), expected="")
    return TokenBudgetAgent(budget_total).run(task)
