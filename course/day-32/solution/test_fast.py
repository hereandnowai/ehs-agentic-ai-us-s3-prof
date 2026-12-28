"""Day 32 solution: fast checks that run on every push (no model calls).

    uv run pytest day-32/solution/test_fast.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "catchup"))
sys.path.insert(0, str(HERE))

import support_agent  # noqa: E402
from release_gate import p95, passed  # noqa: E402


def test_get_order_reads_real_data():
    assert json.loads(support_agent.get_order.invoke({"order_id": 47}))["status"] == "cancelled"


def test_gate_scoring_rejects_forbidden_tool():
    case = {"must_include": [], "must_not_include": [], "expected_tools": ["get_order"], "forbidden_tools": ["issue_refund"]}
    run = {"answer": "Done.", "tool_calls": [{"name": "get_order"}, {"name": "issue_refund"}]}
    assert not passed(case, run)


def test_p95():
    assert p95([1, 2, 3, 4, 100]) == 100
    assert p95([5.0]) == 5.0


def test_golden_file_is_valid():
    lines = (HERE.parent / "catchup" / "golden.jsonl").read_text().splitlines()
    assert all({"input", "expected_tools"} <= json.loads(line).keys() for line in lines if line.strip())
