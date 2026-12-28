"""Day 1 launch check: is the service bench ready?

Run from the course folder:  uv run day-01/solution/env_check.py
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

    py = sys.version_info
    table.add_row("Python", f"{py.major}.{py.minor}.{py.micro}")
    for package in PACKAGES:
        table.add_row(package, version(package))

    db_ready = DB_PATH.exists()
    if db_ready:
        con = sqlite3.connect(DB_PATH)
        for name in ["work_orders", "customers"]:
            count = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
            table.add_row(f"{name} rows", str(count))
        con.close()
    else:
        table.add_row("database", "missing: run  uv run data/make_db.py")

    console = Console()
    console.print(table)
    if (py.major, py.minor) == (3, 13) and db_ready:
        console.print("All systems go ✅", style="bold green")
    else:
        console.print("Not ready yet: fix the rows above", style="bold red")


if __name__ == "__main__":
    main()
