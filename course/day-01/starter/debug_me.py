"""Service credit rate per site. Ops thinks the numbers are wrong. There are three bugs.

Find them with the VS Code debugger:  set a breakpoint inside the loop and press F5.
Policy (data/policies/service-sla-policy.md): a credit applies when a repair takes LONGER THAN 24 hours.
"""

import sqlite3
from collections import Counter

from helix import DB_PATH

GUARANTEE_HOURS = 24


def credit_rates() -> dict[str, float]:
    con = sqlite3.connect(DB_PATH)
    rows = con.execute(
        "SELECT w.site_id, s.country, w.downtime_hours, w.status FROM work_orders w JOIN sites s ON s.id = w.site_id"
    ).fetchall()
    con.close()

    jobs = Counter()
    late = Counter()
    for site_id, country, hours, status in rows:
        key = country.lower() if country == "USA" else site_id
        jobs[key] += 1
        if hours >= GUARANTEE_HOURS:
            late[key] += 1

    return {site: late[site] / jobs[site] for site in jobs}


if __name__ == "__main__":
    for site, rate in sorted(credit_rates().items()):
        print(f"{site:18} {rate:6.1%}")
