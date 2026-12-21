"""Database layer for SideEffect Radar.

Two modes, chosen automatically:
- DATABASE_URL is set (Render + Supabase): uses PostgreSQL, data survives restarts.
- DATABASE_URL is not set (your laptop): uses the local SQLite file backend/sideeffect.db.

Every function returns data in exactly the shapes written in
"SideEffect Radar: Frontend-Backend Contract".
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from extractor import extract

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "sideeffect.db")
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
USE_PG = bool(DATABASE_URL)

SOURCES = {"web", "qr", "google_form", "whatsapp", "pharmacy_app", "asha", "synthetic"}
DUPLICATE_WINDOW_MINUTES = 10  # same medicine + same text within this window = duplicate
COUNTED = "r.is_duplicate = 0"  # duplicates are stored and shown, but never counted in signals

SQLITE_SCHEMA = """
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
    source TEXT NOT NULL DEFAULT 'web',
    is_duplicate INTEGER NOT NULL DEFAULT 0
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

PG_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS reports (
        id BIGSERIAL PRIMARY KEY,
        created_at TEXT NOT NULL,
        text TEXT NOT NULL,
        medicine TEXT,
        drug_raw TEXT,
        drug TEXT,
        no_reaction INTEGER NOT NULL DEFAULT 0,
        method TEXT NOT NULL,
        is_synthetic INTEGER NOT NULL DEFAULT 0,
        source TEXT NOT NULL DEFAULT 'web',
        is_duplicate INTEGER NOT NULL DEFAULT 0
    )""",
    """CREATE TABLE IF NOT EXISTS extractions (
        id BIGSERIAL PRIMARY KEY,
        report_id BIGINT NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
        phrase TEXT NOT NULL,
        term TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_reports_created ON reports(created_at)",
    "CREATE INDEX IF NOT EXISTS idx_extractions_report ON extractions(report_id)",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS source TEXT NOT NULL DEFAULT 'web'",
    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS is_duplicate INTEGER NOT NULL DEFAULT 0",
    # Block Supabase's public REST API from these tables; our backend (the owner) still has full access.
    "ALTER TABLE reports ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE extractions ENABLE ROW LEVEL SECURITY",
]


def now_utc():
    return datetime.now(timezone.utc)


def to_iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def q(sql):
    """Write SQL with ? placeholders; PostgreSQL needs %s instead."""
    return sql.replace("?", "%s") if USE_PG else sql


def connect():
    """Open a raw connection. Rows can be read by column name in both modes."""
    if USE_PG:
        import psycopg  # only needed when DATABASE_URL is set
        from psycopg.rows import dict_row
        return psycopg.connect(DATABASE_URL, row_factory=dict_row, prepare_threshold=None)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def session():
    """Open a connection, save on success, always close."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with session() as conn:
        if USE_PG:
            for stmt in PG_SCHEMA:
                conn.execute(stmt)
        else:
            conn.executescript(SQLITE_SCHEMA)
            cols = [r["name"] for r in conn.execute("PRAGMA table_info(reports)")]
            if "source" not in cols:
                conn.execute("ALTER TABLE reports ADD COLUMN source TEXT NOT NULL DEFAULT 'web'")
            if "is_duplicate" not in cols:
                conn.execute("ALTER TABLE reports ADD COLUMN is_duplicate INTEGER NOT NULL DEFAULT 0")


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

    def write(c):
        duplicate_of = None
        if not is_synthetic:
            since = to_iso(now_utc() - timedelta(minutes=DUPLICATE_WINDOW_MINUTES))
            prev = c.execute(
                q("""SELECT id FROM reports
                     WHERE is_synthetic = 0 AND LOWER(TRIM(text)) = LOWER(TRIM(?))
                       AND LOWER(TRIM(medicine)) = LOWER(TRIM(?)) AND created_at >= ?
                     ORDER BY id DESC LIMIT 1"""),
                (text, medicine, since),
            ).fetchone()
            duplicate_of = prev["id"] if prev else None
        row = c.execute(
            q("""INSERT INTO reports (created_at, text, medicine, drug_raw, drug,
                                      no_reaction, method, is_synthetic, source, is_duplicate)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id"""),
            (created, text, medicine, result["drug_raw"], result["drug"],
             int(result["no_reaction"]), result["method"], int(is_synthetic), source,
             int(duplicate_of is not None)),
        ).fetchone()
        report_id = row["id"]
        flags["duplicate"] = duplicate_of is not None
        if result["effects"]:
            c.cursor().executemany(
                q("INSERT INTO extractions (report_id, phrase, term) VALUES (?, ?, ?)"),
                [(report_id, e["phrase"], e["term"]) for e in result["effects"]],
            )
        return report_id

    flags = {"duplicate": False}
    if conn is None:
        with session() as c:
            report_id = write(c)
    else:
        report_id = write(conn)

    return {
        "report_id": report_id,
        "created_at": created,
        "drug_raw": result["drug_raw"],
        "drug": result["drug"],
        "effects": result["effects"],
        "no_reaction": result["no_reaction"],
        "method": result["method"],
        "source": source,
        "duplicate": flags["duplicate"],
    }


def add_reports_bulk(conn, items):
    """Insert many synthetic reports quickly (used by seed.py).

    items: list of (text, medicine, created_at). On PostgreSQL this sends them in
    one batch instead of one network round trip per row.
    """
    rows, effects = [], []
    for text, medicine, created_at in items:
        res = extract(text, medicine)
        rows.append((to_iso(created_at), text, medicine, res["drug_raw"], res["drug"],
                     int(res["no_reaction"]), res["method"], 1, "synthetic"))
        effects.append(res["effects"])
    sql = q("""INSERT INTO reports (created_at, text, medicine, drug_raw, drug,
                                    no_reaction, method, is_synthetic, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id""")
    ids = []
    if USE_PG:
        cur = conn.cursor()
        cur.executemany(sql, rows, returning=True)
        while True:
            ids.append(cur.fetchone()["id"])
            if not cur.nextset():
                break
    else:
        for r in rows:
            ids.append(conn.execute(sql, r).fetchone()["id"])
    ext_rows = [(rid, e["phrase"], e["term"]) for rid, effs in zip(ids, effects) for e in effs]
    conn.cursor().executemany(
        q("INSERT INTO extractions (report_id, phrase, term) VALUES (?, ?, ?)"), ext_rows)
    return len(ids)


def delete_synthetic(conn):
    conn.execute(
        "DELETE FROM extractions WHERE report_id IN "
        "(SELECT id FROM reports WHERE is_synthetic = 1)")
    conn.execute("DELETE FROM reports WHERE is_synthetic = 1")


def has_demo_data():
    with session() as conn:
        row = conn.execute("SELECT 1 AS x FROM reports WHERE is_synthetic = 1 LIMIT 1").fetchone()
    return row is not None


def list_reports(limit=20):
    limit = max(1, min(int(limit), 100))
    with session() as conn:
        rows = conn.execute(
            q("SELECT id, created_at, text, drug, no_reaction, source, is_duplicate FROM reports "
              "ORDER BY created_at DESC, id DESC LIMIT ?"),
            (limit,),
        ).fetchall()
        ids = [r["id"] for r in rows]
        terms = {i: [] for i in ids}
        if ids:
            marks = ", ".join(["?"] * len(ids))
            for e in conn.execute(
                    q(f"SELECT report_id, term FROM extractions WHERE report_id IN ({marks}) ORDER BY id"),
                    ids).fetchall():
                terms[e["report_id"]].append(e["term"])
    items = [{
        "report_id": r["id"],
        "created_at": r["created_at"],
        "text": r["text"],
        "drug": r["drug"],
        "effects": terms[r["id"]],
        "no_reaction": bool(r["no_reaction"]),
        "source": r["source"],
        "duplicate": bool(r["is_duplicate"]),
    } for r in rows]
    return {"items": items}


def list_sources():
    with session() as conn:
        rows = conn.execute(
            "SELECT source, COUNT(*) AS n FROM reports WHERE is_duplicate = 0 "
            "GROUP BY source ORDER BY n DESC, source"
        ).fetchall()
    return {"items": [{"source": r["source"], "reports": r["n"]} for r in rows]}


def list_drugs():
    with session() as conn:
        rows = conn.execute(
            "SELECT drug, COUNT(*) AS n FROM reports WHERE drug IS NOT NULL AND is_duplicate = 0 "
            "GROUP BY drug ORDER BY n DESC, drug"
        ).fetchall()
    return {"items": [{"drug": r["drug"], "reports": r["n"]} for r in rows]}


def signals(drug=None, days=30):
    days = max(1, min(int(days), 365))
    since = to_iso(now_utc() - timedelta(days=days))
    where = f"r.created_at >= ? AND {COUNTED}"
    params = [since]
    if drug:
        where += " AND r.drug = ?"
        params.append(drug)
    with session() as conn:
        total = conn.execute(
            q(f"SELECT COUNT(*) AS n FROM reports r WHERE {where}"), params).fetchone()["n"]
        rows = conn.execute(
            q(f"""SELECT e.term, COUNT(*) AS n
                  FROM extractions e JOIN reports r ON r.id = e.report_id
                  WHERE {where}
                  GROUP BY e.term ORDER BY n DESC, e.term"""),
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
    with session() as conn:
        rows = conn.execute(
            q("""SELECT r.drug, e.term,
                        SUM(CASE WHEN r.created_at >= ? THEN 1 ELSE 0 END) AS recent,
                        SUM(CASE WHEN r.created_at <  ? THEN 1 ELSE 0 END) AS prior
                 FROM extractions e JOIN reports r ON r.id = e.report_id
                 WHERE r.drug IS NOT NULL AND r.created_at >= ? AND r.is_duplicate = 0
                 GROUP BY r.drug, e.term"""),
            (day_ago, day_ago, window_start),
        ).fetchall()
    items = []
    for r in rows:
        recent, average = int(r["recent"]), int(r["prior"]) / 14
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