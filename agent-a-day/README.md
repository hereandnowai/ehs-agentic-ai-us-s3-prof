# One Agent a Day: Smith & Nephew Shop-Floor Agents

**Format:** 1-hour class. Each day, learners build one working agent with GitHub Copilot.
**Stack (same every day):** Python 3.13 + uv, LangChain 1.x (`create_agent`), OpenRouter (`qwen/qwen3.7-flash`, fallback `openai/gpt-6-luna`, set in `.env`; learners' laptops don't need a GPU), FastAPI backend, React (Vite) UI.
**Learners:** CNC programmers and maintenance technicians (5-axis and 4-axis mills, laser markers, vision systems).

**The test for every agent:** it starts from an **event or a goal**, **decides its own steps**, and **acts**: it creates, reserves, holds, files or sends something. A person reviews and approves. If it only answers questions, it's a chatbot and doesn't make the list.

All data is fictional. Don't send real programs, drawings or logs to OpenRouter without IT approval; use a local model for real data.

## Why one hour is enough

Day 1 builds the shell: backend, `api.py`, React board and Copilot rules file. From Day 2 on, learners copy the previous folder, and Copilot only rewrites the tools, the SOP/instructions file and the page. Every day ends with **"Break it"**, which practises Daniel's learning points: give enough context, audit the actions, and reject wrong ones.

## The agents

| # | Agent | For | Trigger | What it does by itself | New skill |
|---|---|---|---|---|---|
| 1 | **Invoice Desk** (`01-invoice-reader/`, chosen 17 Nov) | Both | Invoices arrive (PDF, scan, PNG, JPG, HEIC) | Reads each one with GPT-6 Luna, checks the maths in code, catches duplicates, writes rows into a new or existing .xlsx in the user's own columns, flags problems for a person | Vision + structured output + tools that write Excel |
| 1b | **Machine-Down Responder** (`01-machine-down-responder/`, spare) | Maint. | Machine alarm | Follows the SOP: holds the machine, raises a work order, reserves the spare, messages on-call staff, quarantines suspect parts | Tools that act, SOP as instructions |
| 2 | **First-Article Packager** | CNC | New program released | Gathers the drawing (checks it's the **current revision**), builds the checklist, probe plan, setup sheet and tool list, files the package, and sends the programmer the list of gaps | Structured output (Pydantic) |
| 3 | **Revision Change Agent** | CNC | Program revised | Compares old vs new parameters, writes the change note, updates the tool list, and routes it to quality for sign-off | Multi-step chain |
| 4 | **Repair Guide Agent** | Maint. | Work order opened | Searches the PDF manuals, attaches the right procedure pages, torque values and lockout steps to the work order, and messages the technician | RAG that acts (attaches) |
| 5 | **Past Strategy Agent** | CNC | New job created | Finds the 2–3 best past programs (same material, tolerance, finish) and attaches them with lessons learned to the job folder | RAG + metadata filters |
| 6 | **Cycle-Time Advisor** | CNC | Weekly / on request | Ranks safe cycle-time cuts; the programmer clicks Accept or Reject; accepted ones become change requests | SQL tool + human approval |
| 7 | **Tool Crib Agent** | Both | Every shift | Predicts tool run-out from tool-life logs and raises reorder requests above a threshold; a person approves | Scheduled agent, calculations |
| 8 | **Vision Drift Agent** | Maint. | Reject rate rises | Analyses camera reject trends, decides lighting vs focus vs real defect, opens a calibration WO or alerts quality, and charts it | Data analysis + routing |
| 9 | **Laser Mark Gatekeeper** | Both | Before a marking job | Checks UDI, lot and part number against the work order and spec; releases the job to the queue or raises a hold with a reason | Guardrails, pass/fail gate |
| 10 | **PM Scheduler** | Maint. | Every morning | Finds PM due (by date and run hours), books it into planned downtime, drafts the WOs and messages the technicians | Planning + writing to a DB |
| 11 | **Shift Handover Agent** | Both | End of shift | Collects the shift's alarms, WOs and holds, writes the handover, carries open issues forward, and sends it to the next shift | Memory (checkpointer) |
| 12 | **NCR Agent** | Both | Inspection failure | Drafts the nonconformance report, quarantines the lot, and assigns it to the quality engineer | Templates + structured output |
| 13 | **Alarm Photo Agent** | Maint. | Technician uploads an HMI photo | Reads the alarm from the photo and runs the Agent 1 SOP | Image input (vision-capable model) |
| 14 | **Machine-Down Squad** | Maint. | Machine alarm | A supervisor sends work to Diagnosis, Parts and Scheduling agents, then merges the result | Multi-agent: supervisor |
| 15 | **First-Article Team** | CNC | New program | Programmer agent drafts, Quality agent checks against the drawing, Reviewer approves or sends it back | Multi-agent: pipeline + reviewer |
| 16 | **Cycle-Time Review Board** | CNC | Change proposed | Optimizer proposes; Quality and Tool-Life agents challenge; the programmer decides | Multi-agent: debate |
| 17 | **Morning Production Briefing** | Both | 6 AM | Supervisor runs the Handover, Tool Crib, Vision Drift and PM agents and sends one briefing to the plant lead | Multi-agent capstone |
| 18 | **Demo Day** | Both | - | Teams demo their best agent to Daniel | - |

That's 18 classes, plus 3 buffer classes (Thanksgiving on Thu 26 Nov, and catch-up), filling the 21 sessions from Wed 18 Nov to Wed 16 Dec.

Agents 2, 3, 5 and 6 are Daniel's four CNC scenarios. The maintenance agents are our assumption until Daniel sends maintenance scenarios.
