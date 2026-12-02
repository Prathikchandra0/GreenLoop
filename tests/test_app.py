"""Tests for the Flask app (SPEC §10): routes, walk-through, validation, export, offline."""

import csv
import io
import itertools
import re
import sys
from pathlib import Path

import joblib
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import auth, create_app, db, logic                     # noqa: E402
from greenloop.adoption import train_full_model            # noqa: E402
from greenloop.quiz import score_quiz                      # noqa: E402

GOOD_PROFILE = {
    "household_size": "4", "income_band": "25-50k", "dwelling_type": "apartment", "ward_id": "1",
    "electricity_kwh_month": "250", "has_ac": "yes", "ac_hours_day": "4", "lighting_type": "mixed",
    "primary_mode": "two_wheeler_petrol", "km_month": "400", "secondary_mode": "none",
    "secondary_km_month": "0", "diet_type": "mixed", "segregates_waste": "no", "composts": "no",
    "waste_kg_person_day": "0.5", "water_lpcd": "135",
}
EXTERNAL = re.compile(r"(https?:)?//(?!www\.w3\.org/2000/svg)[a-z0-9.-]+\.[a-z]{2,}", re.I)


@pytest.fixture(scope="module")
def model_path(tmp_path_factory):
    # A small model keeps the tests fast; the real app trains on the full 2,000 households.
    p = tmp_path_factory.mktemp("model") / "adoption_model.joblib"
    joblib.dump(train_full_model(n=300), p)
    return p


@pytest.fixture
def client(tmp_path, model_path):
    app = create_app(db_path=tmp_path / "test.db", model_path=model_path, testing=True)
    return app.test_client()


_numbers = itertools.count(1)                               # gives every test account its own username


def signup(c, username=None):
    """Create a participant account (which includes giving consent) and stay logged in."""
    return c.post("/signup", data={"username": username or f"tester_{next(_numbers)}",
                                   "password": "secret123", "confirm": "secret123", "agree": "yes"})


def as_researcher(c):
    """A second browser on the same app, logged in as a researcher."""
    name = f"researcher_{next(_numbers)}"
    db.create_user(c.application.config["DB_PATH"], name, auth.hash_password("secret123"), role="researcher")
    other = c.application.test_client()
    assert other.post("/login", data={"username": name, "password": "secret123"}).status_code == 302
    return other


def finish_quiz(c, choice="0"):
    n = c.application.config["QUIZ_PER_TOPIC"] * 5          # 5 questions by default, 15 with setting 3
    for _ in range(n):
        r = c.post("/quiz", data={"choice": choice})
        assert r.status_code == 200 and b"class=\"explanation\"" in r.data   # explanation shown after each answer


# ---------------------------------------------------------------- routes

def test_every_route_responds(client):
    assert client.get("/").status_code == 200
    for path in ["/profile", "/quiz", "/results", "/actions", "/export", "/admin"]:   # need an account
        r = client.get(path)
        assert r.status_code == 302 and r.headers["Location"].startswith("/login"), path
    for path in ["/community", "/about", "/login", "/signup"]:
        assert client.get(path).status_code == 200, path
    researcher = as_researcher(client)
    assert researcher.get("/export").status_code == 200 and researcher.get("/admin").status_code == 200


def test_consent_is_required(client):
    r = client.post("/signup", data={"username": "no_tick", "password": "secret123", "confirm": "secret123"})
    assert r.status_code == 400 and b"Please tick the box" in r.data
    assert signup(client).headers["Location"].endswith("/profile")
    assert client.get("/profile").status_code == 200
    assert client.get("/results").headers["Location"].endswith("/profile")   # profile before results


# ---------------------------------------------------------------- validation

@pytest.mark.parametrize("change, message", [
    ({"household_size": "0"}, b"must be between 1 and 20"),
    ({"household_size": "four"}, b"please enter a whole number"),
    ({"electricity_kwh_month": ""}, b"Electricity units per month: please enter a number"),
    ({"income_band": ""}, b"Monthly household income: please choose one option"),
    ({"has_ac": "yes", "ac_hours_day": "0"}, b"you said you have AC"),
    ({"has_ac": "no", "ac_hours_day": "5"}, b"you said you have no AC"),
    ({"secondary_mode": "two_wheeler_petrol"}, b"choose a different mode"),
    ({"secondary_mode": "none", "secondary_km_month": "50"}, b"you chose no second mode"),
    ({"ward_id": "12"}, b"Ward: must be between 0 and 11"),
    ({"water_lpcd": "5"}, b"must be between 20 and 1000"),
])
def test_profile_validation_messages(client, change, message):
    signup(client)
    r = client.post("/profile", data={**GOOD_PROFILE, **change})
    assert r.status_code == 400 and message in r.data


def test_profile_defaults_for_water_and_waste():
    form = {**GOOD_PROFILE, "water_lpcd": "", "waste_kg_person_day": ""}
    hh, errors = logic.validate_profile(form)
    assert not errors
    assert hh["water_kl_month"] == pytest.approx(150 * 4 * 30 / 1000)
    assert hh["waste_kg_day"] == pytest.approx(0.45 * 4)


# ---------------------------------------------------------------- full walk-through

def test_full_walkthrough_consent_to_results(client):
    signup(client)
    assert client.post("/profile", data=GOOD_PROFILE).headers["Location"].endswith("/quiz/start")
    assert client.post("/quiz", data={}).status_code == 400        # must pick an answer
    finish_quiz(client)
    r = client.get("/results")
    assert r.status_code == 200
    html = r.data.decode()
    assert "Your five steps" in html and "simulated data" in html
    assert html.count('class="card plan-card"') >= 1                # at least one planned action
    assert "no reliable CO₂ figure" in html                         # awareness-only listed separately
    assert client.get("/results?budget=none").status_code == 200
    assert client.get("/results?budget=bogus").status_code == 400
    assert client.get("/community").status_code == 200


def test_quiz_has_5_questions_1_per_topic_and_scores_like_quiz_py(client, tmp_path):
    signup(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client, choice="1")
    client.get("/results")
    # The session cookie is signed, so read the participant id from the test database.
    with db.connect(tmp_path / "test.db") as con:
        rid = con.execute("SELECT response_id FROM responses").fetchone()[0]
    rec = db.get(tmp_path / "test.db", rid)
    quiz = [logic.shown_question(q) for q in rec["quiz_json"]]
    assert len(quiz) == 5
    assert sorted(q["topic"] for q in quiz) == sorted(logic.TOPICS)          # exactly one per topic
    expected = score_quiz(quiz, [a["choice"] for a in rec["answers_json"]])
    assert rec["scores_json"] == pytest.approx(expected)
    assert set(round(v, 4) for v in expected.values()) <= {0.3333, 0.6667}   # 1 question: 33% or 67%


def test_plan_uses_the_greenloop_pipeline(model_path):
    hh, _ = logic.validate_profile(GOOD_PROFILE)
    scores = {t: 0.6 for t in ["energy", "transport", "waste", "water", "consumption"]}
    out = logic.build_plan(hh, scores, joblib.load(model_path), budget=10_000)
    assert 1 <= len(out["plan"]) <= 5
    assert sum(a["cost_inr"] for a in out["plan"]) <= 10_000
    assert sum(a["effort"] for a in out["plan"]) <= 12
    scores_in_order = [a["score"] for a in out["plan"]]
    assert scores_in_order == sorted(scores_in_order, reverse=True)
    # Footprint is the stage-2 hand-checked household except water (135 lpcd -> 16.2 kL).
    assert out["footprint"]["total"] == pytest.approx(6385.24, abs=1.0)


# ---------------------------------------------------------------- export

def test_export_csv_has_responses_and_no_identifiers(client):
    signup(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client)
    client.get("/results")
    client.get("/results?budget=none")
    r = as_researcher(client).get("/export")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    for secret in ["username", "password", "secret123", "scrypt", "tester_"]:   # nothing from the accounts
        assert secret not in r.data.decode(), secret
    rows = list(csv.DictReader(io.StringIO(r.data.decode())))
    assert len(rows) == 1
    row = rows[0]
    assert row["consent"] == "1" and row["household_size"] == "4" and row["ward_id"] == "1"
    assert len(row["quiz_answers"].split(";")) == 5
    assert row["plan_budget_10000"] and row["plan_no_limit"]
    for banned in ["name", "email", "phone", "address", "mobile"]:
        assert not any(banned in col.lower() for col in row), banned


# ---------------------------------------------------------------- offline

def test_no_template_or_stylesheet_contains_an_external_url():
    # Every text asset the browser loads: templates, CSS and JS (fonts are binary;
    # the OFL licence .txt files are legal text, never loaded by the browser).
    files = (list((ROOT / "app" / "templates").glob("*.html"))
             + [p for p in (ROOT / "app" / "static").rglob("*") if p.suffix in {".css", ".js", ".html"}])
    assert len(files) >= 8
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert not EXTERNAL.search(text), f"external URL in {f.name}: {EXTERNAL.search(text).group(0)}"
        assert "@import" not in text
        # Scripts may only come from this app's own /static folder.
        for src in re.findall(r"<script[^>]*\bsrc=\"([^\"]+)\"", text):
            assert src.startswith("{{ url_for('static'"), (f.name, src)


def test_rendered_pages_have_no_external_urls(client):
    signup(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client)
    for path in ["/results", "/community", "/quiz"]:
        page = client.get(path, follow_redirects=True).data.decode()
        assert not EXTERNAL.search(page), (path, EXTERNAL.search(page).group(0))


def test_runs_on_localhost_with_debug_off():
    from app.__main__ import DEBUG, HOST
    assert HOST == "127.0.0.1" and DEBUG is False


# ---------------------------------------------------------------- stage 10 review fixes

@pytest.mark.parametrize("amount, text", [
    (0, "Rs 0"), (150, "Rs 150"), (1500, "Rs 1,500"), (25000, "Rs 25,000"),
    (102000, "Rs 1,02,000"), (1800000, "Rs 18,00,000"), (123456789, "Rs 12,34,56,789"),
])
def test_indian_rupee_format(amount, text):
    assert logic.format_inr(amount) == text


def test_largest_bar_leaves_room_for_its_label():
    from app.charts import bar_chart
    svg = bar_chart([("Diet", 3533.2), ("Water", 68.0)], "kg CO2e/yr")
    m = re.search(r'<text x="([\d.]+)" y="\d+">3533 kg CO2e/yr</text>', svg)
    width = float(re.search(r'viewBox="0 0 (\d+)', svg).group(1))
    label_px = len("3533 kg CO2e/yr") * 13 * 0.62       # generous width estimate for 13px sans-serif
    assert float(m.group(1)) + label_px <= width


def test_results_page_shows_max_saving_comparison(client, model_path):
    signup(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client)
    html = client.get("/results").data.decode()
    assert "biggest saving on paper" in html and "Likely" in html   # paper-vs-likely bars
    assert "estimates based on simulated data" in html
    # Totals on the page equal the definitions: expected = sum(saving x P_adopt).
    hh, _ = logic.validate_profile(GOOD_PROFILE)
    out = logic.build_plan(hh, {t: 0.6 for t in ["energy", "transport", "waste", "water", "consumption"]},
                           joblib.load(model_path), budget=10_000)
    g = out["compare"]["greenloop"]
    assert g["ids"] == [a["id"] for a in out["plan"]]
    assert g["expected_kg"] == pytest.approx(sum(a["saving_kg"] * a["p_adopt"] for a in out["plan"]))
    assert "Rs 1,500" in html or "Free" in html                     # costs in Indian format; 0 shows "Free"


# ---------------------------------------------------------------- redesign, phase 1 (SPEC §14)

FULL_PROFILE = dict(GOOD_PROFILE)


def test_api_footprint_matches_footprint_py(client):
    from greenloop.footprint import compute_footprint, load_factors
    r = client.post("/api/footprint", data=FULL_PROFILE)
    assert r.status_code == 200
    got = r.get_json()
    hh, errors = logic.validate_profile(FULL_PROFILE)
    assert not errors
    fp = compute_footprint(hh, load_factors())
    assert got["total_kg"] == pytest.approx(round(fp["total"], 1))
    assert got["per_person_kg"] == pytest.approx(round(fp["total"] / 4, 1))
    for d, v in got["domains"].items():
        assert v == pytest.approx(round(fp[d], 1))
    assert got["total_kg"] == pytest.approx(6385.2, abs=0.1)        # the stage-2 hand-checked household
    assert got["answered"] == got["questions"]


def test_api_footprint_works_for_a_half_finished_profile(client):
    r = client.post("/api/footprint", data={"household_size": "2", "electricity_kwh_month": "300"})
    assert r.status_code == 200 and r.get_json()["answered"] == 2
    more = client.post("/api/footprint", data={"household_size": "2", "electricity_kwh_month": "600"}).get_json()
    assert more["domains"]["electricity"] > r.get_json()["domains"]["electricity"]   # meter moves the right way
    bad = client.post("/api/footprint", data={"household_size": "0"})
    assert bad.status_code == 422 and "household_size" in bad.get_json()["errors"]


def test_fonts_are_vendored_and_loaded_locally():
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    srcs = re.findall(r'url\("(fonts/[^"]+\.woff2)"\)', css)
    assert len(srcs) == 4
    for s in srcs:
        data = (ROOT / "app" / "static" / s).read_bytes()
        assert data[:4] == b"wOF2" and len(data) > 10_000             # a real WOFF2 font file
    for lic in ["OFL-Baloo2.txt", "OFL-Mukta.txt"]:
        assert "SIL OPEN FONT LICENSE" in (ROOT / "app" / "static" / "fonts" / lic).read_text(encoding="utf-8")


def test_wizard_keeps_field_names_and_renders_house_and_meter(client):
    signup(client)
    html = client.get("/profile").data.decode()
    for name in ["household_size", "income_band", "dwelling_type", "ward_id", "electricity_kwh_month",
                 "has_ac", "ac_hours_day", "lighting_type", "primary_mode", "km_month", "secondary_mode",
                 "secondary_km_month", "diet_type", "segregates_waste", "composts", "waste_kg_person_day",
                 "water_lpcd"]:
        assert f'name="{name}"' in html, name
    assert 'class="house"' in html and 'id="meter"' in html and html.count('<fieldset class="step') == 5


def test_meter_does_not_freeze_when_ac_is_yes_and_hours_untouched(client):
    # User reported (phase-1 review): AC "yes" with the hours still at 0 froze the meter (422).
    half = {"household_size": "4", "electricity_kwh_month": "250", "has_ac": "yes", "ac_hours_day": "0"}
    r = client.post("/api/footprint", data=half)
    assert r.status_code == 200
    body = r.get_json()
    assert body["per_person_kg"] > 0
    assert "ac_hours_day" in body["hints"] and "typical 4 hours" in body["hints"]["ac_hours_day"]
    # The strict rule still applies on the real submit.
    hh, errors = logic.validate_profile({**GOOD_PROFILE, "has_ac": "yes", "ac_hours_day": "0"})
    assert hh is None and "ac_hours_day" in errors


def test_wizard_loads_meter_logic_and_has_note_slot(client):
    signup(client)
    html = client.get("/profile").data.decode()
    assert "js/meterlogic.js" in html and html.index("js/meterlogic.js") < html.index("js/wizard.js")
    assert 'id="meter-note"' in html and 'data-typical="4"' in html
    assert "Lights and AC are already counted in your electricity units" in html


def test_welcome_house_is_served_in_its_final_state_and_plays_once(client):
    # Without JS (or with reduced motion) people see the finished picture; welcome.js
    # sets the grey "before" state itself and plays once per session.
    app_html = client.get("/").data.decode()
    assert "js/welcome.js" in app_html
    assert 'data-actions="E3 plants"' in app_html and 'data-clouds=""' in app_html
    js = (ROOT / "app" / "static" / "js" / "welcome.js").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in js and "sessionStorage" in js


def test_wizard_house_never_shows_solar_panels_by_default(client):
    # Panels belong to the user's plan, not to the questionnaire picture.
    signup(client)
    html = client.get("/profile").data.decode()
    assert 'data-actions=""' in html


# ---------------------------------------------------------------- redesign, phase 2 (SPEC §14)

from datetime import date, timedelta                       # noqa: E402

import numpy as np                                          # noqa: E402

from app import engage, wards                               # noqa: E402
from greenloop.quiz import load_bank                        # noqa: E402


def to_results(c):
    """Consent, profile and quiz: the participant can now see their plan."""
    signup(c)
    c.post("/profile", data=GOOD_PROFILE)
    finish_quiz(c)
    assert c.get("/results").status_code == 200


def first_plan_action(c):
    return re.search(r'name="action_id" value="([A-Z]\d)"', c.get("/results").data.decode()).group(1)


def test_quiz_prefers_questions_linked_to_eligible_actions():
    bank = load_bank()
    for seed in range(20):
        rng = np.random.default_rng(seed)
        chosen = logic.personal_questions(bank, {"E1"}, rng, per_topic=3)
        assert len(chosen) == 15                                              # setting 3: 3 per topic
        assert sorted((q["topic"], q["difficulty"]) for q in chosen) == sorted(
            (t, d) for t in logic.TOPICS for d in ["easy", "medium", "hard"])  # 1 easy/medium/hard each
        for q in chosen:
            pair = [x for x in bank if x["topic"] == q["topic"] and x["difficulty"] == q["difficulty"]]
            linked = [x for x in pair if "E1" in (x.get("linked_actions") or [])]
            if linked:                                     # a linked question exists: it is always used
                assert "E1" in (q.get("linked_actions") or [])


def test_quiz_falls_back_to_random_when_nothing_is_linked():
    bank = load_bank()
    def energy_easy(s):
        qs = logic.personal_questions(bank, set(), np.random.default_rng(s), per_topic=3)
        return next(q["id"] for q in qs if q["topic"] == "energy" and q["difficulty"] == "easy")
    assert len({energy_easy(s) for s in range(30)}) == 2   # both energy-easy questions occur
    # 1 per topic: with nothing linked, any of the topic's 6 questions can come up.
    def energy_one(s):
        return next(q["id"] for q in logic.personal_questions(bank, set(), np.random.default_rng(s)) if q["topic"] == "energy")
    assert len({energy_one(s) for s in range(60)}) == 6


def test_carbon_bill_adds_up_to_footprint_py():
    from greenloop.footprint import compute_footprint, load_factors
    hh, _ = logic.validate_profile(dict(GOOD_PROFILE, secondary_mode="bus", secondary_km_month="100"))
    fp = compute_footprint(hh, load_factors())
    lines = logic.carbon_bill(hh, fp)
    assert sum(line["kg"] for line in lines) == pytest.approx(fp["total"], abs=1e-6)
    for line in lines:
        assert line["quantity"] * line["rate"] == pytest.approx(line["kg"], rel=1e-9)   # quantity x rate = kg


def test_log_out_and_log_in_again_continues(client):
    signup(client, username="comes_back")
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client)
    aid = first_plan_action(client)
    client.post("/commit", data={"action_id": aid, "budget": "10000"})
    client.post("/logout")
    assert client.get("/actions").headers["Location"].startswith("/login")
    other = client.application.test_client()                       # e.g. another browser on another day
    r = other.post("/login", data={"username": "comes_back", "password": "secret123"})
    assert r.headers["Location"].endswith("/actions")
    html = other.get("/actions").data.decode()
    assert f'id="act-{aid}"' in html                               # the commitment is still there
    for page in [html, other.get("/").data.decode()]:
        assert "return code" not in page.lower()


def test_commit_done_and_export_with_dates(client):
    to_results(client)
    aid = first_plan_action(client)
    r = client.post("/commit", data={"action_id": aid, "budget": "10000"})
    assert r.headers["Location"].endswith(f"/actions#act-{aid}")
    assert client.post("/commit", data={"action_id": "ZZ", "budget": "10000"}).status_code == 400  # not on the plan
    client.post(f"/actions/{aid}/done")
    today = date.today().isoformat()
    researcher = as_researcher(client)
    csv_text = researcher.get("/export").data.decode()
    row = next(csv.DictReader(io.StringIO(csv_text)))
    assert row["committed_actions"] == f"{aid}@{today}"
    assert row["done_actions"] == f"{aid}@{today}"
    assert int(row["user_id"]) >= 1                                     # only the account NUMBER is exported
    client.post(f"/actions/{aid}/undo")
    assert next(csv.DictReader(io.StringIO(researcher.get("/export").data.decode())))["done_actions"] == ""


def test_first_done_mark_celebrates_once(client):
    to_results(client)
    aid = first_plan_action(client)
    client.post("/commit", data={"action_id": aid, "budget": "10000"})
    client.post(f"/actions/{aid}/done")
    assert 'class="celebrate"' in client.get("/actions").data.decode()
    assert 'class="celebrate"' not in client.get("/actions").data.decode()   # one moment, not on every visit


def test_levels_compute_correctly():
    assert engage.level(0)["name"] == "Seedling"
    assert engage.level(99.9)["name"] == "Seedling"
    assert engage.level(100)["name"] == "Sapling"
    lv = engage.level(150)
    assert lv["next"] == "Tree" and lv["to_next"] == 150 and lv["progress"] == pytest.approx(0.25)
    assert engage.level(300)["name"] == "Tree"
    assert engage.level(700)["name"] == "Grove" and engage.level(5000)["next"] is None
    items = [{"action_id": "E1", "saving_kg": 120, "done_date": "2026-01-01"},
             {"action_id": "T5", "saving_kg": 80, "done_date": None}]          # committed, not done
    assert engage.yearly_saving(items) == 120                                 # only done actions count
    assert engage.saved_so_far(items, today=date(2026, 1, 1)) == 0
    assert engage.saved_so_far(items, today=date(2027, 1, 1)) == pytest.approx(120)


def test_streak_forgives_one_missed_day():
    d = date(2026, 12, 1)

    def mk(*offsets):
        return [{"action_id": f"X{i}", "saving_kg": 1, "done_date": (d + timedelta(o)).isoformat()}
                for i, o in enumerate(offsets)]
    assert engage.streak(mk(0, 2, 3), today=d + timedelta(3)) == {"current": 3, "best": 3}  # Mon, Wed, Thu
    assert engage.streak(mk(0, 3), today=d + timedelta(3))["best"] == 1                     # two days off: new run
    assert engage.streak(mk(0, 1, 2), today=d + timedelta(5))["current"] == 0               # ended, no penalty
    topics = {"X0": "energy", "X1": "energy", "X2": "water"}
    earned = {b["id"] for b in engage.badges(mk(0, 1, 2), topics, today=d + timedelta(9)) if b["earned"]}
    assert earned == {"first", "topic-energy", "topic-water", "streak"}       # badges stay earned


def test_leaderboard_is_aggregate_and_hides_small_wards():
    progress = {1: {"people": 3, "committed": 6, "done": 3}, 2: {"people": 2, "committed": 4, "done": 4},
                3: {"people": 5, "committed": 5, "done": 4}}
    ranked, too_few = wards.leaderboard(progress)
    assert [r["ward"] for r in ranked] == [3, 1]              # share 0.8, then 0.5
    assert too_few == [2]                                     # fewer than 3 people: not shown
    assert set(ranked[0]) == {"ward", "share", "done", "committed", "people"}   # no per-person fields


def test_community_map_and_about_pages(client):
    html = client.get("/community?ward=4").data.decode()
    assert len(re.findall(r'class="hex[ "]', html)) == 12 and "Ward 4" in html   # 12 ward links
    assert "No ward has enough participants yet" in html
    about = client.get("/about")
    assert about.status_code == 200 and "Tested on 2,000 simulated households" in about.data.decode()
    assert client.get("/figure/fig_strategy_comparison.png").status_code == 200
    assert client.get("/figure/fig_ablation.png").status_code == 404           # only the two whitelisted
    assert client.get("/figure/..%2F..%2Fresults%2Fexp2_summary.json").status_code == 404


def test_results_page_has_whatif_and_budget_switch(client):
    to_results(client)
    html = client.get("/results").data.decode()
    assert "Your carbon bill" in html and 'class="whatif"' in html and 'class="segmented"' in html
    assert "js/results.js" in html
    assert 'aria-current="true">Rs 10,000' in html
    assert 'aria-current="true">No limit' in client.get("/results?budget=none").data.decode()


def test_wizard_never_gets_solar_and_my_actions_house_follows_done_marks(client):
    to_results(client)
    aid = first_plan_action(client)
    client.post("/commit", data={"action_id": aid, "budget": "10000"})
    assert 'data-actions=""' in client.get("/actions").data.decode()          # committed is not done
    client.post(f"/actions/{aid}/done")
    assert f'data-actions="{aid} plants"' in client.get("/actions").data.decode()


# ---------------------------------------------------------------- short quiz: 5 questions (QUIZ_PER_TOPIC = 1)

def test_default_quiz_is_one_question_per_topic_preferring_linked():
    bank = load_bank()
    eligible = {"E1", "T1", "W2", "A1", "C1"}
    for seed in range(20):
        chosen = logic.personal_questions(bank, eligible, np.random.default_rng(seed))
        assert len(chosen) == 5 and sorted(q["topic"] for q in chosen) == sorted(logic.TOPICS)
        for q in chosen:
            linked_exists = any(set(x.get("linked_actions") or []) & eligible
                                for x in bank if x["topic"] == q["topic"])
            if linked_exists:                              # a linked question exists: one of those is used
                assert set(q.get("linked_actions") or []) & eligible
    orders = {tuple(q["topic"] for q in logic.personal_questions(bank, set(), np.random.default_rng(s)))
              for s in range(20)}
    assert len(orders) > 1                                 # the topic order is shuffled too


def test_different_visits_can_get_different_questions():
    hh, _ = logic.validate_profile(GOOD_PROFILE)
    a = logic.new_quiz(np.random.default_rng(1), hh)
    assert a == logic.new_quiz(np.random.default_rng(1), hh)          # same seed: same quiz (reproducible)
    ids = {tuple(r["id"] for r in logic.new_quiz(np.random.default_rng(s), hh)) for s in range(10)}
    assert len(ids) > 1                                                # other visits: other questions


def test_intro_screen_shows_before_question_one(client):
    signup(client)
    r = client.post("/profile", data=GOOD_PROFILE)
    assert r.headers["Location"].endswith("/quiz/start")
    assert client.get("/quiz").headers["Location"].endswith("/quiz/start")    # cannot skip the intro
    intro = client.get("/quiz/start").data.decode()
    assert "Quick knowledge check" in intro and "5 questions, about 1 minute" in intro
    assert "It isn’t graded" in intro and "Start the check" in intro
    assert client.post("/quiz/start").headers["Location"].endswith("/quiz")
    first = client.get("/quiz").data.decode()
    assert "Question <b>1</b> of 5" in first
    client.post("/quiz", data={"choice": "0"})
    assert client.get("/quiz/start").headers["Location"].endswith("/quiz")   # under way: no intro again
    assert "Question <b>2</b> of 5" in client.get("/quiz").data.decode()


def test_setting_3_gives_the_original_15_questions(tmp_path, model_path):
    app = create_app(db_path=tmp_path / "long.db", model_path=model_path, testing=True, quiz_per_topic=3)
    c = app.test_client()
    signup(c)
    c.post("/profile", data=GOOD_PROFILE)
    assert "15 questions, about 3 minutes" in c.get("/quiz/start").data.decode()
    finish_quiz(c)                                                     # 15 answers
    rid = db.connect(tmp_path / "long.db").execute("SELECT response_id FROM responses").fetchone()[0]
    quiz = [logic.shown_question(q) for q in db.get(tmp_path / "long.db", rid)["quiz_json"]]
    assert len(quiz) == 15
    for t in logic.TOPICS:                                             # one easy, medium, hard per topic
        assert sorted(q["difficulty"] for q in quiz if q["topic"] == t) == ["easy", "hard", "medium"]
    html = c.get("/results").data.decode()
    assert "20, 40, 60 or 80%" in html
    with pytest.raises(ValueError):
        create_app(db_path=tmp_path / "x.db", model_path=model_path, quiz_per_topic=2)


def test_results_page_works_with_the_short_quiz(client):
    to_results(client)
    html = client.get("/results").data.decode()
    assert "33% if you missed it and 67% if you got it right" in html
    assert "of 5</b> questions correctly" in html
    assert 'class="card plan-card"' in html


# ---------------------------------------------------------------- background: the sky on every page

def assert_sky_once(html, where):
    assert html.count('<div class="sky" aria-hidden="true">') == 1, where
    assert html.count('class="bird"') == 4 + 3 + 2, where             # three flocks
    assert "img/photos" not in html and "bg-photo" not in html and "bg-overlay" not in html, where


def test_every_page_has_the_sky_exactly_once_and_no_photo(client):
    for path in ["/", "/login", "/signup", "/community", "/about"]:
        assert_sky_once(client.get(path).data.decode(), path)
    signup(client)
    assert_sky_once(client.get("/profile").data.decode(), "/profile")
    client.post("/profile", data=GOOD_PROFILE)
    assert_sky_once(client.get("/quiz/start").data.decode(), "/quiz/start")
    client.post("/quiz/start")
    assert_sky_once(client.get("/quiz").data.decode(), "/quiz")
    assert_sky_once(client.post("/quiz", data={"choice": "0"}).data.decode(), "answered")
    for _ in range(4):
        client.post("/quiz", data={"choice": "0"})
    for path in ["/results", "/actions"]:
        assert_sky_once(client.get(path).data.decode(), path)
    r = client.get("/admin")                                           # a participant: the 403 page
    assert r.status_code == 403
    assert_sky_once(r.data.decode(), "403")
    assert_sky_once(as_researcher(client).get("/admin").data.decode(), "/admin")


def test_the_sky_is_included_in_one_place_only():
    users = [f.name for f in (ROOT / "app" / "templates").glob("*.html") if '"_sky.html"' in f.read_text(encoding="utf-8")]
    assert users == ["base.html"]


def test_photo_background_is_gone():
    files = [f for f in (ROOT / "app").rglob("*") if f.suffix in {".html", ".css", ".js", ".py"}]
    for f in files:
        text = f.read_text(encoding="utf-8")
        for old in ["img/photos", "page_photo", "photo_urls", "PHOTO_DIR", "bg-overlay", "bg.js"]:
            assert old not in text, (f.name, old)
    assert not list((ROOT / "app" / "static").rglob("*.webp"))


def test_reduced_motion_stops_birds_and_wind():
    css = (ROOT / "app" / "static" / "style.css").read_text(encoding="utf-8")
    blocks = css.split("@media (prefers-reduced-motion: reduce)")[1:]
    assert any(".flock, .bird, .wind path { animation: none !important; }" in b[:400] for b in blocks)
