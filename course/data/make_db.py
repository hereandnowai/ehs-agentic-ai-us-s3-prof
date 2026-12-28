"""Build data/helix.db: the Helix Medical Systems company database used across the course.

Run from the course root:  uv run data/make_db.py
The data is generated with a fixed seed, so every learner gets the same rows.
All companies, hospitals and people in this file are fictional.
"""

import random
import sqlite3
from datetime import datetime, timedelta

from helix import DB_PATH

random.seed(42)

# Service sites. Travel surcharge is added to every work order handled by that site.
SITES = [
    ("blr-plant", "India", "Bengaluru Plant and Service Center", 0.0),
    ("dal-service", "USA", "Dallas Service Center", 0.0),
    ("pune-depot", "India", "Pune Repair Depot", 30.0),
    ("hou-field", "USA", "Houston Field Office", 50.0),
    ("chn-coastal", "India", "Chennai Coastal Service Center", 90.0),
]

# (id, name, category, list_price_usd, service_fee_usd, risk_class, hazards)
# risk_class: 1 = low, 2 = medium, 3 = high (life-supporting or life-sustaining)
PRODUCTS = [
    (1, "PulseView 300 Patient Monitor", "patient monitoring", 4200.00, 125.00, 2, "battery"),
    (2, "InfuSafe IP-5 Infusion Pump", "infusion", 2800.00, 110.00, 2, "battery,biohazard"),
    (3, "AeroVent V8 ICU Ventilator", "respiratory", 18500.00, 140.00, 3, "oxygen,high-voltage"),
    (4, "ShockGuard AED-2 Defibrillator", "cardiac", 1900.00, 95.00, 3, "high-voltage,battery"),
    (5, "ClearScan CT-64 Scanner", "imaging", 420000.00, 180.00, 2, "x-ray,high-voltage"),
    (6, "MagnaView 1.5T MRI", "imaging", 1150000.00, 200.00, 2, "magnetic-field,cryogen"),
    (7, "RayLite DR X-ray System", "imaging", 95000.00, 150.00, 2, "x-ray,high-voltage"),
    (8, "SteriMax 500 Autoclave", "sterilization", 32000.00, 120.00, 2, "steam,pressure"),
    (9, "DialyCare D4 Dialysis Machine", "dialysis", 26000.00, 135.00, 3, "biohazard,water"),
    (10, "SonoPro U7 Ultrasound", "imaging", 38000.00, 115.00, 2, ""),
    (11, "ThermaNest Neonatal Incubator", "neonatal", 15000.00, 130.00, 3, "oxygen,heat"),
    (12, "SurgiLite LED Surgical Light", "surgical", 7800.00, 60.00, 1, "heat"),
]

FIRST = ["Asha", "Daniel", "Meera", "Carlos", "Priya", "Arjun", "Grace", "Rahul", "Emily", "Vikram",
         "Sofia", "Michael", "Kavya", "James", "Nisha", "Robert", "Anita", "Suresh", "Laura", "Imran"]
LAST = ["Menon", "Patel", "Reddy", "Johnson", "Iyer", "Nguyen", "Kumar", "Garcia", "Okafor",
        "Shah", "Sharma", "Brown", "Nair", "Williams", "Das"]
HOSPITALS = [
    "St. Aurelia General Hospital", "Riverbend Medical Center", "Lakeside Children's Hospital",
    "Sunrise Heart Institute", "Greenfield Community Hospital", "Mercy Valley Clinic",
    "Northgate Cancer Centre", "Kaveri Multispeciality Hospital", "Brookside Dialysis Unit",
    "Pinecrest Surgical Center",
]
TIERS = ["Basic", "Basic", "Basic", "Gold", "Gold", "Platinum"]
JOB_TYPES = ["preventive", "corrective", "corrective", "calibration", "installation"]

TICKET_TITLES = [
    "Infusion pump shows occlusion alarm with no blockage",
    "Charged twice for one ventilator PM visit",
    "Service portal crashes when I upload a calibration report",
    "Cannot log in to the service portal after changing my email",
    "Field engineer left the CT room without a handover note",
    "Platinum contract discounts missing on last invoice",
    "Service credit for 30-hour MRI downtime not received",
    "Hazard label missing on returned AeroVent V8",
    "Contract renewal code GOLD24 rejected in the portal",
    "Request to delete our staff contact data",
    "Device tracker shows our autoclave at the wrong hospital",
    "Wrong part shipped: got X-ray detector cable instead of CT slip ring",
]
OWNERS = ["billing-team", "field-service", "account-team", "escalations"]


def build() -> None:
    DB_PATH.unlink(missing_ok=True)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript(
        """
        CREATE TABLE sites (id TEXT PRIMARY KEY, country TEXT, name TEXT, travel_surcharge_usd REAL);
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, list_price_usd REAL,
                               service_fee_usd REAL, risk_class INTEGER, hazards TEXT);
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, hospital TEXT, email TEXT, phone TEXT,
                                home_site TEXT REFERENCES sites(id), tier TEXT, joined_on TEXT);
        CREATE TABLE work_orders (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                                  site_id TEXT REFERENCES sites(id), product_id INTEGER REFERENCES products(id),
                                  job_type TEXT, units INTEGER, total_usd REAL, opened_at TEXT,
                                  downtime_hours INTEGER, status TEXT);
        CREATE TABLE tickets (id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id),
                              title TEXT, status TEXT, owner TEXT, priority TEXT,
                              created_at TEXT, due_at TEXT);
        """
    )
    cur.executemany("INSERT INTO sites VALUES (?,?,?,?)", SITES)
    cur.executemany("INSERT INTO products VALUES (?,?,?,?,?,?,?)", PRODUCTS)

    customers = []
    for cid in range(1, 51):
        first, last = random.choice(FIRST), random.choice(LAST)
        site = random.choice(SITES)[0]
        joined = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 900))
        customers.append((
            cid, f"{first} {last}", random.choice(HOSPITALS),
            f"{first.lower()}.{last.lower()}{cid}@example.com",
            f"+1-555-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
            site, random.choice(TIERS), joined.date().isoformat(),
        ))
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?,?,?)", customers)

    surcharge = {s[0]: s[3] for s in SITES}
    start = datetime(2026, 7, 1)
    work_orders = []
    for wid in range(1, 1001):
        customer = random.choice(customers)
        site = customer[5] if random.random() < 0.8 else random.choice(SITES)[0]
        product = random.choice(PRODUCTS)
        units = random.choice([1, 1, 1, 2, 2, 3])
        total = round(product[4] * units + surcharge[site], 2)
        opened_at = start + timedelta(minutes=random.randint(0, 122 * 24 * 60))
        hours = max(2, int(random.gauss(18, 6)))
        roll = random.random()
        if roll < 0.04:
            status = "cancelled"
        elif hours > 24:
            status = "credited" if random.random() < 0.6 else "late"
        else:
            status = "completed"
        work_orders.append((wid, customer[0], site, product[0], random.choice(JOB_TYPES), units,
                            total, opened_at.isoformat(timespec="minutes"), hours, status))
    cur.executemany("INSERT INTO work_orders VALUES (?,?,?,?,?,?,?,?,?,?)", work_orders)

    tickets = []
    for tid in range(1, 31):
        created = datetime(2026, 10, 1) + timedelta(hours=random.randint(0, 30 * 24))
        priority = random.choice(["low", "medium", "medium", "high"])
        due = created + timedelta(days={"low": 7, "medium": 3, "high": 1}[priority])
        tickets.append((
            tid, random.choice(customers)[0], random.choice(TICKET_TITLES),
            random.choice(["open", "open", "in_progress", "closed"]), random.choice(OWNERS),
            priority, created.isoformat(timespec="minutes"), due.isoformat(timespec="minutes"),
        ))
    cur.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?)", tickets)

    con.commit()
    con.close()


if __name__ == "__main__":
    build()
    print(f"Built {DB_PATH} with sites, products, customers (50), work_orders (1000), tickets (30).")
