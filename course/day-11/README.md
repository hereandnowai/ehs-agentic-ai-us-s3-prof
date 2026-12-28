# Day 11 · The Lockout: No Payment Without a Human

**Tue, 17 Nov 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 4 (closing) · Labs 4.2 and 4.3

> **Mission briefing:** Last month an over-eager bot paid a field engineer's $2,400 "weekend in Goa after the Chennai install" before anyone noticed. Finance has put a lockout tag on payments: from today, money moves only after a human says yes, and the approval must survive a server restart. You'll build the workflow and then try to sneak a claim through it.

## What you'll ship today

- `expense_graph.py`: a LangGraph workflow (extract → check policy → manager → finance → pay) built on policy FIN-EXP-04
- `interrupt()` pauses with approve, reject and edit options, resumed with `Command(resume=...)`
- A SQLite checkpointer, so a paused claim survives the Python process stopping
- Time travel: list the checkpoint history and replay from an earlier point

## Before the session

```bash
cd course
uv sync
cp day-11/starter/expense_graph.py day-11/my_expense_graph.py
cat data/policies/expense-policy.md
```

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Approve or Lock Out? | Whole group, poll |
| 0:10–0:25 | Mission 1: Code the policy | Solo |
| 0:25–0:45 | Mission 2: Human in the loop | Pairs (one builds, one is "the manager") |
| 0:45–1:00 | Mission 3: Survive the restart | Pairs |
| 1:00–1:15 | Mission 4: Time travel | Pairs |
| 1:15–1:20 | Boss level (optional) | Solo |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Approve or Lock Out? (10 min)

The trainer reads each field engineer's claim and runs a poll: **Auto**, **Manager**, **Manager + Finance** or **Reject**. Use the policy table in `expense-policy.md`.

1. "Fuel for the field service van, 85 USD, receipt attached"
2. "Emergency repair of my electrical safety analyzer before a Pune site visit, 640 USD, receipt attached"
3. "Weekend trip to Goa with my family after the Chennai install, 2,400 USD, receipt attached"
4. "Test-equipment consumables for Dallas: 40 calibration gas cylinders, 1,250 USD, receipt attached"
5. "Dinner during a 12-hour ventilator install shift, 28 USD, forgot the receipt"
6. "Business-class flight upgrade to Houston for a CT install, 350 USD, receipt attached"

Keep these six claims: they're your test set for the whole session.

## Mission 1: Code the policy (15 min)

Fill in `check_policy` with the rules from FIN-EXP-04. The `extract` node already turns free text into an `ExpenseClaim` (Pydantic model with `amount_usd`, `category` and `has_receipt`) using structured output.

```bash
uv run day-11/my_expense_graph.py draw
```

Paste the Mermaid output into [mermaid.live](https://mermaid.live) and check that you can trace every warm-up claim to the right end node.

## Mission 2: Human in the loop (20 min)

1. Fill in `ask_human`: call `interrupt({...})` with the approver, the claim, the policy rule and the options. The graph stops here and waits.
2. Fill in `handle_decision`: return a `Command(update=..., goto=...)` for each decision.

| Decision | Update | Go to |
|---|---|---|
| reject | `status="rejected"`, reason | `reject` |
| edit | new `amount_usd`, empty approvals | `check_policy` (the new amount is checked again) |
| approve | add the role to `approvals` | `finance_approval` if Finance still needs to approve, otherwise `pay` |

3. Do Mission 3 step 1 now (one line of code), because `interrupt` needs a checkpointer to save the paused state. Then run warm-up claim 2. Your pair partner plays the manager and tells you what to type:

```bash
uv run day-11/my_expense_graph.py start --thread analyzer-repair --claim "Emergency repair of my electrical safety analyzer before a Pune site visit, 640 USD, receipt attached"
```

Expected:

```
extract {'description': 'Emergency airlock repair', 'amount_usd': 640.0, 'category': 'repair', 'has_receipt': True}
check_policy needs_manager: 100 to 1,000 USD: manager approval
WAITING for manager: {'approver': 'manager', ...}
```

## Mission 3: Survive the restart (15 min)

1. Replace `checkpointer = None` with a `SqliteSaver` on `CHECKPOINT_DB`.
2. Run warm-up claim 4 (Manager + Finance). The process ends while the graph is waiting. That's the "server restart".

```bash
uv run day-11/my_expense_graph.py start --thread dallas-gas --claim "Test-equipment consumables for Dallas: 40 calibration gas cylinders, 1250 USD, receipt attached"
```

3. In a **new** terminal, check it's still waiting, then approve twice:

```bash
uv run day-11/my_expense_graph.py status --thread dallas-gas
uv run day-11/my_expense_graph.py resume --thread dallas-gas --decision approve   # manager
uv run day-11/my_expense_graph.py resume --thread dallas-gas --decision approve   # finance
```

Expected after the second approval:

```
pay 1250.00 USD sent, payment PAY-3F9A1C2B
DONE status=paid payment=PAY-3F9A1C2B
```

4. **Sneak attempt:** start claim 2, then resume with `--decision edit --amount 1500`. Does the edited claim skip Finance? (It must not.)

## Mission 4: Time travel (15 min)

1. List every checkpoint of a finished thread:

```bash
uv run day-11/my_expense_graph.py history --thread dallas-gas
```

You'll see checkpoint IDs, steps, and which node was `next` at each point.

2. Fill in the `replay` TODO. Pick the checkpoint where `next=('manager_approval',)` and replay from it:

```bash
uv run day-11/my_expense_graph.py replay --thread dallas-gas --checkpoint <checkpoint_id>
```

The graph goes back in time and waits for the manager again. Reject it this time. Run `history` again: the old "paid" branch is still in history, but the thread's latest state is now "rejected".

3. **Chat poll:** in a real finance system, who should be allowed to replay a thread? Type one role.

## Boss level (optional)

Add a `--approver` argument and store who approved in `approvals` (for example `manager:priya`). Then make the graph refuse an approval when the same person tries to approve as both manager and Finance (separation of duties).

## Checkpoint

Show the trainer:

- [ ] All six warm-up claims ending in the right status
- [ ] A Manager + Finance claim approved across two separate processes
- [ ] An edit that sends the claim back through `check_policy`
- [ ] A replay from an earlier checkpoint, with a different outcome

## Trainer notes

- **Warm-up answers:** 1 Auto, 2 Manager, 3 Reject (personal travel), 4 Manager + Finance, 5 Reject (no receipt), 6 Reject (upgrade).
- **Why `interrupt` needs a checkpointer:** the paused state has to be saved somewhere. Without one, LangGraph raises an error that says a checkpointer is required.
- **Resume behaviour:** on resume, the node that called `interrupt` **runs again from its first line**, and `interrupt` returns the resume value. Keep side effects (such as payments) out of nodes that interrupt. That's why `pay` is its own node.
- **Common errors:**
  - `KeyError: 'decision'` on resume: pass `--decision`.
  - The model picks the wrong category (for example `other` for a family weekend trip): improve the `Field(description=...)` text. This is a good live demo of structured output.
  - Starting a thread ID that already finished just shows `DONE`. Use a new `--thread` for each claim.
- **Timing:** only `extract` calls the model, so after one model call everything is instant. That makes this a fast, satisfying lab even on a slow model.
- Delete `day-11/checkpoints.db` (or the solution's copy) to reset all threads.
- Solution: `day-11/solution/expense_graph.py`.
