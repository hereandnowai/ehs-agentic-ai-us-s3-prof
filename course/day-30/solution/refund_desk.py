"""Day 30 solution: the Refund Desk. You are the human approver.

    uv run day-30/solution/refund_desk.py "Work order 50 had 26 hours of downtime. Please credit my USD 125."
    uv run day-30/solution/refund_desk.py --auto reject "..."   # no prompt, for tests
"""

import argparse
import json

from rich.console import Console
from rich.prompt import FloatPrompt, Prompt

from secure_vita import AUDIT_LOG, run

console = Console()


def human_approver(action: dict) -> dict:
    args = action["args"]
    console.rule("[bold yellow]Approval needed")
    console.print(f"Vita wants to call [bold]{action['name']}[/bold] with {json.dumps(args)}")
    choice = Prompt.ask("Approve, edit or reject?", choices=["a", "e", "r"], default="r")
    if choice == "a":
        return {"type": "approve"}
    if choice == "e":
        amount = FloatPrompt.ask("New amount (USD)", default=float(args.get("amount_usd", 0)))
        return {"type": "edit", "edited_action": {"name": action["name"], "args": {**args, "amount_usd": amount}}}
    reason = Prompt.ask("Reason for rejecting", default="Not approved by the billing team.")
    return {"type": "reject", "message": reason}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="+")
    parser.add_argument("--auto", choices=["approve", "reject"])
    parser.add_argument("--user", default="desk-officer")
    args = parser.parse_args()
    approver = human_approver if not args.auto else (lambda action: {"type": args.auto, "message": "auto"})
    result = run(" ".join(args.question), approver=approver, user=args.user)
    console.print(f"\n[bold]Vita:[/bold] {result['answer']}")
    console.print(f"Refunds written: {result['refunds']}")
    console.print(f"Audit trail: {AUDIT_LOG}")
