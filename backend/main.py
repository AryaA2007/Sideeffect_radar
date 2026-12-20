"""SideEffect Radar API.

Run from the backend folder:
    py -m uvicorn main:app --reload --port 8000
Then open http://localhost:8000/docs to try every endpoint.

Settings (environment variables, set in Render):
    DATABASE_URL     Supabase connection string. Not set = local SQLite file.
    ALLOWED_ORIGINS  Extra frontend URLs, comma-separated (e.g. the Vercel URL).
    ADMIN_KEY        Secret for POST /admin/reseed. Not set = reseed is switched off.
"""
import os
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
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


class ReportIn(BaseModel):
    consent: bool
    medicine: str
    text: str
    source: Optional[str] = "web"   # web, qr, google_form, whatsapp, pharmacy_app, asha


@app.get("/health")
def health():
    return {"status": "ok", "demo_data": db.has_demo_data()}


@app.post("/report", status_code=201)
def create_report(body: ReportIn):
    if not body.consent:
        raise HTTPException(status_code=422, detail="Consent is required")
    if not body.medicine.strip():
        raise HTTPException(status_code=422, detail="Please enter the medicine name, or Don't know")
    if len(body.text.strip()) < 8:
        raise HTTPException(status_code=422, detail="Please describe what happened in a little more detail")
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