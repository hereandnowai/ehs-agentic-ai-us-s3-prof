"""Service credit rate per site, with the three bugs fixed.

Policy (data/policies/service-sla-policy.md): a credit applies when a repair takes LONGER THAN 24 hours.
"""

import sqlite3
from collections import Counter

from helix import DB_PATH

GUARANTEE_HOURS = 24


def credit_rates() -> dict[str, tuple[int, float]]:
    con = sqlite3.connect(DB_PATH)
    rows = con.execute("SELECT site_id, downtime_hours, status FROM work_orders").fetchall()
    con.close()

    jobs = Counter()
    late = Counter()
    for site_id, hours, status in rows:
        if status == "cancelled":  # Bug 2: cancelled work orders never had a repair to time
            continue
        jobs[site_id] += 1  # Bug 3: use the site, not the country (the USA has two sites)
        if hours > GUARANTEE_HOURS:  # Bug 1: "longer than" means >, not >=
            late[site_id] += 1

    return {site: (jobs[site], late[site] / jobs[site]) for site in jobs}


if __name__ == "__main__":
    print(f"{'site':18} {'jobs':>6} {'credit rate':>12}")
    for site, (count, rate) in sorted(credit_rates().items()):
        print(f"{site:18} {count:6} {rate:12.1%}")
