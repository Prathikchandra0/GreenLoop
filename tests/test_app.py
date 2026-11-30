"""Tests for the Flask app (SPEC §10): routes, walk-through, validation, export, offline."""

import csv
import io
import re
import sys
from pathlib import Path

import joblib
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import create_app, db, logic                     # noqa: E402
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


def consent(c):
    return c.post("/", data={"agree": "yes"})


def finish_quiz(c, choice="0"):
    for _ in range(15):
        r = c.post("/quiz", data={"choice": choice})
        assert r.status_code == 200 and b"Why:" in r.data      # explanation shown after each answer


# ---------------------------------------------------------------- routes

def test_every_route_responds(client):
    assert client.get("/").status_code == 200
    for path in ["/profile", "/quiz", "/results"]:                # need consent first
        r = client.get(path)
        assert r.status_code == 302 and r.headers["Location"].endswith("/")
    assert client.get("/community").status_code == 200
    assert client.get("/export").status_code == 200


def test_consent_is_required(client):
    r = client.post("/", data={})
    assert r.status_code == 200 and b"Please tick the box" in r.data
    assert consent(client).headers["Location"].endswith("/profile")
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
    consent(client)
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
    consent(client)
    assert client.post("/profile", data=GOOD_PROFILE).headers["Location"].endswith("/quiz")
    assert client.post("/quiz", data={}).status_code == 400        # must pick an answer
    finish_quiz(client)
    r = client.get("/results")
    assert r.status_code == 200
    html = r.data.decode()
    assert "Your 5-action plan" in html and "simulated data" in html
    assert html.count('<li>\n        <h3>') >= 1                    # at least one planned action
    assert "no CO2 estimate" in html                                # awareness-only listed separately
    assert client.get("/results?budget=none").status_code == 200
    assert client.get("/results?budget=bogus").status_code == 400
    assert client.get("/community").status_code == 200


def test_quiz_has_15_questions_3_per_topic_and_scores_like_quiz_py(client, tmp_path):
    consent(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client, choice="1")
    client.get("/results")
    # The session cookie is signed, so read the participant id from the test database.
    with db.connect(tmp_path / "test.db") as con:
        rid = con.execute("SELECT response_id FROM responses").fetchone()[0]
    rec = db.get(tmp_path / "test.db", rid)
    quiz = [logic.shown_question(q) for q in rec["quiz_json"]]
    assert len(quiz) == 15
    assert sorted(q["topic"] for q in quiz).count("energy") == 3
    expected = score_quiz(quiz, [a["choice"] for a in rec["answers_json"]])
    assert rec["scores_json"] == pytest.approx(expected)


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
    consent(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client)
    client.get("/results")
    client.get("/results?budget=none")
    r = client.get("/export")
    assert r.status_code == 200 and r.mimetype == "text/csv"
    rows = list(csv.DictReader(io.StringIO(r.data.decode())))
    assert len(rows) == 1
    row = rows[0]
    assert row["consent"] == "1" and row["household_size"] == "4" and row["ward_id"] == "1"
    assert len(row["quiz_answers"].split(";")) == 15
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
    consent(client)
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
    consent(client)
    client.post("/profile", data=GOOD_PROFILE)
    finish_quiz(client)
    html = client.get("/results").data.decode()
    assert "biggest saving on paper" in html and "Expected saving" in html
    assert "estimates based on simulated data" in html
    # Totals on the page equal the definitions: expected = sum(saving x P_adopt).
    hh, _ = logic.validate_profile(GOOD_PROFILE)
    out = logic.build_plan(hh, {t: 0.6 for t in ["energy", "transport", "waste", "water", "consumption"]},
                           joblib.load(model_path), budget=10_000)
    g = out["compare"]["greenloop"]
    assert g["ids"] == [a["id"] for a in out["plan"]]
    assert g["expected_kg"] == pytest.approx(sum(a["saving_kg"] * a["p_adopt"] for a in out["plan"]))
    assert "Rs 1,500" in client.get("/results").data.decode() or "Rs 0" in html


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
    consent(client)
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
    consent(client)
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
    consent(client)
    html = client.get("/profile").data.decode()
    assert 'data-actions=""' in html
