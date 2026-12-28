"""Machine-Down Responder: an agent that reacts to a machine alarm and takes action under the plant SOP."""

import csv
import json
import os
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

load_dotenv()
DATA = Path(__file__).parent / "data"  # reference data the agent reads
OUT = DATA / "out"  # everything the agent does is appended here (audit trail)


# ---------- small CSV helpers ----------

# Read a CSV file into a list of dicts (empty list if the file doesn't exist yet).
def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# Append one row to a CSV in data/out/, writing the header the first time.
def append_csv(name: str, row: dict) -> None:
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)


# Current time as a short string for the audit trail.
def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------- READ tools: the agent looks things up ----------

@tool
def get_machine(machine_id: str) -> str:
    """Get a machine's type, skill (mill/laser/vision), cell and current status."""
    for row in read_csv(DATA / "machines.csv"):
        if row["machine_id"].lower() == machine_id.strip().lower():
            row["status"] = machine_status(row["machine_id"])
            return json.dumps(row)
    return f"No machine with ID {machine_id}."


@tool
def lookup_alarm(machine_id: str, code: str) -> str:
    """Look up an alarm code in the manual for this machine. Returns severity, quality_risk, fix steps and spare part."""
    machine = next((m for m in read_csv(DATA / "machines.csv")
                    if m["machine_id"].lower() == machine_id.strip().lower()), None)
    if machine is None:
        return f"No machine with ID {machine_id}."
    for row in read_csv(DATA / "alarms.csv"):
        if row["machine_type"] == machine["machine_type"] and row["code"].lower() == code.strip().lower():
            return json.dumps(row)
    return f"UNKNOWN ALARM: {code} is not in the {machine['machine_type']} manual. Do not guess its meaning."


@tool
def recent_history(machine_id: str, code: str) -> str:
    """Count how often this alarm code happened on this machine in the last 90 days, with the log entries."""
    since = date.today() - timedelta(days=90)
    rows = [
        r for r in read_csv(DATA / "maintenance_log.csv")
        if r["machine_id"].lower() == machine_id.lower()
        and r["code"].lower() == code.lower()
        and date.fromisoformat(r["date"]) >= since
    ]
    return json.dumps({"same_code_last_90_days": len(rows), "entries": rows})


@tool
def find_contact(covers: str) -> str:
    """Find the on-call person who covers a skill (mill, laser, vision, quality) or a cell name (e.g. 'Knee femoral cell')."""
    people = [p for p in read_csv(DATA / "contacts.csv")
              if p["covers"].lower() == covers.strip().lower() and p["on_call"] == "yes"]
    return json.dumps(people) if people else f"Nobody on call for {covers}."


# ---------- ACTION tools: the agent changes things ----------

@tool
def create_work_order(machine_id: str, code: str, priority: str, summary: str) -> str:
    """Create a maintenance work order. priority must be HIGH or NORMAL. Returns the work order ID."""
    wo_id = f"WO-{len(read_csv(OUT / 'work_orders.csv')) + 1001}"
    append_csv("work_orders.csv", {"wo_id": wo_id, "created": now(), "machine_id": machine_id,
                                   "code": code, "priority": priority.upper(), "summary": summary})
    return f"Created {wo_id}."


@tool
def reserve_part(part_no: str, wo_id: str) -> str:
    """Reserve one spare part from stock for a work order. Tells you if it is out of stock."""
    part = next((p for p in read_csv(DATA / "spares.csv") if p["part_no"] == part_no), None)
    if part is None:
        return f"Part {part_no} does not exist."
    if wo_id not in {w["wo_id"] for w in read_csv(OUT / "work_orders.csv")}:
        return f"REFUSED: {wo_id} is not a real work order. Use the ID returned by create_work_order."
    reserved = sum(1 for r in read_csv(OUT / "reservations.csv") if r["part_no"] == part_no)
    if int(part["stock_qty"]) - reserved <= 0:
        return f"OUT OF STOCK: {part_no} ({part['description']}). Tell the technician to expedite."
    append_csv("reservations.csv", {"time": now(), "part_no": part_no, "wo_id": wo_id, "bin": part["bin_location"]})
    return f"Reserved 1 x {part_no} ({part['description']}) from bin {part['bin_location']} for {wo_id}."


@tool
def notify(person: str, message: str) -> str:
    """Send a message to a person (technician, quality engineer or cell lead)."""
    append_csv("notifications.csv", {"time": now(), "to": person, "message": message})
    return f"Message sent to {person}."


@tool
def hold_machine(machine_id: str, reason: str) -> str:
    """Put a machine on HOLD so nobody runs it. Only a technician can release it, never the agent."""
    append_csv("machine_status.csv", {"time": now(), "machine_id": machine_id, "status": "HOLD", "reason": reason})
    return f"{machine_id} is now on HOLD."


@tool
def quarantine_parts(machine_id: str, reason: str) -> str:
    """Quarantine all parts made on this machine since its last good check, for quality review."""
    append_csv("quarantine.csv", {"time": now(), "machine_id": machine_id, "reason": reason})
    return f"Parts from {machine_id} since the last good check are quarantined."


# Latest status for a machine from the audit trail (RUNNING if never held).
def machine_status(machine_id: str) -> str:
    rows = [r for r in read_csv(OUT / "machine_status.csv") if r["machine_id"] == machine_id]
    return rows[-1]["status"] if rows else "RUNNING"


# The SOP lives in a plain text file, so engineers can change behaviour without touching code.
SOP = (DATA / "sop.md").read_text(encoding="utf-8")

model = ChatOpenAI(
    model=os.getenv("MODEL", "qwen/qwen3.7-flash"),
    base_url=os.getenv("BASE_URL", "https://openrouter.ai/api/v1"),
    api_key=os.getenv("OPENROUTER_API_KEY", "missing-key"),
    temperature=0,
)

TOOLS = [get_machine, lookup_alarm, recent_history, find_contact,
         create_work_order, reserve_part, notify, hold_machine, quarantine_parts]
ACTIONS = {"create_work_order", "reserve_part", "notify", "hold_machine", "quarantine_parts"}

agent = create_agent(model, tools=TOOLS, system_prompt=SOP)


# Send an alarm event to the agent and return its report plus every step it took.
def handle_alarm(machine_id: str, code: str) -> dict:
    event = f"ALARM EVENT at {now()}: machine {machine_id} raised alarm {code}. Handle it per the SOP."
    result = agent.invoke({"messages": [{"role": "user", "content": event}]}, {"recursion_limit": 40})
    results = {m.tool_call_id: m.content for m in result["messages"] if isinstance(m, ToolMessage)}
    steps = [
        {"tool": c["name"], "kind": "act" if c["name"] in ACTIONS else "read",
         "args": c["args"], "result": results.get(c["id"], "")}
        for m in result["messages"] if isinstance(m, AIMessage) for c in m.tool_calls
    ]
    return {"report": result["messages"][-1].content, "steps": steps}


# Current plant state for the UI: machine statuses plus everything the agent has written.
def plant_board() -> dict:
    machines = read_csv(DATA / "machines.csv")
    for m in machines:
        m["status"] = machine_status(m["machine_id"])
    return {
        "machines": machines,
        "work_orders": read_csv(OUT / "work_orders.csv"),
        "notifications": read_csv(OUT / "notifications.csv"),
        "quarantine": read_csv(OUT / "quarantine.csv"),
        "reservations": read_csv(OUT / "reservations.csv"),
    }


# Wipe everything the agent did, so the demo can start again.
def reset_plant() -> None:
    shutil.rmtree(OUT, ignore_errors=True)


if __name__ == "__main__":
    out = handle_alarm("M5X-01", "AL-2104")
    for s in out["steps"]:
        print(f"[{s['kind'].upper():4}] {s['tool']}({s['args']}) -> {s['result'][:90]}")
    print("\n" + out["report"])
