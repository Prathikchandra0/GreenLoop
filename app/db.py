"""
GreenLoop app — local SQLite storage for pilot responses
=======================================================

One table, one row per participant. The row id is a random code, NOT linked to
any person. Only the calendar date is stored (no time), and the app never asks
for names, phone numbers, emails or addresses. The .db file lives in app/data/,
which is excluded from git.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import uuid
from datetime import date

SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
    response_id   TEXT PRIMARY KEY,
    created_date  TEXT NOT NULL,
    consent       INTEGER NOT NULL,
    profile_json  TEXT,
    quiz_json     TEXT,
    answers_json  TEXT,
    scores_json   TEXT,
    footprint_json TEXT,
    plans_json    TEXT
)
"""


def connect(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute(SCHEMA)
    return con


def create_response(path) -> str:
    """New anonymous participant who has just given consent. Returns its random id."""
    rid = uuid.uuid4().hex[:12]
    with connect(path) as con:
        con.execute("INSERT INTO responses (response_id, created_date, consent) VALUES (?, ?, 1)",
                    (rid, date.today().isoformat()))
    return rid


def update(path, rid: str, **fields) -> None:
    """Store one or more JSON fields for a participant, e.g. update(p, rid, profile_json={...})."""
    allowed = {"profile_json", "quiz_json", "answers_json", "scores_json", "footprint_json", "plans_json"}
    assert set(fields) <= allowed, set(fields) - allowed
    sets = ", ".join(f"{k} = ?" for k in fields)
    with connect(path) as con:
        con.execute(f"UPDATE responses SET {sets} WHERE response_id = ?",
                    [json.dumps(v) for v in fields.values()] + [rid])


def get(path, rid: str) -> dict | None:
    with connect(path) as con:
        row = con.execute("SELECT * FROM responses WHERE response_id = ?", (rid,)).fetchone()
    if row is None:
        return None
    return {k: (json.loads(row[k]) if k.endswith("_json") and row[k] else row[k]) for k in row.keys()}


# Profile fields written to the export (no personal identifiers exist to begin with).
EXPORT_PROFILE = ["household_size", "income_band", "dwelling_type", "electricity_kwh_month",
                  "has_ac", "ac_hours_day", "lighting_type", "primary_mode", "km_month",
                  "secondary_mode", "secondary_km_month", "diet_type", "waste_kg_person_day",
                  "segregates_waste", "composts", "water_lpcd", "ward_id"]


def export_csv(path, topics, domains) -> str:
    """All stored responses as CSV text: profile, quiz answers, scores, footprint, plans shown."""
    with connect(path) as con:
        rows = con.execute("SELECT * FROM responses ORDER BY created_date, response_id").fetchall()
    out = io.StringIO()
    header = (["response_id", "created_date", "consent"] + EXPORT_PROFILE
              + ["quiz_answers"] + [f"knowledge_{t}" for t in topics]
              + [f"footprint_{d}_kg" for d in domains] + ["footprint_total_kg"]
              + ["plan_budget_10000", "plan_no_limit"])
    w = csv.writer(out)
    w.writerow(header)
    for r in rows:
        prof = json.loads(r["profile_json"]) if r["profile_json"] else {}
        ans = json.loads(r["answers_json"]) if r["answers_json"] else []
        sc = json.loads(r["scores_json"]) if r["scores_json"] else {}
        fp = json.loads(r["footprint_json"]) if r["footprint_json"] else {}
        plans = json.loads(r["plans_json"]) if r["plans_json"] else {}
        w.writerow([r["response_id"], r["created_date"], r["consent"]]
                   + [prof.get(k, "") for k in EXPORT_PROFILE]
                   # e.g. "QE3:1;QT1:0" — question id and whether it was answered correctly
                   + [";".join(f"{a['id']}:{int(a['correct'])}" for a in ans)]
                   + [round(sc[t], 4) if t in sc else "" for t in topics]
                   + [round(fp[d], 2) if d in fp else "" for d in domains]
                   + [round(fp["total"], 2) if "total" in fp else ""]
                   + [" ".join(plans.get("10000", [])), " ".join(plans.get("none", []))])
    return out.getvalue()
