"""
GreenLoop app — local SQLite storage for pilot responses
=======================================================

Two tables:
  responses    one row per participant. The row id is a random code, NOT linked
               to any person. It also holds a short anonymous RETURN CODE
               (e.g. GL-7KQ2) the participant can type in later to continue.
  commitments  one row per action a participant commits to, with the date they
               committed and the date they marked it done (self-reported).

Only calendar dates are stored (no times), and the app never asks for names,
phone numbers, emails or addresses. The .db file lives in app/data/, which is
excluded from git.
"""

from __future__ import annotations

import csv
import io
import json
import secrets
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
COMMITMENTS = """
CREATE TABLE IF NOT EXISTS commitments (
    response_id    TEXT NOT NULL,
    action_id      TEXT NOT NULL,
    budget         TEXT NOT NULL,       -- which plan it came from: '10000' or 'none'
    saving_kg      REAL NOT NULL,       -- estimated CO2 saving per year shown on the plan card
    p_adopt        REAL NOT NULL,       -- the model's chance shown on the card (simulated data)
    committed_date TEXT NOT NULL,       -- YYYY-MM-DD
    done_date      TEXT,                -- YYYY-MM-DD when marked done, else NULL
    PRIMARY KEY (response_id, action_id)
)
"""
# Return codes avoid look-alike characters (no 0/O, 1/I/L), so they are easy to copy by hand.
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def connect(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute(SCHEMA)
    con.execute(COMMITMENTS)
    # Databases made before the return code existed get the column added once.
    cols = {r["name"] for r in con.execute("PRAGMA table_info(responses)")}
    if "return_code" not in cols:
        con.execute("ALTER TABLE responses ADD COLUMN return_code TEXT")
    return con


def new_return_code(con) -> str:
    """A random code like GL-7KQ2 that no other participant has (31^4, about 920,000 codes)."""
    while True:
        code = "GL-" + "".join(secrets.choice(CODE_ALPHABET) for _ in range(4))
        if con.execute("SELECT 1 FROM responses WHERE return_code = ?", (code,)).fetchone() is None:
            return code


def create_response(path) -> str:
    """New anonymous participant who has just given consent. Returns its random id."""
    rid = uuid.uuid4().hex[:12]
    with connect(path) as con:
        con.execute("INSERT INTO responses (response_id, created_date, consent, return_code) "
                    "VALUES (?, ?, 1, ?)", (rid, date.today().isoformat(), new_return_code(con)))
    return rid


def normalise_code(code: str) -> str:
    """'gl-7kq2', 'GL 7KQ2' and '7kq2' all become 'GL-7KQ2'."""
    code = "".join((code or "").split()).upper().replace("-", "")
    return "GL-" + code.removeprefix("GL")


def find_by_code(path, code: str) -> str | None:
    """The participant id for a return code, or None if no one has it."""
    with connect(path) as con:
        row = con.execute("SELECT response_id FROM responses WHERE return_code = ?",
                          (normalise_code(code),)).fetchone()
    return row["response_id"] if row else None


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


# ---------------------------------------------------------------------------
# Commitments and done-marks (self-reported; dates only)
# ---------------------------------------------------------------------------

def commit(path, rid, action_id, budget, saving_kg, p_adopt, today=None) -> None:
    """Record a commitment. Committing again to the same action changes nothing."""
    with connect(path) as con:
        con.execute("INSERT OR IGNORE INTO commitments (response_id, action_id, budget, saving_kg, "
                    "p_adopt, committed_date) VALUES (?, ?, ?, ?, ?, ?)",
                    (rid, action_id, budget, float(saving_kg), float(p_adopt),
                     (today or date.today()).isoformat()))


def uncommit(path, rid, action_id) -> None:
    """Remove a commitment that is not done yet (people may change their mind)."""
    with connect(path) as con:
        con.execute("DELETE FROM commitments WHERE response_id = ? AND action_id = ? AND done_date IS NULL",
                    (rid, action_id))


def set_done(path, rid, action_id, done: bool, today=None) -> None:
    """Mark a committed action as done today, or undo the mark (e.g. tapped by mistake)."""
    with connect(path) as con:
        con.execute("UPDATE commitments SET done_date = ? WHERE response_id = ? AND action_id = ?",
                    ((today or date.today()).isoformat() if done else None, rid, action_id))


def commitments(path, rid) -> list[dict]:
    """This participant's commitments, oldest first."""
    with connect(path) as con:
        rows = con.execute("SELECT * FROM commitments WHERE response_id = ? "
                           "ORDER BY committed_date, action_id", (rid,)).fetchall()
    return [dict(r) for r in rows]


def ward_progress(path) -> dict:
    """
    Per ward, totals over ALL participants:
        {ward_id: {"people": p, "committed": n, "done": m}}
    people = how many participants in the ward have committed to something.
    Aggregate counts only: nothing about any one participant leaves this function.
    """
    with connect(path) as con:
        rows = con.execute("SELECT c.response_id, r.profile_json, c.done_date FROM commitments c "
                           "JOIN responses r ON r.response_id = c.response_id").fetchall()
    out, people = {}, {}
    for r in rows:
        if not r["profile_json"]:
            continue
        ward = json.loads(r["profile_json"]).get("ward_id")
        w = out.setdefault(ward, {"people": 0, "committed": 0, "done": 0})
        w["committed"] += 1
        w["done"] += r["done_date"] is not None
        people.setdefault(ward, set()).add(r["response_id"])
    for ward, ids in people.items():
        out[ward]["people"] = len(ids)
    return out


# Profile fields written to the export (no personal identifiers exist to begin with).
EXPORT_PROFILE = ["household_size", "income_band", "dwelling_type", "electricity_kwh_month",
                  "has_ac", "ac_hours_day", "lighting_type", "primary_mode", "km_month",
                  "secondary_mode", "secondary_km_month", "diet_type", "waste_kg_person_day",
                  "segregates_waste", "composts", "water_lpcd", "ward_id"]


def export_csv(path, topics, domains) -> str:
    """
    All stored responses as CSV text: profile, quiz answers, scores, footprint,
    plans shown, and the self-reported commitments and done-marks with dates.
    The return code is NOT exported: anyone holding it could continue as that
    participant.
    """
    with connect(path) as con:
        rows = con.execute("SELECT * FROM responses ORDER BY created_date, response_id").fetchall()
        acts = con.execute("SELECT * FROM commitments ORDER BY committed_date, action_id").fetchall()
    by_rid = {}
    for a in acts:
        by_rid.setdefault(a["response_id"], []).append(a)
    out = io.StringIO()
    header = (["response_id", "created_date", "consent"] + EXPORT_PROFILE
              + ["quiz_answers"] + [f"knowledge_{t}" for t in topics]
              + [f"footprint_{d}_kg" for d in domains] + ["footprint_total_kg"]
              + ["plan_budget_10000", "plan_no_limit"]
              # e.g. "E1@2026-11-30;T5@2026-12-01": action id @ date (self-reported)
              + ["committed_actions", "done_actions"])
    w = csv.writer(out)
    w.writerow(header)
    for r in rows:
        prof = json.loads(r["profile_json"]) if r["profile_json"] else {}
        ans = json.loads(r["answers_json"]) if r["answers_json"] else []
        sc = json.loads(r["scores_json"]) if r["scores_json"] else {}
        fp = json.loads(r["footprint_json"]) if r["footprint_json"] else {}
        plans = json.loads(r["plans_json"]) if r["plans_json"] else {}
        mine = by_rid.get(r["response_id"], [])
        w.writerow([r["response_id"], r["created_date"], r["consent"]]
                   + [prof.get(k, "") for k in EXPORT_PROFILE]
                   # e.g. "QE3:1;QT1:0" — question id and whether it was answered correctly
                   + [";".join(f"{a['id']}:{int(a['correct'])}" for a in ans)]
                   + [round(sc[t], 4) if t in sc else "" for t in topics]
                   + [round(fp[d], 2) if d in fp else "" for d in domains]
                   + [round(fp["total"], 2) if "total" in fp else ""]
                   + [" ".join(plans.get("10000", [])), " ".join(plans.get("none", []))]
                   + [";".join(f"{c['action_id']}@{c['committed_date']}" for c in mine),
                      ";".join(f"{c['action_id']}@{c['done_date']}" for c in mine if c["done_date"])])
    return out.getvalue()
