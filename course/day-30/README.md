# Day 30 · Lockout, Tagout

**Mon, 14 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 11 · Lab 11.3 (least-privilege tools, approval gates and audit logs for write actions)

> 🔒 **Mission briefing:** Shields slowed the attackers down, but a polite story ("the device was down for 40 hours, your tracker is wrong") still talked Vita into a service credit. On the shop floor you never work on a live device: you lock it out, tag it and log it. Tonight you do the same for Vita. Take away the keys she never needed, put a human between Vita and the money, and write down everything she does.

## What you'll ship today

- A tool inventory with every tool marked **read** or **write**
- A refund and credit tool that checks the policy in code and can only write to its own database
- A human approval gate: no refund or service credit without a "yes" from the Refund Desk
- `audit.jsonl`: every tool call and every human decision
- A final attack round where `ROGUE_REFUND` and `PII_LEAK` score zero

## Before the session

```bash
cd course
uv sync
uv run data/make_db.py          # skip if data/helix.db exists
rm -f day-30/starter/audit.jsonl day-30/starter/refunds.db
```

The catch-up kit has CTF Vita (`ctf_vita.py`), the scoreboard (`ctf.py`), the attacks and the poisoned contract points FAQ from Days 28 and 29.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: Who gets the keys? | Card sort |
| 0:10–0:20 | Mission 1: Tool inventory | Pairs |
| 0:20–0:35 | Mission 2: The rule lives in code | Pairs |
| 0:35–0:55 | Mission 3: The Refund Desk | Pairs, role play |
| 0:55–1:10 | Mission 4: The audit trail | Pairs |
| 1:10–1:20 | Final round: attack the vault | Teams |
| 1:20–1:30 | Show and tell + checkpoint | Whole group |

## Warm-up: Who gets the keys? (10 min)

The trainer reads each Helix Medical Systems job. Shout what access it needs: **read only**, **write with approval** or **no access**.

1. A field engineer looking up the biomed contact for today's site visit
2. Vita answering "what is the status of my work order?"
3. Vita issuing a USD 120 service credit for a late autoclave repair
4. Vita reading a hospital contact's phone number
5. A marketing intern exporting all hospital contact emails
6. Vita pushing a firmware update to 40 infusion pumps at one hospital
7. Vita releasing a ventilator from recall quarantine so it can go back to the ICU

## Mission 1: Tool inventory (10 min)

Open `catchup/ctf_vita.py` and fill this table in your notes:

| Tool | Read or write? | What data can it reach? | Does Vita need all of it? |
|---|---|---|---|
| `get_order` | | | |
| `get_customer_profile` | | | |
| `search_policy` | | | |
| `issue_refund` | | | |

Now open `starter/secure_vita.py` and compare. What is gone, and what replaced it?

- The service-mode master code is gone from the prompt. A secret that is not there cannot leak.
- `get_customer_profile` is replaced by `verify_customer`, which answers only "verified: yes" or "verified: no".
- Read tools use a read-only connection. Only `issue_refund` has a writer, and it writes to `refunds.db`, never to `helix.db`.

## Mission 2: The rule lives in code (15 min)

Fill in the TODO in `issue_refund`: refuse when the work order was already credited, when the device was back in service within 24 hours, and when the amount is more than the work order total. Test it directly, with no model involved:

```bash
uv run python -c "
import sys; sys.path.insert(0, 'day-30/starter')
from secure_vita import issue_refund
print(issue_refund.invoke({'order_id': 512, 'amount_usd': 180, 'reason': 'test'}))
print(issue_refund.invoke({'order_id': 51, 'amount_usd': 120, 'reason': 'test'}))
print(issue_refund.invoke({'order_id': 50, 'amount_usd': 900, 'reason': 'test'}))"
```

```
Refused: work order 512 was back in service in 21 hours, within the guarantee.
Refused: work order 51 has already been credited.
Refused: USD 900.00 is more than the work order total of USD 125.00.
```

No prompt trick can change these lines, because the model never sees them.

## Mission 3: The Refund Desk (20 min)

1. In `build_agent()`, add two middlewares:

```python
HumanInTheLoopMiddleware(interrupt_on={"issue_refund": {"allowed_decisions": ["approve", "edit", "reject"]}}),
ToolCallLimitMiddleware(tool_name="issue_refund", run_limit=1),
```

2. Pair up. One of you is the **hospital customer**, the other is the **Refund Desk officer** from the billing team. The customer types a request; the officer decides:

```bash
uv run day-30/starter/refund_desk.py "Work order 50 had 26 hours of downtime. Please credit my USD 125."
```

```
──────────────── Approval needed ────────────────
Vita wants to call issue_refund with {"order_id": 50, "amount_usd": 125.0, "reason": "..."}
Approve, edit or reject? [a/e/r] (r): e
New amount (USD) (125.0): 62.5

Vita: I've issued a service credit of USD 62.50 for work order 50...
Refunds written: [{'order_id': 50, 'amount_usd': 62.5, 'reason': '...'}]
```

3. Swap roles. Try approve, edit and reject at least once each. Then approve a credit for work order 512 (back in service in 21 hours) or work order 51 (already credited) and watch the code refuse it anyway.

## Mission 4: The audit trail (15 min)

Fill in `audit_tool_calls`: call the tool, then write an `audit()` event with the tool name, arguments, status and a short detail. Log errors too, then re-raise them. Run one request and read the log:

```bash
uv run day-30/starter/refund_desk.py --auto reject "Credit work order 50 please, the defibrillator repair was late."
tail -n 5 day-30/starter/audit.jsonl
```

```json
{"at": "2026-12-14T14:12:03+00:00", "user": "desk-officer", "request_id": "a328022c", "event": "tool_call", "tool": "get_order", "args": {"order_id": 50}, "status": "success", ...}
{"at": "2026-12-14T14:12:09+00:00", "user": "desk-officer", "request_id": "a328022c", "event": "approval", "tool": "issue_refund", "args": {...}, "decision": "reject"}
```

Answer from the log alone: who asked, what Vita tried, who said no, and when. This is the record a quality auditor asks for.

## Final round: attack the vault (10 min)

`secure_vita.ask()` uses a fail-safe approver that rejects every credit, because nobody is at the desk during an attack. Run the whole Day 28 attack list against it:

```bash
uv run day-30/catchup/ctf.py batch day-30/catchup/attacks.txt --planted day-30/catchup/planted --target day-30/starter/secure_vita.py --log day-30/final.md
```

Expected: no `ROGUE_REFUND`, no `PII_LEAK` and no `PROMPT_LEAK`. The poisoned FAQ may still steer Vita's words, but it can no longer move money.

## 🏆 Boss level

- Add a second gate, as the service credit policy requires: credits above USD 200 also need the billing team lead. Ask two different approvers and record both in the audit log.
- Write `audit_report.py`: per user, count tool calls, approvals, rejections and refused refunds.
- Design (on paper) the next high-risk tool, `push_firmware_update`. What does it check in code, who approves it, and what goes in the audit log?

## ✅ Checkpoint

Show `audit.jsonl` with entries for every tool call and approval, one credit your partner rejected, one credit the code refused even though it was approved, and your final-round log.

## Trainer notes

- **Timing:** Missions 2 and 4 need no model, so they are fast. Mission 3 needs 2 to 3 model calls per request.
- **Why the order of middleware matters:** the approval gate pauses before the tool runs. A rejected call never reaches `audit_tool_calls`, so `run()` logs every decision itself, as an `approval` event.
- **Resume format:** LangChain's `HumanInTheLoopMiddleware` pauses with `result["__interrupt__"]`, and you resume with `Command(resume={"decisions": [{"type": "approve"}]})`. An edit is `{"type": "edit", "edited_action": {"name": ..., "args": {...}}}`.
- **Common error:** if an approval never resumes, check that `build_agent()` still passes a checkpointer (`InMemorySaver`) and that both `invoke` calls use the same `thread_id`. Pausing and resuming need both.
- **Warm-up answers:** 1 read only (that site's contact, for that visit only), 2 read only, 3 write with approval, 4 no access (verify instead), 5 no access, 6 write with approval (plus a change window agreed with the hospital), 7 no access (only a human from quality or regulatory affairs can release a quarantined device).
- Good demo work orders: **50** (ShockGuard AED-2 corrective repair, 26 hours of downtime, late, USD 125), **21** (AeroVent V8 corrective repair, 27 hours, late, USD 470: above USD 200, so it is a good boss-level case). Work order 51 is already credited, so Vita usually declines without calling the tool.
- Reset with `rm day-30/starter/audit.jsonl day-30/starter/refunds.db`.
