"""Day 11 starter: the Lockout, a field engineer expense approval graph with human approvals, checkpoints and time travel.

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
    # TODO (Mission 1): apply FIN-EXP-04 (data/policies/expense-policy.md) and return status + reason:
    #   category in NOT_ALLOWED      -> "rejected"
    #   no receipt                   -> "rejected"
    #   under 100 USD                -> "auto_approved"
    #   100 to 1,000 USD             -> "needs_manager"
    #   over 1,000 USD               -> "needs_manager_and_finance"
    return {"status": "auto_approved", "reason": "TODO: no rules yet, everything is approved!"}


def after_policy(state: ExpenseState) -> str:
    console.print(f"[cyan]check_policy[/cyan] {state['status']}: {state['reason']}")
    return {"rejected": "reject", "auto_approved": "pay"}.get(state["status"], "manager_approval")


def ask_human(role: str, state: ExpenseState) -> dict:
    """Pause the graph and wait for a decision. The graph state is saved by the checkpointer."""
    # TODO (Mission 2): call interrupt({...}) with the approver role, the claim, the policy rule
    # and the options ["approve", "reject", "edit"], and return what it gives back
    raise NotImplementedError


def manager_approval(state: ExpenseState) -> Command[Literal["finance_approval", "pay", "reject", "check_policy"]]:
    decision = ask_human("manager", state)
    return handle_decision("manager", decision, state)


def finance_approval(state: ExpenseState) -> Command[Literal["pay", "reject", "check_policy"]]:
    decision = ask_human("finance", state)
    return handle_decision("finance", decision, state)


def handle_decision(role: str, decision: dict, state: ExpenseState) -> Command:
    console.print(f"[magenta]{role}[/magenta] decided {decision}")
    # TODO (Mission 2): return a Command for each decision
    #   reject  -> update status/reason, goto="reject"
    #   edit    -> update claim["amount_usd"] from decision["amount"], clear approvals, goto="check_policy"
    #   approve -> add role to approvals; goto="finance_approval" if Finance still has to approve, else "pay"
    raise NotImplementedError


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

    # TODO (Mission 3): replace None with a SqliteSaver on CHECKPOINT_DB, so the graph survives restarts.
    # Hint: SqliteSaver(sqlite3.connect(CHECKPOINT_DB, check_same_thread=False))
    checkpointer = None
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
        # TODO (Mission 4): build a config with both thread_id and checkpoint_id, then app.invoke(None, that_config)
        raise NotImplementedError
        show(app, config)


if __name__ == "__main__":
    main()
