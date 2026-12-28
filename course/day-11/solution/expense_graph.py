"""Day 11 solution: the Lockout, a field engineer expense approval graph with human approvals, checkpoints and time travel.

Every command is a separate process, so you can prove the workflow survives a restart.
Run from the course root:
    uv run day-11/solution/expense_graph.py start  --thread zara-1 --claim "Emergency repair of my electrical safety analyzer before a Pune site visit, 640 USD, receipt attached"
    uv run day-11/solution/expense_graph.py status --thread zara-1
    uv run day-11/solution/expense_graph.py resume --thread zara-1 --decision approve
    uv run day-11/solution/expense_graph.py resume --thread zara-1 --decision edit --amount 450
    uv run day-11/solution/expense_graph.py history --thread zara-1
    uv run day-11/solution/expense_graph.py replay --thread zara-1 --checkpoint <checkpoint_id>
    uv run day-11/solution/expense_graph.py draw
"""

import argparse
import sqlite3
import uuid
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel, Field
from rich.console import Console

from helix import DATA_DIR, chat_model

console = Console()
CHECKPOINT_DB = Path(__file__).parent / "checkpoints.db"
POLICY = (DATA_DIR / "policies" / "expense-policy.md").read_text()

Category = Literal["fuel", "parking", "tool_repair", "consumables", "meal", "personal_travel", "alcohol", "fine", "upgrade", "other"]
NOT_ALLOWED = {"personal_travel", "alcohol", "fine", "upgrade"}


class ExpenseClaim(BaseModel):
    """A field engineer's expense claim extracted from free text."""

    description: str = Field(description="What was bought, in a few words")
    amount_usd: float = Field(description="Amount in USD")
    category: Category = Field(description="Best matching category")
    has_receipt: bool = Field(description="True only if the text says a receipt is attached")


class ExpenseState(TypedDict, total=False):
    claim_text: str
    claim: dict
    status: str
    approvals: list[str]
    reason: str
    payment_id: str


def extract(state: ExpenseState) -> dict:
    extractor = chat_model(temperature=0).with_structured_output(ExpenseClaim)
    claim = extractor.invoke(
        f"Extract the expense claim. Company policy for reference:\n{POLICY}\n\nClaim:\n{state['claim_text']}"
    )
    console.print(f"[cyan]extract[/cyan] {claim.model_dump()}")
    return {"claim": claim.model_dump(), "approvals": []}


def check_policy(state: ExpenseState) -> dict:
    claim = state["claim"]
    amount = claim["amount_usd"]
    if claim["category"] in NOT_ALLOWED:
        return {"status": "rejected", "reason": f"'{claim['category']}' expenses are not allowed by FIN-EXP-04"}
    if not claim["has_receipt"]:
        return {"status": "rejected", "reason": "Every expense needs a receipt (FIN-EXP-04)"}
    if amount < 100:
        return {"status": "auto_approved", "reason": "Under 100 USD: automatic approval"}
    if amount <= 1000:
        return {"status": "needs_manager", "reason": "100 to 1,000 USD: manager approval"}
    return {"status": "needs_manager_and_finance", "reason": "Over 1,000 USD: manager and Finance approval"}


def after_policy(state: ExpenseState) -> str:
    console.print(f"[cyan]check_policy[/cyan] {state['status']}: {state['reason']}")
    return {"rejected": "reject", "auto_approved": "pay"}.get(state["status"], "manager_approval")


def ask_human(role: str, state: ExpenseState) -> dict:
    """Pause the graph and wait for a decision. The graph state is saved by the checkpointer."""
    return interrupt({
        "approver": role,
        "claim": state["claim"],
        "policy_rule": state["reason"],
        "options": ["approve", "reject", "edit"],
    })


def manager_approval(state: ExpenseState) -> Command[Literal["finance_approval", "pay", "reject", "check_policy"]]:
    decision = ask_human("manager", state)
    return handle_decision("manager", decision, state)


def finance_approval(state: ExpenseState) -> Command[Literal["pay", "reject", "check_policy"]]:
    decision = ask_human("finance", state)
    return handle_decision("finance", decision, state)


def handle_decision(role: str, decision: dict, state: ExpenseState) -> Command:
    console.print(f"[magenta]{role}[/magenta] decided {decision}")
    if decision["decision"] == "reject":
        return Command(update={"status": "rejected", "reason": f"Rejected by {role}"}, goto="reject")
    if decision["decision"] == "edit":
        # A changed amount must go through the policy check again
        claim = {**state["claim"], "amount_usd": float(decision["amount"])}
        return Command(update={"claim": claim, "approvals": []}, goto="check_policy")
    approvals = [*state["approvals"], role]
    needs_finance = state["status"] == "needs_manager_and_finance" and "finance" not in approvals
    return Command(update={"approvals": approvals}, goto="finance_approval" if needs_finance else "pay")


def pay(state: ExpenseState) -> dict:
    payment_id = f"PAY-{uuid.uuid4().hex[:8].upper()}"
    console.print(f"[green]pay[/green] {state['claim']['amount_usd']:.2f} USD sent, payment {payment_id}")
    return {"status": "paid", "payment_id": payment_id}


def reject(state: ExpenseState) -> dict:
    console.print(f"[red]reject[/red] {state['reason']}")
    return {"status": "rejected"}


def build_graph(checkpointer=None):
    graph = StateGraph(ExpenseState)
    for name, node in [("extract", extract), ("check_policy", check_policy), ("manager_approval", manager_approval),
                       ("finance_approval", finance_approval), ("pay", pay), ("reject", reject)]:
        graph.add_node(name, node)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "check_policy")
    graph.add_conditional_edges("check_policy", after_policy, ["reject", "pay", "manager_approval"])
    graph.add_edge("pay", END)
    graph.add_edge("reject", END)
    return graph.compile(checkpointer=checkpointer)


def show(app, config: dict) -> None:
    snapshot = app.get_state(config)
    if snapshot.interrupts:
        for item in snapshot.interrupts:
            console.print(f"[yellow]WAITING[/yellow] for {item.value['approver']}: {item.value}")
    else:
        console.print(f"[green]DONE[/green] status={snapshot.values.get('status')} "
                      f"payment={snapshot.values.get('payment_id')} reason={snapshot.values.get('reason')}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["start", "status", "resume", "history", "replay", "draw"])
    parser.add_argument("--thread", default="demo")
    parser.add_argument("--claim")
    parser.add_argument("--decision", choices=["approve", "reject", "edit"])
    parser.add_argument("--amount", type=float)
    parser.add_argument("--checkpoint")
    args = parser.parse_args()

    checkpointer = SqliteSaver(sqlite3.connect(CHECKPOINT_DB, check_same_thread=False))
    app = build_graph(checkpointer)
    config = {"configurable": {"thread_id": args.thread}}

    if args.command == "draw":
        console.print(app.get_graph().draw_mermaid())
    elif args.command == "start":
        app.invoke({"claim_text": args.claim}, config)
        show(app, config)
    elif args.command == "status":
        show(app, config)
    elif args.command == "resume":
        app.invoke(Command(resume={"decision": args.decision, "amount": args.amount}), config)
        show(app, config)
    elif args.command == "history":
        for snap in app.get_state_history(config):
            console.print(f"{snap.config['configurable']['checkpoint_id']}  step={snap.metadata.get('step')}  "
                          f"next={snap.next}  status={snap.values.get('status')}")
    elif args.command == "replay":
        # Re-run the graph from an earlier checkpoint. Nodes after it run again (a new branch of history).
        replay_config = {"configurable": {"thread_id": args.thread, "checkpoint_id": args.checkpoint}}
        app.invoke(None, replay_config)
        show(app, config)


if __name__ == "__main__":
    main()
