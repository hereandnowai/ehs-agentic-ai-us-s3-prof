"""Three tools for the bare-hands agent, plus the schemas the model sees."""

import ast
import json
import operator
import sqlite3

from helix import DB_PATH

# ---------- calculator: arithmetic only, never eval() ----------

_OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod, ast.USub: operator.neg,
}


def _evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        if isinstance(node.op, ast.Pow) and abs(_evaluate(node.right)) > 100:
            raise ValueError("exponent too large")
        return _OPERATORS[type(node.op)](_evaluate(node.left), _evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError(f"not allowed: {ast.dump(node)[:40]}")


def calculator(expression: str) -> str:
    return str(_evaluate(ast.parse(expression, mode="eval").body))


# ---------- web lookup: real search, with an offline fallback ----------


def web_lookup(query: str) -> str:
    try:
        from ddgs import DDGS

        results = DDGS().text(query, max_results=3)
        return "\n".join(f"- {r['title']}: {r['body'][:200]}" for r in results) or "No results."
    except Exception as err:  # offline, rate-limited or blocked by a proxy
        return f"Web search unavailable ({type(err).__name__}). Answer from what you know and say so."


# ---------- database: read-only, SELECT only ----------


def db_query(sql: str) -> str:
    if not sql.lstrip().lower().startswith("select"):
        raise ValueError("only SELECT statements are allowed")
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)  # the database itself refuses writes
    try:
        cursor = con.execute(sql)
        columns = [c[0] for c in cursor.description]
        rows = cursor.fetchmany(20)
    finally:
        con.close()
    return json.dumps([dict(zip(columns, row)) for row in rows])


SCHEMA_HINT = (
    "Tables: sites(id, country, name, travel_surcharge_usd), "
    "products(id, name, category, list_price_usd, service_fee_usd, risk_class, hazards), "
    "customers(id, name, hospital, email, phone, home_site, tier, joined_on), "
    "work_orders(id, customer_id, site_id, product_id, job_type, units, total_usd, opened_at, downtime_hours, status), "
    "tickets(id, customer_id, title, status, owner, priority, created_at, due_at). "
    "Values: customers.tier is Basic, Gold or Platinum; work_orders.status is completed, late, credited or cancelled; "
    "work_orders.job_type is preventive, corrective, calibration or installation; "
    "site ids are blr-plant, dal-service, pune-depot, hou-field, chn-coastal."
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Evaluate an arithmetic expression such as '12.5 * 3 + 9'.",
            "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_lookup",
            "description": "Search the web for facts that are not in the Helix Medical Systems database.",
            "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "db_query",
            "description": f"Run one read-only SQLite SELECT on the Helix Medical Systems service database. {SCHEMA_HINT}",
            "parameters": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]},
        },
    },
]

REGISTRY = {"calculator": calculator, "web_lookup": web_lookup, "db_query": db_query}


def run_tool(name: str, arguments: str) -> str:
    """Run a tool and always return text. Errors go back to the model instead of crashing the loop."""
    try:
        func = REGISTRY[name]
        return func(**json.loads(arguments))[:2000]  # keep tool output small
    except Exception as err:
        return f"ERROR: {type(err).__name__}: {err}"
