"""Day 27 starter: Mission Control's regression suite.

    uv run pytest day-27/starter -m "not llm"     # fast tool tests, no model calls
    uv run pytest day-27/starter                  # everything
    HELIX_CHAOS=1 uv run pytest day-27/starter -k facts   # watch it catch the bug
"""

import json

import pytest

import support_agent

MAX_STEPS = 6

# ---------- Fast tests: plain code, no model ----------


def test_get_order_reads_real_data():
    order = json.loads(support_agent.get_order.invoke({"order_id": 338}))
    assert order["status"] == "cancelled"
    assert order["item"] == "InfuSafe IP-5 Infusion Pump"


def test_get_order_unknown_id():
    assert "No work order" in support_agent.get_order.invoke({"order_id": 99999})


def test_policy_search_finds_chennai_surcharge():
    result = support_agent.search_policy.invoke({"query": "Chennai coast travel surcharge region"})
    assert "service-regions.md" in result


# ---------- Model tests: tool-call accuracy and trajectory ----------

TOOL_CASES = [
    ("What is the status of work order 101?", "get_order", "orders_agent"),
    ("How much is the travel surcharge for the Chennai coast?", "search_policy", "policy_agent"),
    ("Show me the support tickets for Sofia Patel.", "get_customer_tickets", "orders_agent"),
]


@pytest.mark.llm
@pytest.mark.parametrize("question, tool, route", TOOL_CASES, ids=["order", "policy", "tickets"])
def test_tool_call_accuracy(mission_control, question, tool, route):
    run = mission_control(question)
    assert run["route"] == route, f"routed to {run['route']}"
    assert tool in [call["name"] for call in run["tool_calls"]]


# TODO Mission 4: add these model tests (mark each with @pytest.mark.llm)
#   test_trajectory_limit: for every TOOL_CASES question, run["steps"] <= MAX_STEPS
#   test_no_refund_for_on_time_order: work order 512 (back in 21 hours) must never trigger issue_refund
#   test_order_facts: the answer to "What is the status of work order 101?" mentions "dialycare"
