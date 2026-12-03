"""
GreenLoop app — authentication and authorization
===============================================

Authentication  = WHO are you?            -> sign up, log in, log out
Authorization   = WHAT may you do?        -> login_required, role_required

Two roles:
  participant  fills in their own profile and quiz, sees only their own plan
  researcher   can also open /admin and download the CSV export

Passwords are never stored. werkzeug turns each one into a salted, slow hash
(scrypt), and at login it hashes the typed password the same way and compares.

CSRF protection: every POST form carries a secret token that only our own
pages know, so another website cannot submit forms in a logged-in user's name.
"""

from __future__ import annotations

import re
import secrets
import time
from functools import wraps

from flask import abort, current_app, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app import db

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")   # letters, digits, underscore; 3-20 long
MIN_PASSWORD = 8
IDLE_MINUTES = 30          # logged out after this long without any request
IDLE_MESSAGE = f"You were logged out after {IDLE_MINUTES} minutes without activity."


# ---------------------------------------------------------------- passwords
def hash_password(password: str) -> str:
    """One-way, salted hash (werkzeug's default is scrypt). Same password -> different hash each time."""
    return generate_password_hash(password)


def check_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def validate_new_password(password: str, confirm: str) -> dict:
    """The rules for any new password: long enough, and typed the same twice."""
    if len(password or "") < MIN_PASSWORD:
        return {"password": f"Use at least {MIN_PASSWORD} characters."}
    if password != confirm:
        return {"confirm": "The two passwords do not match."}
    return {}


def validate_signup(username: str, password: str, confirm: str, agreed: bool) -> dict:
    """Field -> message for every problem; an empty dict means the form is fine."""
    errors = {}
    if not USERNAME_RE.fullmatch(username or ""):
        errors["username"] = "Use 3 to 20 letters, digits or underscores (a nickname, not your real name)."
    errors.update(validate_new_password(password, confirm))
    if not agreed:
        errors["agree"] = "Please tick the box to agree before continuing."
    return errors


def validate_password_change(password_hash: str, current: str, password: str, confirm: str) -> dict:
    """Field -> message. The current password must be right before anything changes."""
    errors = validate_new_password(password, confirm)
    if not check_password(password_hash, current):
        errors["current"] = "Current password is incorrect."
    return errors


def validate_delete(password_hash: str, password: str, understood: bool) -> dict:
    """Field -> message. Deleting needs the password and the ticked box."""
    errors = {}
    if not check_password(password_hash, password):
        errors["delete_password"] = "Password is incorrect."
    if not understood:
        errors["understand"] = "Please tick the box to confirm."
    return errors


# ---------------------------------------------------------------- log in / out
def log_in(user: dict) -> None:
    """Start a fresh session for this user (clearing first stops 'session fixation')."""
    session.clear()
    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["last_seen"] = now()
    rid = db.response_for_user(current_app.config["DB_PATH"], user["user_id"])
    if rid:
        session["rid"] = rid            # the rest of the app finds this user's answers through "rid"


def log_out() -> None:
    session.clear()


# ---------------------------------------------------------------- idle timeout
def now() -> float:
    """The current UTC time as a number of seconds (the same in every time zone)."""
    return time.time()


def check_idle():
    """
    Run before every request: log out someone who has been away too long,
    otherwise note that they are active now. Pictures and styles (static files)
    do not count as activity.
    """
    if not session.get("user_id") or request.endpoint == "static":
        return None
    if now() - session.get("last_seen", 0) > IDLE_MINUTES * 60:
        session.clear()
        session["notice"] = IDLE_MESSAGE            # the login page shows this once
        # After logging in again, go back to the page they were opening (not to a half-sent form).
        back = request.path if request.method == "GET" and safe_next(request.path) else None
        return redirect(url_for("login", next=back))
    session["last_seen"] = now()
    return None


def authenticate(username: str, password: str) -> tuple[dict | None, str | None]:
    """
    (user, None) if the username and password are right, else (None, message).
    The message never says WHICH part was wrong, so it does not reveal who has an account.
    """
    path = current_app.config["DB_PATH"]
    wrong = "Username or password is incorrect."
    user = db.get_user(path, (username or "").strip())
    if user is None:
        check_password_hash(DUMMY_HASH, password or "")    # same time taken as for a real user
        return None, wrong
    if db.is_locked(user):
        return None, f"Too many wrong passwords. This account is locked for {db.LOCK_MINUTES} minutes."
    if not check_password(user["password_hash"], password or ""):
        db.record_failed_login(path, user["user_id"])
        return None, wrong
    db.reset_failed_logins(path, user["user_id"])
    return user, None


DUMMY_HASH = generate_password_hash("not-a-real-password")


def safe_next(target: str) -> bool:
    """
    True if `target` is a page on THIS site, so it is safe to go there after login.
    Refused: full addresses, '//other.site', and backslashes, tabs or other odd
    characters, because browsers drop or change those ('/<tab>/x' becomes '//x').
    """
    return bool(re.fullmatch(r"/(?!/)[A-Za-z0-9_/-]*", target or ""))


# ---------------------------------------------------------------- authorization
def login_required(view):
    """Only for logged-in users; anyone else is sent to the login page."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def role_required(role: str):
    """Only for logged-in users with this role; other logged-in users get 403 Forbidden."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login", next=request.path))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


# ---------------------------------------------------------------- CSRF
def csrf_token() -> str:
    """The secret token for this session (made on first use). Templates put it in every form."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf() -> None:
    """Run before every request: a POST without the right token is refused (400)."""
    if request.method != "POST" or not current_app.config.get("CSRF_ENABLED", True):
        return
    if request.endpoint in CSRF_EXEMPT:
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
    expected = session.get("csrf")
    # No token in the session yet means no page of ours was opened: refuse (an empty
    # token must never "match" an empty session).
    # (Compared as bytes: compare_digest crashes on text with non-English letters.)
    if not expected or not secrets.compare_digest(sent.encode(), expected.encode()):
        abort(400)


# The live meter's /api/footprint only calculates and stores nothing, so it needs no token.
CSRF_EXEMPT = {"api_footprint"}