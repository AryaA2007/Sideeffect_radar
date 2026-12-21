"""Load the synthetic rows into the database so the dashboard has data.

Run from the backend folder:  py seed.py
(The deployed backend runs this automatically when its database is empty,
and again when POST /admin/reseed is called.)

- Removes any earlier synthetic rows (real reports are kept).
- Spreads the 500 synthetic rows over the last 28 days.
- Adds 6 extra synthetic Dolo + chakkar reports in the last 12 hours,
  so the alerts panel has a spike to show in the demo.
Every seeded row is marked synthetic, which turns on the "Demo data" banner.
"""
import csv
import os
import random
from datetime import timedelta

import db

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "data", "synthetic_clean.csv")

SPIKE_TEXTS = [
    "Dolo lene ke baad chakkar aa raha tha",
    "Dolo 650 li thi, uske baad thoda chakkar jaisa laga",
    "Dolo khane ke baad sir ghoom raha tha",
    "Dolo 650 ke baad chakar aaya, phir theek ho gaya",
    "dolo lene ke kuch der baad chakkar sa feel hua",
    "Dolo ke baad chakkar aur kamzori lag rahi thi",
]


def run_seed(verbose=True):
    db.init_db()
    random.seed(42)
    now = db.now_utc()

    with open(CLEAN, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    items = []
    for r in rows:
        when = now - timedelta(days=1) - timedelta(minutes=random.randint(0, 27 * 24 * 60))
        items.append((r["text"], r["medicine_field"], when))
    for i, text in enumerate(SPIKE_TEXTS):
        items.append((text, "Dolo 650", now - timedelta(hours=1 + i * 2)))

    with db.session() as conn:  # one save at the end: fast, and all-or-nothing
        db.delete_synthetic(conn)
        db.add_reports_bulk(conn, items)
    if verbose:
        print(f"  {len(items)} rows added")

    return len(rows) + len(SPIKE_TEXTS)


if __name__ == "__main__":
    n = run_seed()
    where = "Supabase (DATABASE_URL)" if db.USE_PG else db.DB_PATH
    print(f"Seeded {n} synthetic reports into {where}")
    print("Alerts now:", db.alerts()["items"])