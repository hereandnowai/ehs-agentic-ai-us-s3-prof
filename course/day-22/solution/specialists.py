"""Day 22: the three help-desk specialists and their tools.

Each specialist is a small LangChain agent with its own prompt and only the tools it needs.
Tools that would change data are stubs: they return what they WOULD do.
"""

import json
import sqlite3

from langchain.agents import create_agent
from langchain.tools import tool

from helix import DB_PATH, chat_model


def _query(sql: str, params: tuple = ()) -> list[dict]:
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchall()]


# ---------- billing ----------
@tool
def find_work_orders(customer_name: str) -> str:
    """Return the 5 most recent work orders for a customer (by full or partial name),
    with device, job type, total, downtime hours and status."""
    rows = _query(
        """SELECT w.id, p.name AS device, w.job_type, w.total_usd, w.downtime_hours, w.status, w.opened_at
           FROM work_orders w JOIN customers c ON c.id = w.customer_id JOIN products p ON p.id = w.product_id
           WHERE c.name LIKE ? ORDER BY w.opened_at DESC LIMIT 5""",
        (f"%{customer_name}%",),
    )
    return json.dumps(rows) if rows else f"No work orders found for {customer_name}."


@tool
def issue_credit(work_order_id: int, amount_usd: float, reason: str) -> str:
    """Issue Helix Service Credits for a work order (stub: records the request, does not change data)."""
    return f"Credit request CR-{work_order_id:05d} for USD {amount_usd:.2f} created ({reason}). Pending billing review."


# ---------- technical ----------
SERVICE_STATUS = {
    "chn-coastal": "DEGRADED: service portal crashes when a calibration report is uploaded for a Chennai coastal "
    "site (bug HX-4512, fix ETA 3 Dec).",
    "hou-field": "DEGRADED: remote diagnostics delayed up to 3 hours (VPN gateway maintenance).",
}


@tool
def service_status(site_id: str) -> str:
    """Return the live service status for a site: blr-plant, dal-service, pune-depot, hou-field or chn-coastal."""
    return SERVICE_STATUS.get(site_id, "OK: no known incidents.")


@tool
def known_issues(keyword: str) -> str:
    """Search the known-issues list for device and portal bugs (for example: crash, alarm, E-14, calibration,
    firefox, android)."""
    issues = [
        "HX-4512 Service portal crash when uploading a calibration report (fix ETA 3 Dec; workaround: "
        "email the PDF to the calibration desk)",
        "HX-4490 InfuSafe IP-5 false occlusion alarm on firmware 3.2 (fixed in firmware 3.2.1, field notice FN-118)",
        "HX-4483 SteriMax 500 error E-14 after warm-up: chamber drain sensor drift (recalibrate the drain sensor; "
        "replace part SM-TS-14 if still out of tolerance)",
        "HX-4477 Calibration certificate download button unresponsive in Firefox 150 (workaround: use Chrome "
        "or the mobile app)",
        "HX-4466 Service portal Android app logs out every 5 minutes (fixed in version 7.3.1)",
    ]
    hits = [i for i in issues if keyword.lower() in i.lower()]
    return "\n".join(hits) or "No known issue matches. Create a new bug ticket."


# ---------- account ----------
@tool
def find_customer(name: str) -> str:
    """Look up a customer profile by full or partial name: id, hospital, contract tier, home site, join date.
    Contact details are masked."""
    rows = _query(
        "SELECT id, name, hospital, tier, home_site, joined_on, email FROM customers WHERE name LIKE ? LIMIT 3",
        (f"%{name}%",),
    )
    for r in rows:
        user, domain = r["email"].split("@")
        r["email"] = f"{user[:2]}***@{domain}"
    return json.dumps(rows) if rows else f"No customer named {name}."


@tool
def send_reset_link(customer_id: int) -> str:
    """Send a service portal password reset link to the customer's email on file (stub: nothing is sent)."""
    return f"Password reset link queued for customer {customer_id}. It expires in 30 minutes."


llm = chat_model(temperature=0)

SPECIALISTS = {
    "billing": create_agent(
        llm, [find_work_orders, issue_credit], name="billing",
        system_prompt="You are the Helix Medical Systems billing specialist. Look up work orders before answering. "
        "Repairs with more than 24 hours of downtime are credited in full as Helix Service Credits. "
        "Reply to the customer in 3 sentences or fewer.",
    ),
    "technical": create_agent(
        llm, [service_status, known_issues], name="technical",
        system_prompt="You are the Helix Medical Systems technical specialist. Check service status and known issues "
        "before answering. Give a workaround if one exists. Reply in 3 sentences or fewer.",
    ),
    "account": create_agent(
        llm, [find_customer, send_reset_link], name="account",
        system_prompt="You are the Helix Medical Systems account specialist. Look up the customer first. "
        "Never reveal full emails or phone numbers. Reply in 3 sentences or fewer.",
    ),
}

ALL_TOOLS = [find_work_orders, issue_credit, service_status, known_issues, find_customer, send_reset_link]
TOOL_OWNER = {
    "find_work_orders": "billing", "issue_credit": "billing",
    "service_status": "technical", "known_issues": "technical",
    "find_customer": "account", "send_reset_link": "account",
}
