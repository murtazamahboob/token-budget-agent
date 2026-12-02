"""Deterministic mock tools the agent can call — offline, no API key.

Three tools, each with a fixed, bundled data source so every run is
reproducible:

- ``search_docs`` — keyword search over six short bundled documents.
- ``lookup_sales`` — exact figures from a bundled sales table.
- ``calculate`` — safe arithmetic (``ast``-checked, no ``eval`` of
  arbitrary code) for totals, averages and differences.

A real deployment swaps these for live tools; the agent only ever
sees the tool's *name*, *description* and *result text*, so the
budget logic is tool-agnostic.
"""

from __future__ import annotations

import ast
import operator

DOCS = [
    ("orion-launch",
     "Project Orion launch notes. Orion is a solar-powered desk lamp. "
     "Launch date is 12 March. Price is 49 dollars. The launch target is "
     "5000 units in the first month. The lamp uses a 12 hour battery and "
     "a warm white LED. Marketing will focus on home offices."),
    ("orion-specs",
     "Orion specifications. Battery life 12 hours. Charging time 4 hours. "
     "Weight 420 grams. LED colour temperature 2700 kelvin. The lamp has "
     "three brightness levels and a USB-C port."),
    ("sales-q1",
     "Q1 sales summary. Alpha sold 1200 units in January, 1450 in February "
     "and 1630 in March. Beta sold 900 units in January, 1100 in February "
     "and 1050 in March. Gamma sold 400 units in January, 520 in February "
     "and 610 in March."),
    ("sales-regions",
     "Regional sales in March. North sold 2100 units. South sold 1750 units. "
     "East sold 1420 units. West sold 980 units. North is the strongest "
     "region in March."),
    ("pricing",
     "Pricing notes. Alpha costs 49 dollars per unit. Beta costs 35 dollars "
     "per unit. Gamma costs 29 dollars per unit. A bundle of Alpha and Beta "
     "costs 79 dollars."),
    ("support",
     "Support notes. The most common support topic is battery charging. "
     "The second most common topic is brightness settings. Average response "
     "time is 4 hours."),
]

SALES = {
    ("alpha", "january"): 1200,
    ("alpha", "february"): 1450,
    ("alpha", "march"): 1630,
    ("beta", "january"): 900,
    ("beta", "february"): 1100,
    ("beta", "march"): 1050,
    ("gamma", "january"): 400,
    ("gamma", "february"): 520,
    ("gamma", "march"): 610,
    ("north", "march"): 2100,
    ("south", "march"): 1750,
    ("east", "march"): 1420,
    ("west", "march"): 980,
}

TOOL_SPECS = {
    "search_docs": "search_docs(query): search the bundled documents for a topic.",
    "lookup_sales": "lookup_sales(product, month): exact unit sales for a product or region in a month.",
    "calculate": "calculate(expression): safe arithmetic, e.g. 1200 + 1450 + 1630.",
}


def search_docs(query: str) -> str:
    """Return the best-matching document, or a short no-match note."""
    words = [w for w in query.lower().split() if len(w) > 2]
    best = None
    best_score = 0
    for doc_id, text in DOCS:
        hay = text.lower()
        score = sum(1 for w in words if w in hay)
        if score > best_score:
            best_score = score
            best = (doc_id, text)
    if best is None:
        return "No document matches that query."
    return f"[{best[0]}] {best[1]}"


def lookup_sales(product: str, month: str) -> str:
    """Return an exact sales figure, or a short not-found note."""
    key = (product.strip().lower(), month.strip().lower())
    if key not in SALES:
        return f"No sales figure for {product} in {month}."
    return f"{product.title()} sold {SALES[key]} units in {month.title()}."


_ALLOWED = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED:
        return _ALLOWED[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED:
        return _ALLOWED[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported expression")


def calculate(expression: str) -> str:
    """Evaluate *expression* safely; only + - * / and numbers are allowed."""
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        value = _eval(tree)
    except (SyntaxError, ValueError, ZeroDivisionError) as exc:
        raise ValueError(f"cannot calculate {expression!r}: {exc}") from exc
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return f"{expression.strip()} = {value}"


TOOLS = {"search_docs": search_docs, "lookup_sales": lookup_sales, "calculate": calculate}
