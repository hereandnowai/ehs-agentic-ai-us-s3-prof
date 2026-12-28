# Day 24 · Agents Without Borders: MCP Meets A2A

**Fri, 4 Dec 2026** · 7:30–9:00 PM IST / 8:00–9:30 AM CST · Module 9 · Labs 9.2 and 9.3

> **Mission briefing:** The service operations team's LangGraph agent needs files, customer data and service tickets. That's three MCP servers. It also needs the marketing team's copywriter (busy writing the Helix Remote Care launch emails), a **CrewAI** agent that lives in a different environment and can't even be installed next to LangGraph (remember the Day 21 dependency clash?). Today you connect them all: **MCP for agent-to-tool**, **A2A for agent-to-agent**.

## What you'll ship today

- `ops_agent.py`: one LangGraph agent using **three MCP servers** at once, which writes `out/overdue_summary.md`.
- `marketing_a2a_server.py`: the CrewAI copywriter published as an **A2A server** with an Agent Card.
- `a2a_client.py`: discovers the copywriter from its card and sends it a task.
- The full run: the Ops agent delegates an apology letter to the CrewAI agent across environments, and saves `out/apology.md`.

## Before the session

```bash
cd course
uv sync --inexact --group agents        # main environment: mcp, langchain-mcp-adapters, a2a-sdk
uv sync --project crew                  # CrewAI environment (from Day 21)
uv run data/make_db.py                  # only if data/helix.db is missing
```

Catch-up kit: `starter/servers/` contains all three MCP servers, including a copy of the Day 23 ticket server, so you don't need Day 23.

## Run of show (90 min)

| Time | Block | Format |
|---|---|---|
| 0:00–0:10 | Warm-up: **MCP or A2A?** | Whole group, quick-fire vote |
| 0:10–0:30 | Mission 1: One agent, three MCP servers | Pairs |
| 0:30–0:50 | Mission 2: Publish the CrewAI agent over A2A | Pairs |
| 0:50–1:05 | Mission 3: Discover and delegate | Pairs |
| 1:05–1:20 | Mission 4: **The Grand Handoff** | Pairs, then class demo |
| 1:20–1:30 | Show and tell, checkpoint | Whole group |

## Warm-up: MCP or A2A? (10 min)

The trainer reads each connection. Left hand up = **MCP** (an agent using a tool or data). Right hand up = **A2A** (an agent asking another agent to do a job).

1. A LangGraph agent reads the ticket database.
2. A service desk agent asks the billing team's agent to decide a service credit.
3. VS Code's assistant writes a file.
4. A CrewAI crew in Dallas asks a Google ADK agent in Bengaluru to translate a field safety notice.
5. An agent calls the cyclone-warning API for the Chennai coast.
6. A field service agent orders a replacement CT tube from a supplier's agent, and the order takes 2 days to confirm.

Rule of thumb: if the other side **thinks** and might take its time, it's A2A. If it just **does**, it's MCP. (Answers in the trainer notes.)

## Mission 1: One agent, three MCP servers (20 min)

The three servers in `starter/servers/`:

| Server | Tools |
|---|---|
| `fs_server.py` | `list_files`, `read_file`, `write_file`, sandboxed to `day-24/out/` |
| `customers_server.py` | `customer_profile(customer_id)`: **TODO**, you write it |
| `tickets_server.py` | `list_tickets`, `overdue_tickets`, `update_ticket_status` (from Day 23) |

1. Fill in `customer_profile` in `starter/servers/customers_server.py`: name, hospital, tier and home site, plus `{"work_orders": {status: count}}`.
2. In `starter/ops_agent.py`, connect all three with `MultiServerMCPClient({...}, tool_name_prefix=True)`. The prefix turns `write_file` into `files_write_file`, so two servers can't clash on a name.
3. Run the MCP-only task:

```bash
uv run day-24/starter/ops_agent.py --mcp-only
```

Expected (wording and order will vary):

```
Tools: ['files_list_files', 'files_read_file', 'files_write_file', 'customers_customer_profile', 'tickets_list_tickets', 'tickets_overdue_tickets', 'tickets_update_ticket_status']
  -> tickets_overdue_tickets()
  -> customers_customer_profile(customer_id=21)
  ...
  -> files_write_file(name='overdue_summary.md', content='| Ticket | Title | ...')
Agent: There are 24 overdue tickets; the 3 oldest are summarised in overdue_summary.md.
```

Open `day-24/out/overdue_summary.md`. Spot-check one row against `tickets_server` in Inspector or `sqlite3`.

## Mission 2: Publish the CrewAI agent over A2A (20 min)

Open `starter/marketing_a2a_server.py`. It runs in the **CrewAI environment**. The CrewAI part (`write_copy`) is done; you make it speak A2A.

1. **The Agent Card**: add one `AgentSkill` (id, name, description, tags, examples). The card is the agent's business card: it's how strangers find out what it can do.
2. **The executor**: in `execute()`, call `updater.start_work()`, run `write_copy(...)` with `asyncio.to_thread` (CrewAI is synchronous), attach the text with `updater.add_artifact([new_text_part(text)], name="customer_message")`, then `updater.complete()`.
3. Start it in its own terminal and leave it running:

```bash
uv run --project crew day-24/starter/marketing_a2a_server.py
```

4. Open http://127.0.0.1:9999/.well-known/agent-card.json in your browser. That JSON is all another agent needs.

## Mission 3: Discover and delegate (15 min)

In a **second terminal**, in the main environment, fill in `send_task()` in `starter/a2a_client.py`: resolve the card, `create_client(...)`, send a `SendMessageRequest` with a **user** message, and read the task's artifacts.

```bash
uv run day-24/starter/a2a_client.py "Write a two-line welcome message for hospitals joining the Gold service contract."
```

Expected:

```
Found agent: Nebula Noodles Copywriter v1.0.0
  skill: Write a customer message: Apologies, updates and announcements for customers, under 120 words.

Task: Write a two-line welcome message for new customers on Mars.

Welcome to Nebula Noodles, Mars! Hot noodles are now just a warp lane away ...
```

Two Python environments, two frameworks, one HTTP conversation. Neither side imports the other.

## Mission 4: The Grand Handoff (15 min)

1. Fill in `delegate_to_marketing` in `ops_agent.py`. The docstring tells the Ops agent when to call the copywriter.
2. With the marketing server still running:

```bash
uv run day-24/starter/ops_agent.py
```

The Ops agent finds overdue tickets, looks up customers, writes the summary, **asks the CrewAI agent for an apology** over A2A, and saves it as `out/apology.md`.

3. **Class demo:** one pair runs their marketing server on the projector machine. Every other pair points `MARKETING_URL` in `a2a_client.py` at the projector machine's IP (start the server with `HOST = "0.0.0.0"`, and use that IP in the card's URL), so the whole room delegates to one shared agent.

## Boss level

- **Streaming:** switch to `ClientConfig(streaming=True)` and print every event (`response.WhichOneof("payload")`). You'll see the task move through *working* to *completed*.
- **A second skill:** add `field_safety_notice` to the card, and route on it in `execute()` by checking the request text.

## Checkpoint

- [ ] `ops_agent.py --mcp-only` lists 7 prefixed tools and writes `out/overdue_summary.md`.
- [ ] The Agent Card loads in the browser.
- [ ] `a2a_client.py` gets a message back from the CrewAI agent.
- [ ] The full run saves `out/apology.md`, written by the CrewAI agent and requested by the LangGraph agent.

## Trainer notes

- **Versions:** `mcp` 1.30.0 and `langchain-mcp-adapters` 0.3.2 in the main environment; `a2a-sdk` 1.3.0 in **both** environments; CrewAI 1.15.33 only in `crew/`. a2a-sdk 1.x uses the A2A **1.0** protocol: protobuf types (`a2a.types`), `create_agent_card_routes` and `create_jsonrpc_routes` with Starlette, and `create_client(...)`. Tutorials for 0.2/0.3 (`A2AStarletteApplication`, `A2AClient`) use the old API.
- **Common errors:**
  - `Message must be from a user`: the client sent `new_text_message(...)` without `role=Role.ROLE_USER` (the helper's default role is agent).
  - `Connection refused` on port 9999: the marketing server isn't running, or it crashed. Check its terminal.
  - `address already in use`: an old server is still running. Find it with `lsof -i :9999` and stop it.
  - MCP tools fail with `Connection closed`: a server crashed on start. Run it directly (`uv run day-24/starter/servers/customers_server.py`) to see the traceback, then Ctrl+C.
- **Small models skip steps:** in our test with a small local model (`gemma4:e2b`), the tools and the A2A delegation all worked, but the agent left a placeholder instead of a customer name in one row and never saved `apology.md`. Use a stronger model, or split the task into two runs (summary first, then apology). It's a good discussion point: protocols don't fix weak planning.
- **Run time:** the full Ops run makes 6 to 10 LLM calls, plus 1 to 2 inside the crew. Hosted models take 1 to 2 minutes; laptop models 10 or more. The A2A client waits up to 10 minutes.
- **Reset:** delete `day-24/out/` and `day-24/starter/servers/tickets.sqlite`.
- **Warm-up answers:** 1 MCP, 2 A2A, 3 MCP, 4 A2A, 5 MCP, 6 A2A (long-running tasks are a core A2A feature).
- Solutions: everything in `solution/`. Stop both servers at the end of the session (Ctrl+C).
