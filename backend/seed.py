"""Load the synthetic rows into the database so the dashboard has data.

Run from the backend folder:  python seed.py

- Removes any earlier synthetic rows (real reports are kept).
- Spreads the 500 synthetic rows over the last 28 days.
- Adds 6 extra synthetic Dolo + chakkar reports in the last 12 hours,
  so the alerts panel has a spike to show in the demo.
Every seeded row is marked is_synthetic = 1, which turns on the
"Demo data" banner on the dashboard.
"""
import csv
import random
from datetime import timedelta

import db

CLEAN = "data/synthetic_clean.csv"

SPIKE_TEXTS = [
    "Dolo lene ke baad chakkar aa raha tha",
    "Dolo 650 li thi, uske baad thoda chakkar jaisa laga",
    "Dolo khane ke baad sir ghoom raha tha",
    "Dolo 650 ke baad chakar aaya, phir theek ho gaya",
    "dolo lene ke kuch der baad chakkar sa feel hua",
    "Dolo ke baad chakkar aur kamzori lag rahi thi",
]


def main():
    db.init_db()
    random.seed(42)
    now = db.now_utc()

    with open(CLEAN, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    conn = db.connect()
    try:
        conn.execute(
            "DELETE FROM extractions WHERE report_id IN "
            "(SELECT id FROM reports WHERE is_synthetic = 1)")
        conn.execute("DELETE FROM reports WHERE is_synthetic = 1")

        for i, r in enumerate(rows, start=1):
            when = now - timedelta(days=1) - timedelta(minutes=random.randint(0, 27 * 24 * 60))
            db.add_report(r["text"], r["medicine_field"], created_at=when,
                          is_synthetic=True, conn=conn)
            if i % 100 == 0:
                print(f"  {i} rows added...")

        for i, text in enumerate(SPIKE_TEXTS):
            when = now - timedelta(hours=1 + i * 2)
            db.add_report(text, "Dolo 650", created_at=when, is_synthetic=True, conn=conn)

        conn.commit()  # save everything at once (much faster than one save per row)
    finally:
        conn.close()

    print(f"Seeded {len(rows) + len(SPIKE_TEXTS)} synthetic reports into {db.DB_PATH}")
    print("Alerts now:", db.alerts()["items"])


if __name__ == "__main__":
    main()