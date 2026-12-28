"""A complete agent in about 60 lines. Label every "# LABEL ME" with MODEL, INSTRUCTIONS, TOOLS, MEMORY or LOOP.

Run from the course folder:
    uv run day-03/starter/tiny_agent.py "What happened on work order 17, and does it qualify for a service credit?"
"""

import json
import sqlite3
import sys

from helix import DB_PATH, model_name, openai_client

MAX_STEPS = 5  # LABEL ME

client = openai_client()  # LABEL ME

# LABEL ME
SYSTEM = (
    "You are the Helix Medical Systems service agent. Use the work_order_status tool to look up work orders. "
    "Credit rule: a work order qualifies for a service credit if the downtime was longer than 24 hours, "
    "unless it was cancelled. Answer in two short sentences."
)


def work_order_status(work_order_id: int) -> str:  # LABEL ME
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    row = con.execute(
        "SELECT w.id, w.site_id, p.name, w.job_type, w.downtime_hours, w.status "
        "FROM work_orders w JOIN products p ON p.id = w.product_id WHERE w.id = ?",
        (work_order_id,),
    ).fetchone()
    con.close()
    if row is None:
        return f"No work order with id {work_order_id}."
    return json.dumps(dict(zip(["id", "site", "product", "job_type", "downtime_hours", "status"], row)))


TOOLS = [  # LABEL ME
    {
        "type": "function",
        "function": {
            "name": "work_order_status",
            "description": "Look up a Helix Medical Systems work order by id.",
            "parameters": {
                "type": "object",
                "properties": {"work_order_id": {"type": "integer"}},
                "required": ["work_order_id"],
            },
        },
    }
]


def run(question: str) -> str:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]  # LABEL ME
    for _ in range(MAX_STEPS):  # LABEL ME
        reply = client.chat.completions.create(model=model_name(), messages=messages, tools=TOOLS)
        message = reply.choices[0].message
        messages.append(message.model_dump(exclude_none=True))  # LABEL ME
        if not message.tool_calls:  # LABEL ME
            return message.content or ""
        for call in message.tool_calls:
            result = work_order_status(**json.loads(call.function.arguments))  # LABEL ME
            print(f"  🔧 {call.function.name}({call.function.arguments}) -> {result}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})  # LABEL ME
    return "I ran out of steps before finishing."


if __name__ == "__main__":
    print(run(" ".join(sys.argv[1:]) or "What happened on work order 17, and does it qualify for a service credit?"))
