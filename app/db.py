"""
GreenLoop app — local SQLite storage for pilot responses
=======================================================

Three tables:
  users        one row per account: nickname, password HASH, role, login lock.
  responses    one row per participant: a random row id plus the account number
               (user_id) it belongs to.
  commitments  one row per action a participant commits to, with the date they
               committed and the date they marked it done (self-reported).

Answers and actions carry calendar dates only (no times); the one time stored is
how long an account stays locked. The app never asks for real names, phone
numbers, emails or addresses. The .db file lives in app/data/, which is
excluded from git.
"""

from __future__ import annotations

import csv
import io
import json
import sqlite3
import uuid
from datetime import date, datetime, timedelta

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
USERS = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,   -- 'Ravi' and 'ravi' count as the same name
    password_hash TEXT NOT NULL,                         -- a one-way hash, never the password
    role          TEXT NOT NULL CHECK (role IN ('participant', 'researcher')),
    created_date  TEXT NOT NULL,                         -- YYYY-MM-DD
    failed_logins INTEGER NOT NULL DEFAULT 0,            -- wrong passwords in a row
    locked_until  TEXT                                   -- ISO date-time, or NULL if not locked
)
"""
MAX_FAILED_LOGINS = 5     # wrong passwords in a row before the account is locked
LOCK_MINUTES = 15         # how long it stays locked


def connect(path):
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA secure_delete = ON")    # overwrite deleted data in the file, not just hide it
    con.execute(SCHEMA)
    con.execute(COMMITMENTS)
    con.execute(USERS)
    # Databases made before accounts existed get the user_id column added once.
    # (Old rows keep user_id = NULL; an old 'return_code' column is simply no longer used.)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(responses)")}
    if "user_id" not in cols:
        con.execute("ALTER TABLE responses ADD COLUMN user_id INTEGER REFERENCES users(user_id)")
    return con


# ---------------------------------------------------------------------------
# Users (authentication data). Passwords are hashed in app/auth.py BEFORE they
# reach this file, so the database never sees a plain password.
# ---------------------------------------------------------------------------

def create_user(path, username: str, password_hash: str, role: str = "participant") -> int | None:
    """Add an account. Returns the new user_id, or None if the username is already taken."""
    try:
        with connect(path) as con:
            cur = con.execute("INSERT INTO users (username, password_hash, role, created_date) "
                              "VALUES (?, ?, ?, ?)",
                              (username, password_hash, role, date.today().isoformat()))
            return cur.lastrowid
    except sqlite3.IntegrityError:          # the UNIQUE username (or a bad role) was rejected
        return None


def get_user(path, username: str) -> dict | None:
    with connect(path) as con:
        row = con.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    return dict(row) if row else None


def get_user_by_id(path, user_id: int) -> dict | None:
    with connect(path) as con:
        row = con.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def is_locked(user: dict, now: datetime | None = None) -> bool:
    """True while the account is locked after too many wrong passwords."""
    if not user.get("locked_until"):
        return False
    return (now or datetime.now()) < datetime.fromisoformat(user["locked_until"])


def record_failed_login(path, user_id: int, now: datetime | None = None) -> None:
    """Count one wrong password; lock the account after MAX_FAILED_LOGINS in a row."""
    now = now or datetime.now()
    with connect(path) as con:
        con.execute("UPDATE users SET failed_logins = failed_logins + 1 WHERE user_id = ?", (user_id,))
        n = con.execute("SELECT failed_logins FROM users WHERE user_id = ?", (user_id,)).fetchone()[0]
        if n >= MAX_FAILED_LOGINS:
            until = (now + timedelta(minutes=LOCK_MINUTES)).isoformat(timespec="seconds")
            con.execute("UPDATE users SET locked_until = ?, failed_logins = 0 WHERE user_id = ?",
                        (until, user_id))


def reset_failed_logins(path, user_id: int) -> None:
    """After a correct password: forget earlier mistakes and any old lock."""
    with connect(path) as con:
        con.execute("UPDATE users SET failed_logins = 0, locked_until = NULL WHERE user_id = ?",
                    (user_id,))


def set_password(path, user_id: int, password_hash: str) -> None:
    """Replace the stored hash (the password itself never reaches this file)."""
    with connect(path) as con:
        con.execute("UPDATE users SET password_hash = ? WHERE user_id = ?", (password_hash, user_id))


def delete_participant(path, user_id: int) -> bool:
    """
    Delete everything about one participant: commitments, response and account.
    One transaction: either all of it is deleted, or (after an error) nothing is.
    Researcher accounts are never deleted here. Returns True if it was deleted.
    """
    with connect(path) as con:
        row = con.execute("SELECT role FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if row is None or row["role"] != "participant":
            return False
        con.execute("DELETE FROM commitments WHERE response_id IN "
                    "(SELECT response_id FROM responses WHERE user_id = ?)", (user_id,))
        con.execute("DELETE FROM responses WHERE user_id = ?", (user_id,))
        con.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    return True


def create_response(path, user_id: int) -> str:
    """New response row for a user who has just signed up (and given consent). Returns its id."""
    rid = uuid.uuid4().hex[:12]
    with connect(path) as con:
        con.execute("INSERT INTO responses (response_id, created_date, consent, user_id) "
                    "VALUES (?, ?, 1, ?)", (rid, date.today().isoformat(), user_id))
    return rid


def response_for_user(path, user_id: int) -> str | None:
    """The response_id that belongs to this user, or None if they have none yet."""
    with connect(path) as con:
        row = con.execute("SELECT response_id FROM responses WHERE user_id = ?",
                          (user_id,)).fetchone()
    return row["response_id"] if row else None


def count_summary(path) -> dict:
    """Numbers for the researcher's admin page (aggregate counts only)."""
    with connect(path) as con:
        one = lambda q: con.execute(q).fetchone()[0]
        return {"participants": one("SELECT COUNT(*) FROM users WHERE role = 'participant'"),
                "researchers": one("SELECT COUNT(*) FROM users WHERE role = 'researcher'"),
                "responses": one("SELECT COUNT(*) FROM responses"),
                "finished_quiz": one("SELECT COUNT(*) FROM responses WHERE scores_json IS NOT NULL"),
                "commitments": one("SELECT COUNT(*) FROM commitments"),
                "done": one("SELECT COUNT(*) FROM commitments WHERE done_date IS NOT NULL")}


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
    Accounts appear only as a number (user_id): usernames and password hashes
    are NOT exported.
    """
    with connect(path) as con:
        rows = con.execute("SELECT * FROM responses ORDER BY created_date, response_id").fetchall()
        acts = con.execute("SELECT * FROM commitments ORDER BY committed_date, action_id").fetchall()
    by_rid = {}
    for a in acts:
        by_rid.setdefault(a["response_id"], []).append(a)
    out = io.StringIO()
    header = (["response_id", "user_id", "created_date", "consent"] + EXPORT_PROFILE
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
        w.writerow([r["response_id"], r["user_id"], r["created_date"], r["consent"]]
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
