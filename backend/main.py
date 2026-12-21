"""SideEffect Radar API.

Run from the backend folder:
    py -m uvicorn main:app --reload --port 8000
Then open http://localhost:8000/docs to try every endpoint.

Settings (environment variables, set in Render):
    DATABASE_URL     Supabase connection string. Not set = local SQLite file.
    ALLOWED_ORIGINS  Extra frontend URLs, comma-separated (e.g. the Vercel URL).
    ADMIN_KEY        Secret for POST /admin/reseed. Not set = reseed is switched off.
    FORM_KEY         Secret the Google Form script sends; its reports skip the rate limit.
    RATE_LIMIT       Reports allowed per device per 10 minutes (default 10).
"""
import hashlib
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
import seed

app = FastAPI(title="SideEffect Radar API")

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
] + [o.strip().rstrip("/") for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_db()
if not db.has_demo_data():
    seed.run_seed(verbose=False)  # first start on an empty database: load the demo data


# ---------- rate limiting (privacy-friendly) ----------
# Each device is identified only by a salted hash of its IP address, kept in memory.
# Nothing about the device is written to the database, and the salt changes on every restart.
RATE_LIMIT = int(os.environ.get("RATE_LIMIT", "10"))
RATE_WINDOW_SECONDS = 10 * 60
_SALT = secrets.token_hex(16)
_hits = defaultdict(deque)
_lock = threading.Lock()


def _device_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "?")
    return hashlib.sha256((_SALT + ip).encode()).hexdigest()


def _allow(key: str) -> bool:
    now = time.monotonic()
    with _lock:
        hits = _hits[key]
        while hits and now - hits[0] > RATE_WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= RATE_LIMIT:
            return False
        hits.append(now)
        return True


class ReportIn(BaseModel):
    consent: bool
    medicine: str
    text: str
    source: Optional[str] = "web"   # web, qr, google_form, whatsapp, pharmacy_app, asha


@app.get("/health")
def health():
    return {"status": "ok", "demo_data": db.has_demo_data()}


@app.post("/report", status_code=201)
def create_report(body: ReportIn, request: Request, x_form_key: Optional[str] = Header(default=None)):
    if not body.consent:
        raise HTTPException(status_code=422, detail="Consent is required")
    if not body.medicine.strip():
        raise HTTPException(status_code=422, detail="Please enter the medicine name, or Don't know")
    if len(body.text.strip()) < 8:
        raise HTTPException(status_code=422, detail="Please describe what happened in a little more detail")
    form_key = os.environ.get("FORM_KEY", "")
    trusted = bool(form_key) and x_form_key == form_key  # the Google Form script
    if not trusted and not _allow(_device_key(request)):
        raise HTTPException(status_code=429,
                            detail="Too many reports from this device. Please try again in a few minutes.")
    return db.add_report(body.text.strip(), body.medicine.strip(), source=body.source)


@app.get("/reports")
def get_reports(limit: int = 20):
    return db.list_reports(limit)


@app.get("/sources")
def get_sources():
    return db.list_sources()


@app.get("/drugs")
def get_drugs():
    return db.list_drugs()


@app.get("/signals")
def get_signals(drug: Optional[str] = None, days: int = 30):
    return db.signals(drug, days)


@app.get("/alerts")
def get_alerts():
    return db.alerts()


@app.post("/admin/reseed")
def admin_reseed(x_admin_key: Optional[str] = Header(default=None)):
    """Reload the demo data (puts the spike back in the last 24 h). Real reports are kept."""
    key = os.environ.get("ADMIN_KEY", "")
    if not key or x_admin_key != key:
        raise HTTPException(status_code=403, detail="Not allowed")
    n = seed.run_seed(verbose=False)
    return {"status": "ok", "seeded": n}