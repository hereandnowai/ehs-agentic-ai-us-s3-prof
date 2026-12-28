# Day 23 · The Universal Service Port: Build an MCP Server

**Thu, 3 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 9 · Lab 9.1

> **Mission briefing:** Five Helix Medical Systems teams (field service, billing, quality, the service desk and training) want their AI assistants to read and update service tickets. One uses Claude, one uses VS Code, one runs a LangGraph agent... Five custom integrations would take a month. Instead, you build **one MCP server** today: a universal service port, like the standard connector on a patient monitor, so every MCP-speaking app can plug into the ticket system right away.

## What you'll ship today

- `tickets_server.py`: an MCP server built with FastMCP, with **tools** (`list_tickets`, `update_ticket_status`), a **resource** (`ticket://{id}`) and a **prompt** (`triage_ticket`).
- A `--read-only` mode that removes the write tool completely.
- Proof from MCP Inspector (or `try_server.py`) that every piece works and that bad input is rejected.

## Before the session

```bash
cd course
uv sync --inexact --group agents     # adds mcp 1.30.0, langchain-mcp-adapters, a2a-sdk
uv run data/make_db.py               # only if data/helix.db is missing
node --version                       # MCP Inspector needs Node.js 22 or newer
```

No Node? Skip the Inspector steps and use `try_server.py`, which does the same checks from Python.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **Spaghetti Count** | Whole group, whiteboard |
| 0:10–0:30 | Mission 1: Tools, resource and prompt | Pairs |
| 0:30–0:45 | Mission 2: Meet MCP Inspector | Pairs |
| 0:45–1:00 | Mission 3: The write tool and read-only mode | Pairs |
| 1:00–1:15 | Mission 4: **Break the Port** | Team against team |
| 1:15–1:30 | Show and tell, checkpoint | Whole group |

## Warm-up: Spaghetti Count (10 min)

On the whiteboard, draw 5 AI apps on the left (Claude, VS Code, ChatGPT, LangGraph agent, CrewAI agent) and 4 systems on the right (service tickets, work orders, product catalog, policies).

1. **Round 1:** volunteers draw one line for every custom integration (every app to every system). Count the lines: 5 × 4 = **20**.
2. **Round 2:** draw one MCP server per system and one MCP client per app. Count again: 5 + 4 = **9**.
3. **Bonus:** a sixth app arrives. How many new lines in round 1? In round 2?

That's the whole reason MCP exists. Today you build one of those 4 servers.

## Mission 1: Tools, resource and prompt (20 min)

Open `starter/tickets_server.py`. The server works on its own copy of the tickets (`tickets.sqlite`, created on first run), so you can change statuses freely.

MCP has three building blocks, and you add one of each:

| Block | Decorator | Who uses it | Yours |
|---|---|---|---|
| Tool | `@mcp.tool()` | The **model** calls it | `list_tickets(status, owner, limit)` |
| Resource | `@mcp.resource("ticket://{ticket_id}")` | The **app** reads it, like a file | One ticket with the customer's name and tier |
| Prompt | `@mcp.prompt()` | The **user** picks it from a menu | `triage_ticket(ticket_id)` |

FastMCP turns your type hints and docstrings into the schema the client sees. `status: Literal["open", "in_progress", "closed"]` becomes an enum, so a client can't send anything else.

## Mission 2: Meet MCP Inspector (15 min)

```bash
npx @modelcontextprotocol/inspector uv run day-23/starter/tickets_server.py
```

A browser tab opens. Click **Connect**, then explore:
1. **Tools → list_tickets**: run it with `status = open`. How many tickets come back?
2. **Resources → Resource Templates → ticket://{ticket_id}**: read ticket 7. Who is the customer?
3. **Prompts → triage_ticket**: fill in `ticket_id = 7` and look at the text a host would send to its model.

No browser? The CLI mode is fast for checks:

```bash
npx @modelcontextprotocol/inspector --cli uv run day-23/starter/tickets_server.py --method tools/list
```

Or run everything from Python:

```bash
uv run day-23/starter/try_server.py
```

## Mission 3: The write tool and read-only mode (15 min)

1. Fill in `update_ticket_status(ticket_id, status)`. Raise `ValueError` when the ticket doesn't exist. FastMCP turns the exception into an error result (`isError: true`) instead of crashing.
2. Register it **only** when the server is not read-only:
   ```python
   if not READ_ONLY:
       mcp.tool()(update_ticket_status)
   ```
3. Restart Inspector with `--read-only` at the end of the command. The tool is **gone** from the list, not just disabled.

A host can't misuse a tool it can't see. That's least privilege, and you'll meet it again on Day 30.

## Mission 4: Break the Port (15 min)

Each team gets 5 minutes to attack the *other* team's server through Inspector or `try_server.py`. One point for each attack that gets through:
- a status that sounds real but isn't allowed: `"awaiting_parts"`
- a ticket that doesn't exist: `9999`
- a negative or huge `limit`: `-1`, `100000`
- `update_ticket_status` in read-only mode
- a ticket ID as text: `"seven"`

Then fix whatever got through and retest. Expected for the first attack:

```
Break it: update_ticket_status(7, 'awaiting_parts')
  isError: True | Error executing tool update_ticket_status: 1 validation error ... Input should be 'open', 'in_progress' or 'closed'
```

## Boss level

1. Add a tool, `overdue_tickets()`, that returns every ticket past its `due_at` that isn't closed. Compare your answer with the solution: how many are overdue?
2. Serve over HTTP instead of stdio: `mcp.run(transport="streamable-http")`, then connect Inspector to `http://127.0.0.1:8000/mcp` with the **Streamable HTTP** transport. For a stateless deployment (the direction of the newer MCP spec), create the server with `FastMCP(..., stateless_http=True)`.

## Checkpoint

- [ ] Inspector (or `try_server.py`) lists 2 tools, 1 resource template and 1 prompt.
- [ ] `ticket://7` returns the ticket with the customer's name and tier.
- [ ] An invalid status returns `isError: true`, and the server keeps running.
- [ ] With `--read-only`, `update_ticket_status` isn't in the tool list.

## Trainer notes

- **Versions:** we use the official `mcp` SDK **1.30.0**, which includes FastMCP at `mcp.server.fastmcp`. `mcp` 2.x exists, but `langchain-mcp-adapters` 0.3.2 and CrewAI 1.15.33 require `mcp<2`. The separate `fastmcp` package (4.x) has a similar API but isn't used here.
- **Inspector:** `@modelcontextprotocol/inspector` 2.13.0 was current on 1 Nov 2026. The first `npx` run downloads it (about 30 seconds). The UI shows a session token in the terminal: open the link it prints.
- **Lists in results:** a tool returning `list[dict]` shows as several text blocks in Inspector, one per row. That's normal.
- **Reset the data:** delete `day-23/starter/tickets.sqlite`; the next run copies a fresh one.
- **Common errors:**
  - Inspector says "Connection closed": the server crashed on start. Run `uv run day-23/starter/tickets_server.py` directly to see the traceback. A server started that way waits silently on stdin; press Ctrl+C to stop it.
  - Printing in a stdio server breaks the protocol. `print()` writes to stdout, which is the MCP channel. Log to stderr instead.
- **Warm-up answers:** 20 and 9 lines; a sixth app adds 4 lines without MCP and 1 with it.
- **Mission 2 answers:** `list_tickets(status=open)` returns 10 tickets (the default `limit`; 14 are open in total). Ticket 7 ("Device tracker shows our autoclave at the wrong hospital") belongs to **Imran Das**, Basic tier.
- **Boss level answer:** 18 tickets are overdue on the session date (every ticket that isn't closed; the last due date is 3 Nov 2026).
- Solutions: `solution/tickets_server.py`, `solution/try_server.py`.
