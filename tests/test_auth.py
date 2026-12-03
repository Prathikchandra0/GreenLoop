"""Tests for accounts: sign up, log in, roles, lock-out, CSRF and the researcher command."""

import re
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import joblib
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import __main__ as cli                            # noqa: E402
from app import auth, create_app, db                       # noqa: E402
from greenloop.adoption import train_full_model            # noqa: E402

PW = "secret123"


@pytest.fixture(scope="module")
def model_path(tmp_path_factory):
    p = tmp_path_factory.mktemp("model") / "adoption_model.joblib"
    joblib.dump(train_full_model(n=300), p)
    return p


@pytest.fixture
def app(tmp_path, model_path):
    return create_app(db_path=tmp_path / "test.db", model_path=model_path, testing=True)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def csrf_app(tmp_path, model_path):
    """The app as it really runs: no testing=True, so the CSRF check is on."""
    return create_app(db_path=tmp_path / "csrf.db", model_path=model_path)


def signup(c, username="asha_1", password=PW, **extra):
    data = {"username": username, "password": password, "confirm": password, "agree": "yes", **extra}
    return c.post("/signup", data=data)


def login(c, username="asha_1", password=PW, url="/login"):
    return c.post(url, data={"username": username, "password": password})


def make_researcher(app, username="boss"):
    db.create_user(app.config["DB_PATH"], username, auth.hash_password(PW), role="researcher")


# ---------------------------------------------------------------- sign up

def test_signup_stores_a_hash_and_logs_in(app, client):
    assert signup(client).headers["Location"].endswith("/profile")
    user = db.get_user(app.config["DB_PATH"], "asha_1")
    assert PW not in user["password_hash"] and user["password_hash"].startswith("scrypt:")
    assert user["role"] == "participant"
    assert client.get("/profile").status_code == 200            # logged in straight away
    assert "Log out (asha_1)" in client.get("/").data.decode()


def test_same_password_gives_a_different_hash_each_time():
    a, b = auth.hash_password(PW), auth.hash_password(PW)
    assert a != b and auth.check_password(a, PW) and auth.check_password(b, PW)


@pytest.mark.parametrize("change, field, message", [
    ({"username": "ab"}, "username", "Use 3 to 20 letters, digits or underscores"),
    ({"username": "bad name!"}, "username", "Use 3 to 20 letters, digits or underscores"),
    ({"password": "short", "confirm": "short"}, "password", "Use at least 8 characters."),
    ({"confirm": "different1"}, "confirm", "The two passwords do not match."),
    ({"agree": ""}, "agree", "Please tick the box to agree"),
])
def test_signup_errors_are_shown_next_to_their_field(app, client, change, field, message):
    r = signup(client, **change)
    html = r.data.decode()
    assert r.status_code == 400 and message in html
    assert f'id="err-{field}"' in html
    assert re.search(rf'aria-invalid="true" aria-describedby="[^"]*err-{field}"', html)
    assert PW not in html                                         # a password is never put back in the page
    assert db.count_summary(app.config["DB_PATH"])["participants"] == 0


def test_username_is_unique_ignoring_case(app, client):
    signup(client, username="Ravi")
    r = signup(app.test_client(), username="rAVI")
    assert r.status_code == 400 and "already taken" in r.data.decode()
    assert db.count_summary(app.config["DB_PATH"])["participants"] == 1


def test_signup_ignores_an_extra_role_field(app, client):
    signup(client, role="researcher")
    assert db.get_user(app.config["DB_PATH"], "asha_1")["role"] == "participant"
    assert client.get("/admin").status_code == 403


# ---------------------------------------------------------------- log in and out

def test_wrong_password_and_unknown_user_give_the_same_message(app, client):
    signup(client)
    c = app.test_client()
    a, b = login(c, password="wrong-pass"), login(c, username="nobody_here")
    message = "Username or password is incorrect."
    assert a.status_code == b.status_code == 400
    assert message in a.data.decode() and message in b.data.decode()


def test_account_locks_after_5_wrong_passwords(app, client):
    signup(client)
    path, c = app.config["DB_PATH"], app.test_client()
    for i in range(db.MAX_FAILED_LOGINS):
        assert not db.is_locked(db.get_user(path, "asha_1")), i   # not locked before the 5th mistake
        login(c, password="wrong-pass")
    r = login(c)                                                  # even the RIGHT password is refused now
    assert r.status_code == 400 and "locked for 15 minutes" in r.data.decode()
    user = db.get_user(path, "asha_1")
    assert not db.is_locked(user, now=datetime.now() + timedelta(minutes=16))   # and it ends by itself


def test_correct_password_resets_the_mistake_counter(app, client):
    signup(client)
    c = app.test_client()
    for _ in range(4):
        login(c, password="wrong-pass")
    assert login(c).status_code == 302
    assert db.get_user(app.config["DB_PATH"], "asha_1")["failed_logins"] == 0


def test_logout_ends_the_session(client):
    signup(client)
    assert client.get("/logout").status_code == 405               # a plain link cannot log you out
    client.post("/logout")
    assert "/login" in client.get("/profile").headers["Location"]
    with client.session_transaction() as s:
        assert "user_id" not in s and "rid" not in s


@pytest.mark.parametrize("bad", ["https://evil.example/", "//evil.example/", "/\\evil.example/",
                                 "/\t/evil.example/", "javascript:alert(1)"])
def test_login_ignores_a_next_address_on_another_site(app, client, bad):
    signup(client)
    r = app.test_client().post("/login", query_string={"next": bad},
                               data={"username": "asha_1", "password": PW})
    assert r.status_code == 302 and r.headers["Location"] == "/actions"


def test_login_returns_to_a_page_on_this_site(app, client):
    signup(client)
    assert login(app.test_client(), url="/login?next=/results").headers["Location"].endswith("/results")


def test_old_resume_link_goes_to_login(client):
    assert client.get("/resume").headers["Location"].endswith("/login")


# ---------------------------------------------------------------- roles

def test_anonymous_visitors_are_sent_to_login(client):
    for path in ["/profile", "/quiz", "/results", "/actions", "/export", "/admin", "/account"]:
        r = client.get(path)
        assert r.status_code == 302 and r.headers["Location"].startswith("/login"), path


def test_participant_gets_403_on_researcher_pages(client):
    signup(client)
    for path in ["/export", "/admin"]:
        r = client.get(path)
        assert r.status_code == 403
        assert "You don't have access to this page" in r.data.decode()


def test_researcher_can_open_admin_and_export(app, client):
    signup(client)
    make_researcher(app)
    c = app.test_client()
    assert login(c, username="boss").headers["Location"].endswith("/admin")
    page = c.get("/admin").data.decode()
    assert "Download responses (CSV)" in page and "asha_1" not in page      # totals only
    assert c.get("/export").status_code == 200


def test_menu_depends_on_the_role(app, client):
    def menu(c):
        nav = c.get("/about").data.decode().split("<nav", 1)[1].split("</nav>", 1)[0]
        return re.findall(r">([^<>]+)</a>", nav)
    assert menu(client) == ["Start", "Community", "How it works", "Log in", "Sign up"]
    signup(client)
    assert menu(client) == ["Profile", "Quiz", "Results", "My actions", "Community", "How it works", "Account"]
    make_researcher(app)
    c = app.test_client()
    login(c, username="boss")
    assert menu(c) == ["Admin", "Community", "How it works", "Account"]


def test_two_participants_only_reach_their_own_answers(app):
    a, b = app.test_client(), app.test_client()
    signup(a, username="first_one")
    signup(b, username="second_one")
    path = app.config["DB_PATH"]
    rids = []
    for c, name in [(a, "first_one"), (b, "second_one")]:
        with c.session_transaction() as s:
            assert s["rid"] == db.response_for_user(path, db.get_user(path, name)["user_id"])
            rids.append(s["rid"])
    assert rids[0] != rids[1]


# ---------------------------------------------------------------- CSRF (switched on)

def token_from(c, url):
    return re.search(r'name="csrf_token" value="([^"]+)"', c.get(url).data.decode()).group(1)


def test_post_without_or_with_a_wrong_token_is_refused(csrf_app):
    c = csrf_app.test_client()
    assert signup(c).status_code == 400                           # no page opened: no token at all
    assert signup(c, csrf_token="").status_code == 400            # empty must not match empty
    token_from(c, "/signup")
    assert signup(c).status_code == 400
    assert signup(c, csrf_token="wrong").status_code == 400
    assert signup(c, csrf_token="नमस्ते").status_code == 400      # odd characters: refused, not a crash
    assert db.count_summary(csrf_app.config["DB_PATH"])["participants"] == 0


def test_post_with_the_token_from_the_page_succeeds(csrf_app):
    c = csrf_app.test_client()
    assert signup(c, csrf_token=token_from(c, "/signup")).status_code == 302
    assert c.post("/logout").status_code == 400                   # the token is needed here too
    assert c.post("/logout", data={"csrf_token": token_from(c, "/profile")}).status_code == 302


def test_live_meter_needs_no_token(csrf_app):
    assert csrf_app.test_client().post("/api/footprint", json={}).status_code == 200


def test_every_post_form_carries_the_token():
    for f in (ROOT / "app" / "templates").glob("*.html"):
        for form in re.findall(r'<form method="post".*?</form>', f.read_text(encoding="utf-8"), re.S):
            assert 'name="csrf_token" value="{{ csrf_token() }}"' in form, f.name


def test_session_cookie_is_hidden_from_scripts(csrf_app):
    cookie = csrf_app.test_client().get("/signup").headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


# ---------------------------------------------------------------- researcher accounts (command line only)

def run_cli(monkeypatch, path, username, *typed, option="--create-researcher"):
    answers = iter(typed)
    monkeypatch.setattr(cli.getpass, "getpass", lambda prompt="": next(answers))
    monkeypatch.setattr(cli, "create_app", lambda **kw: pytest.fail("the server must not start"))
    return cli.main(["--db", str(path), option, username])


def test_cli_creates_a_researcher(tmp_path, monkeypatch, capsys):
    path = tmp_path / "new_folder" / "cli.db"
    assert run_cli(monkeypatch, path, "boss", PW, PW) == 0
    user = db.get_user(path, "boss")
    assert user["role"] == "researcher" and auth.check_password(user["password_hash"], PW)
    out = capsys.readouterr().out
    assert "created" in out and PW not in out
    assert run_cli(monkeypatch, path, "BOSS", PW, PW) == 1
    assert "username already taken" in capsys.readouterr().out


@pytest.mark.parametrize("username, typed", [
    ("a!", ()), ("boss\n", ()), ("boss", ("short",)), ("boss", (PW, "different1"))])
def test_cli_refuses_bad_input(tmp_path, monkeypatch, username, typed):
    path = tmp_path / "cli.db"
    assert run_cli(monkeypatch, path, username, *typed) == 1
    assert not path.exists()


def test_database_rejects_an_unknown_role(tmp_path):
    assert db.create_user(tmp_path / "x.db", "someone", "hash", role="owner") is None
    with pytest.raises(sqlite3.IntegrityError), db.connect(tmp_path / "x.db") as con:
        con.execute("INSERT INTO users (username, password_hash, role, created_date) VALUES ('x','h','owner','d')")


# ---------------------------------------------------------------- the look of the two pages

@pytest.mark.parametrize("path, heading, divider", [
    ("/login", "Log in to GreenLoop", "New to GreenLoop?"),
    ("/signup", "Create your account", "Already have an account?")])
def test_account_pages_have_the_sky_and_real_labels(client, path, heading, divider):
    html = client.get(path).data.decode()
    assert 'class="auth-page"' in html and heading in html and divider in html
    assert "img/photos/" not in html                              # sky instead of a photo
    assert '<div class="sky" aria-hidden="true">' in html         # decoration only
    assert html.count('class="bird"') == 4 + 3 + 2
    main = html.split("<main", 1)[1].split("</main>", 1)[0]
    for field in re.findall(r'<input type="(?:text|password)" id="(\w+)"', main):
        assert f'for="{field}"' in main, field                     # every field keeps a real label
    assert main.count('class="eye"') == main.count('type="password"')
    for absent in ["Forgot", "Google", "Facebook"]:
        assert absent not in main


def test_welcome_page_has_the_sky_and_no_long_list(client):
    html = client.get("/").data.decode()
    assert 'class="wide-page"' in html and '<div class="sky" aria-hidden="true">' in html
    assert html.count('class="bird"') == 9 and "img/photos/" not in html and "bg-overlay" not in html
    assert "Before you start" not in html and "consent-points" not in html
    assert "Sign up to start" in html and "I already have an account" in html
    assert "Your carbon bill" in html and "A plan that fits" in html
    signup(client)
    assert "Continue" in client.get("/").data.decode()


def test_signup_has_one_short_consent_line_linked_to_the_about_page(client):
    html = client.get("/signup").data.decode()
    assert "Before you agree" not in html and "consent-points" not in html
    assert '<label for="agree">I agree to take part in this student research project.</label>' in html
    assert 'id="agree" name="agree" value="yes"' in html
    assert 'href="/about#privacy"' in html and "What we store" in html


def test_about_page_keeps_every_privacy_point(client):
    html = client.get("/about").data.decode()
    section = html.split('id="privacy"', 1)[1].split("</section>", 1)[0]
    text = re.sub(r"<[^>]+>", "", section)
    for point in ["What we store and why", "answers are used only for research",
                  "not ask for your real name, phone number, email or address",
                  "stored only as a one-way hash", "stored only on this computer",
                  "recorded with their dates under your account number",
                  "Taking part is voluntary; you can stop at any time"]:
        assert point in text, point


# ---------------------------------------------------------------- security headers

@pytest.mark.parametrize("path, status", [("/", 200), ("/login", 200), ("/no-such-page", 404)])
def test_security_headers_on_every_answer(client, path, status):
    r = client.get(path)
    assert r.status_code == status
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Referrer-Policy"] == "no-referrer"
    assert r.headers["Content-Security-Policy"] == "frame-ancestors 'none'; form-action 'self'; base-uri 'self'"


# ---------------------------------------------------------------- idle timeout

def set_away(c, seconds):
    """Pretend this person's last request was `seconds` ago."""
    with c.session_transaction() as s:
        s["last_seen"] = auth.now() - seconds


LIMIT = auth.IDLE_MINUTES * 60


def test_away_too_long_logs_out_with_a_message_shown_once(client):
    signup(client)
    set_away(client, LIMIT + 5)
    r = client.get("/profile")
    assert r.status_code == 302 and r.headers["Location"] == "/login?next=/profile"
    with client.session_transaction() as s:
        assert "user_id" not in s and "rid" not in s and "role" not in s
    message = "You were logged out after 30 minutes without activity."
    assert message in client.get("/login").data.decode()
    assert message not in client.get("/login").data.decode()


def test_after_the_timeout_logging_in_returns_to_the_page(client):
    signup(client)
    set_away(client, LIMIT + 5)
    r = login(client, url=client.get("/profile").headers["Location"])
    assert r.headers["Location"] == "/profile" and client.get("/profile").status_code == 200


def test_active_people_stay_logged_in_and_the_clock_restarts(client):
    signup(client)
    with client.session_transaction() as s:
        assert abs(auth.now() - s["last_seen"]) < 10                # set at log-in already
    set_away(client, LIMIT - 60)
    assert client.get("/profile").status_code == 200
    with client.session_transaction() as s:
        assert abs(auth.now() - s["last_seen"]) < 10                # any request restarts the clock


def test_static_files_do_not_count_as_activity(client):
    signup(client)
    set_away(client, LIMIT - 60)
    assert client.get("/static/style.css").status_code == 200
    with client.session_transaction() as s:
        assert auth.now() - s["last_seen"] > LIMIT - 120


def test_a_form_sent_too_late_is_not_saved(app, client):
    signup(client)
    client.get("/profile")
    set_away(client, LIMIT + 5)
    r = client.post("/profile", data={"household_size": "4"})
    assert r.headers["Location"] == "/login"                        # a form is not repeated after log-in
    user = db.get_user(app.config["DB_PATH"], "asha_1")
    rid = db.response_for_user(app.config["DB_PATH"], user["user_id"])
    assert db.get(app.config["DB_PATH"], rid)["profile_json"] is None


def test_visitors_who_are_not_logged_in_have_no_timeout(client):
    client.get("/signup")
    with client.session_transaction() as s:
        assert "last_seen" not in s
    assert client.get("/community").status_code == 200


# ---------------------------------------------------------------- change password

NEW_PW = "new-secret-456"


def change_password(c, current=PW, password=NEW_PW, confirm=NEW_PW, **extra):
    return c.post("/account", data={"current": current, "password": password, "confirm": confirm, **extra})


def test_change_password_works(app, client):
    signup(client)
    r = change_password(client)
    assert r.status_code == 302 and r.headers["Location"] == "/account"
    page = client.get("/account").data.decode()
    assert "Your password has been changed." in page
    assert "Your password has been changed." not in client.get("/account").data.decode()   # shown once
    c = app.test_client()
    assert login(c).status_code == 400                                # the old password no longer works
    assert login(c, password=NEW_PW).status_code == 302
    stored = db.get_user(app.config["DB_PATH"], "asha_1")["password_hash"]
    assert NEW_PW not in stored and stored.startswith("scrypt:")


@pytest.mark.parametrize("change, field, message", [
    ({"current": "wrong-pass"}, "current", "Current password is incorrect."),
    ({"current": ""}, "current", "Current password is incorrect."),
    ({"confirm": "something-else"}, "confirm", "The two passwords do not match."),
    ({"password": "short", "confirm": "short"}, "password", "Use at least 8 characters."),
])
def test_change_password_errors_change_nothing(app, client, change, field, message):
    signup(client)
    before = db.get_user(app.config["DB_PATH"], "asha_1")["password_hash"]
    r = change_password(client, **change)
    html = r.data.decode()
    assert r.status_code == 400 and message in html and f'id="err-{field}"' in html
    assert PW not in html and NEW_PW not in html                      # never put back in the page
    assert db.get_user(app.config["DB_PATH"], "asha_1")["password_hash"] == before


def test_change_password_only_changes_your_own_account(app, client):
    other = app.test_client()
    signup(other, username="someone_else")
    signup(client)
    other_id = db.get_user(app.config["DB_PATH"], "someone_else")["user_id"]
    change_password(client, user_id=other_id, username="someone_else")     # extra fields are ignored
    assert login(app.test_client(), username="someone_else").status_code == 302


def test_researcher_can_change_their_password_too(app):
    make_researcher(app)
    c = app.test_client()
    login(c, username="boss")
    assert change_password(c).status_code == 302
    assert login(app.test_client(), username="boss", password=NEW_PW).status_code == 302


def test_change_password_needs_the_csrf_token(csrf_app):
    c = csrf_app.test_client()
    signup(c, csrf_token=token_from(c, "/signup"))
    assert change_password(c).status_code == 400
    assert change_password(c, csrf_token=token_from(c, "/account")).status_code == 302


# ---------------------------------------------------------------- password reset (command line only)

def run_reset(monkeypatch, path, username, *typed):
    return run_cli(monkeypatch, path, username, *typed, option="--reset-password")


def test_cli_reset_sets_the_password_and_unlocks(app, client, monkeypatch, capsys):
    signup(client)
    path = app.config["DB_PATH"]
    c = app.test_client()
    for _ in range(db.MAX_FAILED_LOGINS):
        login(c, password="wrong-pass")
    assert db.is_locked(db.get_user(path, "asha_1"))
    assert run_reset(monkeypatch, path, "ASHA_1", NEW_PW, NEW_PW) == 0     # names ignore case
    user = db.get_user(path, "asha_1")
    assert user["failed_logins"] == 0 and user["locked_until"] is None
    assert user["role"] == "participant"                                    # nothing else changes
    assert login(c).status_code == 400                                      # the old password is gone
    assert login(c, password=NEW_PW).status_code == 302
    out = capsys.readouterr().out
    assert "New password saved for 'asha_1'" in out and NEW_PW not in out


def test_cli_reset_clears_mistakes_before_a_lock(app, client, monkeypatch):
    signup(client)
    path = app.config["DB_PATH"]
    login(app.test_client(), password="wrong-pass")
    assert db.get_user(path, "asha_1")["failed_logins"] == 1
    assert run_reset(monkeypatch, path, "asha_1", NEW_PW, NEW_PW) == 0
    assert db.get_user(path, "asha_1")["failed_logins"] == 0


def test_cli_reset_unknown_username(app, monkeypatch, capsys):
    assert run_reset(monkeypatch, app.config["DB_PATH"], "nobody_here") == 1   # never asks for a password
    assert "There is no account called 'nobody_here'" in capsys.readouterr().out


def test_cli_reset_does_not_create_a_database(tmp_path, monkeypatch):
    path = tmp_path / "missing.db"
    assert run_reset(monkeypatch, path, "asha_1") == 1
    assert not path.exists()


@pytest.mark.parametrize("typed, message", [
    (("short",), "Use at least 8 characters"), ((NEW_PW, "different1"), "The two passwords do not match.")])
def test_cli_reset_bad_password_changes_nothing(app, client, monkeypatch, capsys, typed, message):
    signup(client)
    path = app.config["DB_PATH"]
    before = db.get_user(path, "asha_1")
    assert run_reset(monkeypatch, path, "asha_1", *typed) == 1
    assert message in capsys.readouterr().out
    assert db.get_user(path, "asha_1") == before


# ---------------------------------------------------------------- delete my data

def delete_me(c, delete_password=PW, understand="yes", **extra):
    return c.post("/account/delete", data={"delete_password": delete_password, "understand": understand, **extra})


def with_data(app, c, username):
    """Sign up and store a profile marker and two commitments, one of them done. Returns (user_id, response_id)."""
    signup(c, username=username)
    path = app.config["DB_PATH"]
    uid = db.get_user(path, username)["user_id"]
    rid = db.response_for_user(path, uid)
    db.update(path, rid, profile_json={"marker": "profile_of_" + username})
    db.commit(path, rid, "E1", "10000", 100, 0.4)
    db.commit(path, rid, "T5", "10000", 50, 0.4)
    db.set_done(path, rid, "E1", True)
    return uid, rid


def rows_about(path, uid, rid):
    con = db.connect(path)
    return [con.execute(q, (v,)).fetchone()[0] for q, v in [
        ("SELECT COUNT(*) FROM users WHERE user_id = ?", uid),
        ("SELECT COUNT(*) FROM responses WHERE user_id = ?", uid),
        ("SELECT COUNT(*) FROM responses WHERE response_id = ?", rid),
        ("SELECT COUNT(*) FROM commitments WHERE response_id = ?", rid)]]


def test_delete_leaves_nothing_about_the_user(app, client):
    path = app.config["DB_PATH"]
    uid, rid = with_data(app, client, "leaving_now")
    other = with_data(app, app.test_client(), "staying_here")
    stored_hash = db.get_user(path, "leaving_now")["password_hash"]
    assert rows_about(path, uid, rid) == [1, 1, 1, 2]
    r = delete_me(client)
    assert r.status_code == 302 and r.headers["Location"] == "/"
    assert rows_about(path, uid, rid) == [0, 0, 0, 0]
    assert rows_about(path, *other) == [1, 1, 1, 2]                   # other people keep everything
    raw = Path(path).read_bytes()                                     # not even hidden in the file itself
    for text in ["leaving_now", rid, stored_hash]:
        assert text.encode() not in raw, text
    assert b"staying_here" in raw


def test_after_deleting_the_session_is_gone_and_the_message_shows_once(app, client):
    with_data(app, client, "leaving_now")
    delete_me(client)
    with client.session_transaction() as s:
        assert "user_id" not in s and "rid" not in s and "role" not in s
    assert "Your data has been deleted." in client.get("/").data.decode()
    assert "Your data has been deleted." not in client.get("/").data.decode()
    assert login(client, username="leaving_now").status_code == 400   # the account is gone
    assert signup(client, username="leaving_now").status_code == 302  # and the name is free again


@pytest.mark.parametrize("change, field, message", [
    ({"delete_password": "wrong-pass"}, "delete_password", "Password is incorrect."),
    ({"delete_password": ""}, "delete_password", "Password is incorrect."),
    ({"understand": ""}, "understand", "Please tick the box to confirm."),
])
def test_delete_needs_the_password_and_the_box(app, client, change, field, message):
    uid, rid = with_data(app, client, "asha_1")
    r = delete_me(client, **change)
    html = r.data.decode()
    assert r.status_code == 400 and message in html and f'id="err-{field}"' in html
    assert "Nothing was deleted." in html and "Your password was not changed." not in html
    assert rows_about(app.config["DB_PATH"], uid, rid) == [1, 1, 1, 2]
    assert client.get("/account").status_code == 200                  # still logged in


def test_delete_only_ever_deletes_yourself(app, client):
    other = with_data(app, app.test_client(), "someone_else")
    with_data(app, client, "asha_1")
    delete_me(client, user_id=other[0], rid=other[1])                 # extra fields are ignored
    assert rows_about(app.config["DB_PATH"], *other) == [1, 1, 1, 2]


def test_researcher_cannot_delete_themselves(app):
    make_researcher(app)
    path, c = app.config["DB_PATH"], app.test_client()
    login(c, username="boss")
    assert "Delete my data" not in c.get("/account").data.decode()
    assert delete_me(c).status_code == 403
    uid = db.get_user(path, "boss")["user_id"]
    assert db.delete_participant(path, uid) is False and db.get_user(path, "boss")


def test_if_deleting_fails_half_way_nothing_is_deleted(app, client):
    path = app.config["DB_PATH"]
    uid, rid = with_data(app, client, "asha_1")
    with db.connect(path) as con:                                     # make the last step fail
        con.execute("CREATE TRIGGER stop BEFORE DELETE ON users BEGIN SELECT RAISE(ABORT, 'no'); END")
    with pytest.raises(sqlite3.IntegrityError):
        db.delete_participant(path, uid)
    assert rows_about(path, uid, rid) == [1, 1, 1, 2]


def test_another_browser_is_logged_out_after_the_data_is_deleted(app, client):
    with_data(app, client, "asha_1")
    second = app.test_client()
    login(second)
    delete_me(client)
    assert second.get("/profile").headers["Location"].endswith("/login")
    with second.session_transaction() as s:
        assert "user_id" not in s


def test_delete_needs_login_post_and_the_csrf_token(client, csrf_app):
    assert client.post("/account/delete").headers["Location"].startswith("/login")
    signup(client)
    assert client.get("/account/delete").status_code == 405
    c = csrf_app.test_client()
    signup(c, csrf_token=token_from(c, "/signup"))
    assert delete_me(c).status_code == 400
    assert db.get_user(csrf_app.config["DB_PATH"], "asha_1")
    assert delete_me(c, csrf_token=token_from(c, "/account")).status_code == 302


def test_about_page_says_data_can_be_deleted(client):
    section = client.get("/about").data.decode().split('id="privacy"', 1)[1].split("</section>", 1)[0]
    assert "delete your account and all your answers" in section
