"""Database layer for SideEffect Radar (SQLite, no extra installs).

Every function here returns data in exactly the shapes written in
"SideEffect Radar: Frontend-Backend Contract".
"""
import os
import sqlite3
from datetime import datetime, timedelta, timezone

from extractor import extract

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "sideeffect.db")


def now_utc():
    return datetime.now(timezone.utc)


def to_iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                text TEXT NOT NULL,
                medicine TEXT,
                drug_raw TEXT,
                drug TEXT,
                no_reaction INTEGER NOT NULL DEFAULT 0,
                method TEXT NOT NULL,
                is_synthetic INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'web'
            );
            CREATE TABLE IF NOT EXISTS extractions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_id INTEGER NOT NULL REFERENCES reports(id),
                phrase TEXT NOT NULL,
                term TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_reports_created ON reports(created_at);
            CREATE INDEX IF NOT EXISTS idx_extractions_report ON extractions(report_id);
            """
        )
        # Older databases were made before the source column existed: add it.
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(reports)")]
        if "source" not in cols:
            conn.execute("ALTER TABLE reports ADD COLUMN source TEXT NOT NULL DEFAULT 'web'")


SOURCES = {"web", "qr", "google_form", "whatsapp", "pharmacy_app", "asha", "synthetic"}


def clean_source(source):
    source = (source or "web").strip().lower()
    return source if source in SOURCES else "web"


def add_report(text, medicine, created_at=None, is_synthetic=False, conn=None, source="web"):
    """Run the extractor, store the report, return the POST /report response.

    Pass an open `conn` to add many reports in one go (seed.py does this);
    otherwise a connection is opened and saved for this one report.
    """
    result = extract(text, medicine)
    created = to_iso(created_at or now_utc())
    source = "synthetic" if is_synthetic else clean_source(source)
    own_conn = conn is None
    if own_conn:
        conn = connect()
    try:
        cur = conn.execute(
            """INSERT INTO reports (created_at, text, medicine, drug_raw, drug,
                                    no_reaction, method, is_synthetic, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (created, text, medicine, result["drug_raw"], result["drug"],
             int(result["no_reaction"]), result["method"], int(is_synthetic), source),
        )
        report_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO extractions (report_id, phrase, term) VALUES (?, ?, ?)",
            [(report_id, e["phrase"], e["term"]) for e in result["effects"]],
        )
        if own_conn:
            conn.commit()
    finally:
        if own_conn:
            conn.close()
    return {
        "report_id": report_id,
        "created_at": created,
        "drug_raw": result["drug_raw"],
        "drug": result["drug"],
        "effects": result["effects"],
        "no_reaction": result["no_reaction"],
        "method": result["method"],
        "source": source,
    }


def has_demo_data():
    with connect() as conn:
        row = conn.execute("SELECT 1 FROM reports WHERE is_synthetic = 1 LIMIT 1").fetchone()
    return row is not None


def list_reports(limit=20):
    limit = max(1, min(int(limit), 100))
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, created_at, text, drug, no_reaction, source FROM reports "
            "ORDER BY created_at DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        items = []
        for r in rows:
            terms = [x["term"] for x in conn.execute(
                "SELECT term FROM extractions WHERE report_id = ? ORDER BY id", (r["id"],))]
            items.append({
                "report_id": r["id"],
                "created_at": r["created_at"],
                "text": r["text"],
                "drug": r["drug"],
                "effects": terms,
                "no_reaction": bool(r["no_reaction"]),
                "source": r["source"],
            })
    return {"items": items}


def list_sources():
    with connect() as conn:
        rows = conn.execute(
            "SELECT source, COUNT(*) AS n FROM reports GROUP BY source ORDER BY n DESC, source"
        ).fetchall()
    return {"items": [{"source": r["source"], "reports": r["n"]} for r in rows]}


def list_drugs():
    with connect() as conn:
        rows = conn.execute(
            "SELECT drug, COUNT(*) AS n FROM reports WHERE drug IS NOT NULL "
            "GROUP BY drug ORDER BY n DESC, drug"
        ).fetchall()
    return {"items": [{"drug": r["drug"], "reports": r["n"]} for r in rows]}


def signals(drug=None, days=30):
    days = max(1, min(int(days), 365))
    since = to_iso(now_utc() - timedelta(days=days))
    where = "r.created_at >= ?"
    params = [since]
    if drug:
        where += " AND r.drug = ?"
        params.append(drug)
    with connect() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM reports r WHERE {where}", params).fetchone()[0]
        rows = conn.execute(
            f"""SELECT e.term, COUNT(*) AS n
                FROM extractions e JOIN reports r ON r.id = e.report_id
                WHERE {where}
                GROUP BY e.term ORDER BY n DESC, e.term""",
            params,
        ).fetchall()
    return {
        "drug": drug or None,
        "days": days,
        "total_reports": total,
        "items": [{"term": r["term"], "count": r["n"]} for r in rows],
    }


def alerts():
    """Flag a (drug, side effect) pair when the last 24 h has at least 3 reports
    and more than 2x its daily average over the 14 days before that."""
    now = now_utc()
    day_ago = to_iso(now - timedelta(hours=24))
    window_start = to_iso(now - timedelta(days=15))
    with connect() as conn:
        rows = conn.execute(
            """SELECT r.drug, e.term,
                      SUM(CASE WHEN r.created_at >= ? THEN 1 ELSE 0 END) AS recent,
                      SUM(CASE WHEN r.created_at <  ? THEN 1 ELSE 0 END) AS before
               FROM extractions e JOIN reports r ON r.id = e.report_id
               WHERE r.drug IS NOT NULL AND r.created_at >= ?
               GROUP BY r.drug, e.term""",
            (day_ago, day_ago, window_start),
        ).fetchall()
    items = []
    for r in rows:
        recent, average = r["recent"], r["before"] / 14
        if recent >= 3 and recent > 2 * average:
            ratio = recent / average if average > 0 else float(recent)
            items.append({
                "drug": r["drug"],
                "term": r["term"],
                "count_24h": recent,
                "daily_average": round(average, 1),
                "ratio": round(ratio, 1),
            })
    items.sort(key=lambda x: -x["ratio"])
    return {"items": items}