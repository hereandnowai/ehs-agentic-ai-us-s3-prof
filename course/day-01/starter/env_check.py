"""Day 1 launch check: is the service bench ready?

Run from the course folder:  uv run day-01/starter/env_check.py
"""

import sqlite3
import sys
from importlib.metadata import version

from rich.console import Console
from rich.table import Table

from helix import DB_PATH

PACKAGES = ["langchain", "langgraph", "openai", "pydantic"]


def main() -> None:
    table = Table(title="Helix bench check")
    table.add_column("Item")
    table.add_column("Value")

    # TODO 1: add a row with the Python version (hint: sys.version_info)

    # TODO 2: add one row per package in PACKAGES with its installed version (hint: version("langchain"))

    # TODO 3: if DB_PATH exists, add the row counts for the work_orders and customers tables
    #         (hint: sqlite3.connect(DB_PATH).execute("SELECT COUNT(*) FROM work_orders").fetchone()[0])
    #         if it does not exist, add a row telling the learner to run: uv run data/make_db.py

    console = Console()
    console.print(table)
    # TODO 4: print "All systems go ✅" only when Python is 3.13 and the database exists


if __name__ == "__main__":
    main()
