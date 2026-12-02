# Token-Budget Agent

**Multi-step agent work that never overspends.** Give this agent a task and a hard token budget, and it plans its tool calls, compresses every tool result, compacts its own memory into summaries — and stops early with a partial answer rather than blowing the budget. Pure Python standard library, offline, deterministic, no API key.

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-41%2F41-brightgreen)](#tests)

## Why this exists

A multi-step agent's token bill is not the model calls — it is the *compounding*: every tool result pasted verbatim into history, then re-read on every later step. A 4-step task can easily cost 2–3× what the work itself needed. This agent attacks all three leaks at once:

| Leak | Fix |
|---|---|
| Tool results pasted verbatim | **Tool-call compression** — boilerplate stripped, duplicates dropped, only the sentences most relevant to the query kept (figures always kept), capped at 40 tokens |
| Full history replayed every step | **Summary-based compaction** — once history passes its threshold, the oldest half is replaced by one extractive summary that keeps the figures and drops the rest |
| No reserve for the answer | **Hard budget + protected reserve** — every step is priced *before* it runs; the final-answer tokens are ring-fenced, so the agent can never gather evidence it cannot afford to report |

## Demo results

```text
Budget 2000:  alpha-q1-total  449 spent / 551 naive  (18.5% saved)  COMPLETE
               orion-deep-dive 683 spent / 875 naive  (22.0% saved)  COMPLETE
Budget 800:   alpha-q1-total  449 spent / 551 naive  (18.5% saved)  COMPLETE
               orion-deep-dive 683 spent / 875 naive  (22.0% saved)  COMPLETE
Budget 350:   alpha-q1-total  257 spent / 551 naive  (53.4% saved)  PARTIAL — honest, not failed
               orion-launch    278 spent / 388 naive  (28.4% saved)  COMPLETE
Totals over 9 demo runs: spent 2944, naive 3747, saved 803 tokens (21.4%).
No run exceeded its budget.
```

Benchmark (4 tasks × budgets 2000 / 800 / 350): **12 runs, 10 completed, 11 correct, 12/12 within budget, 1784 tokens saved** vs the naive agent. The two incomplete runs are both at the 350-token budget, where the agent stops early and says so — the Q1 total at 350 tokens reports January + February and states it ran out of budget, instead of inventing March.

## How the budget is enforced

`Budget` is a ledger, not a suggestion. Before each step the agent prices it — model reasoning (32 simulated tokens) + the prompt (task + compacted history + tool spec) + a capped observation — and checks it against the *usable* budget (total minus the 90-token final-answer reserve). If it does not fit, it first compacts memory, then shrinks the observation cap to 25 tokens. If it still does not fit, it stops and reports a partial answer. `Budget.spend()` raises instead of recording an overspend, so "never exceeds the budget" is a property of the code, not of the demo.

The live meter is always available:

```text
Budget: 800 tokens  |  Spent: 449  |  Remaining: 351  |  Used: 56.1%
Naive cost: 551 tokens  |  Saved: 102 (18.5%)  |  Compactions: 0
Status: COMPLETE
```

## Features

- **Hard token budget with a protected reserve** — the final answer can never be priced out.
- **Tool-call compression** — relevance-ranked sentences, digit-carrying sentences boosted so figures survive a tight cap, hard token cap per observation.
- **Summary-based memory compaction** — extractive summaries keep numbers and decisions; the newest exchange is always kept whole; the task question itself is never summarised back in (that was a real bug, caught by the tests — compaction used to *increase* token count).
- **Graceful degradation** — tight budgets produce labelled partial answers, never failures and never overspends.
- **Naive baseline in every report** — the same plan priced the careless way (full results, full history, no compaction), so savings are measured, not asserted.
- **Deterministic mock tools** — document search, sales lookup, safe arithmetic (`ast`-checked, no `eval`), all bundled; swap in live tools without touching the budget logic.
- **CLI + library** — `tokbudget run --task alpha-q1-total --budget 800`, `tokbudget benchmark`, or `TokenBudgetAgent(800).run(task)` in your own code.

## Quick start

```bash
pip install -r requirements.txt
python -m pytest tests -q        # 41 passed
python demo.py
tokbudget run --task alpha-q1-total --budget 800
tokbudget benchmark
```

```python
from tokbudget.agent import TokenBudgetAgent
from tokbudget.tasks import BY_ID

report = TokenBudgetAgent(800).run(BY_ID["alpha-q1-total"])
print(report.answer)   # ... 1200 + 1450 + 1630 = 4280
print(report.meter())  # spent 449 of 800, naive 551, saved 102 (18.5%)
assert report.spent <= 800
```

## Project layout

```text
src/tokbudget/
  tokens.py     deterministic token estimator + cost math
  budget.py     hard budget ledger, reserve, live meter
  tools.py      deterministic mock tools (search / lookup / calculate)
  compress.py   tool-call compression (boilerplate, dedupe, relevance cap)
  memory.py     transcript + summary-based compaction
  model.py      simulated model costs + final-answer composer
  agent.py      the agent loop + naive baseline pricing
  tasks.py      4 bundled tasks with ground truth + keyword planner
  benchmark.py  4 tasks x 3 budgets
  cli.py        tokbudget run | benchmark
demo.py         scripted demo (3 budgets, 3 tasks)
examples/usage.py  minimal library example
tests/          41 tests
```

## Tests

```bash
pip install -r requirements.txt
python -m pytest tests -q
# 41 passed
python demo.py
```

Verified twice, the second time in a fresh virtualenv, with identical demo output.

## Honest limitations

- **Simulated model costs.** The model is simulated with fixed costs (32 tokens per reasoning step, 90 for the final answer) so the system runs offline. A real deployment measures real model output tokens through the same `Budget` ledger — the enforcement logic does not depend on the numbers being a vendor's prices.
- **Token counts are estimates.** One deterministic estimator (word runs + punctuation) measures everything, so the budget guarantee is exact *in estimator tokens* and approximate against any vendor's tokenizer. It is labelled an estimate everywhere.
- **Keyword planner.** Arbitrary prompts are planned by keyword rules, not by a model. It covers totals, comparisons and Orion summaries; anything else falls back to a document search.
- **Tight budgets lose work.** At 350 tokens the 4-step Q1 total cannot finish — by design. The agent says so and reports what it did gather.

## Token-efficiency context

This is the third token-efficiency project in the series (T3), after the Token Squeezer (#6, prompt compression), the Token-Efficient RAG Retriever (#7, retrieval-side savings) and the Semantic Prompt Cache (#25, avoiding the call entirely). Where those *spend fewer tokens per call* or *skip the call*, this one *budgets the whole multi-step job* — the four compose: compress the prompt, retrieve minimally, cache the answer, and run the agent inside a budget it cannot break.

## License

MIT — see [LICENSE](LICENSE).
