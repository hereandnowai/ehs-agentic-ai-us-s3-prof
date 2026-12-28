"""Day 27 solution: run Mission Control with tracing switched on.

    uv run day-27/solution/run_traced.py "Work order 39 took 26 hours. Credit?"
    uv run day-27/solution/run_traced.py --chaos "Work order 39 took 26 hours. Credit?"
    uv run day-27/solution/run_traced.py --xray "..."   # no Langfuse server needed
"""

import argparse
import json
import os
import sys
from pathlib import Path

from langfuse import propagate_attributes

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "catchup"))
from mission_control import ask  # noqa: E402

from tracing import make_tracer, print_tree  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="*")
    parser.add_argument("--chaos", action="store_true", help="make get_order return the wrong work order")
    parser.add_argument("--xray", action="store_true", help="print the trace locally instead of sending it")
    args = parser.parse_args()
    if args.chaos:
        os.environ["HELIX_CHAOS"] = "1"
    question = " ".join(args.question) or "Work order 39 took 26 hours. Is the hospital owed a credit?"

    langfuse, handler, exporter = make_tracer(xray=args.xray)
    with propagate_attributes(session_id="day-27", user_id="trainee",
                              tags=["day-27", "chaos" if args.chaos else "normal"]):
        with langfuse.start_as_current_observation(name="mission-control", as_type="agent") as root:
            result = ask(question, callbacks=[handler])
            root.update(input=question, output=result["answer"])
    langfuse.flush()

    print(json.dumps(result, indent=2))
    if exporter:
        print("\n🩻 X-ray trace")
        print_tree(exporter)
    else:
        print("\nOpen Langfuse and find the newest trace with tag 'day-27'.")
