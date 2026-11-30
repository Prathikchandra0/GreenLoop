"""
GreenLoop — Flask demo and pilot app  (SPEC §10)
===============================================

Pages:  /           consent (must agree before anything else)
        /profile    household questionnaire
        /quiz       15 questions, explanation after each answer
        /results    footprint, knowledge, top-5 GreenLoop plan with reasons
        /community  ward map + ward priorities
        /export     CSV of all stored responses (no personal identifiers)

Runs fully offline: no CDN, web fonts or external scripts; charts are inline
SVG drawn on the server. Start with:  python -m app   (binds 127.0.0.1, debug off)
"""

from __future__ import annotations

import json
import math
import secrets
from pathlib import Path

import joblib
import numpy as np
from flask import (Flask, Response, abort, jsonify, redirect, render_template, request,
                   session, url_for)
from markupsafe import Markup

from app import db, logic
from app.charts import bar_chart
from greenloop.footprint import DOMAINS
from greenloop.quiz import TOPICS

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
DEFAULT_MODEL = APP_DIR / "model" / "adoption_model.joblib"
DEFAULT_DB = APP_DIR / "data" / "pilot.db"
BUDGETS = {"10000": 10_000, "none": math.inf}       # the two settings evaluated in the paper


def load_or_train_model(path: Path):
    """Load the saved adoption model; train and save it the first time (about a minute)."""
    if not path.exists():
        from greenloop.adoption import train_full_model
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Training the adoption model once on simulated data -> {path}")
        joblib.dump(train_full_model(), path)
    return joblib.load(path)            # only ever loads the file this app wrote itself


def create_app(db_path=None, model_path=None, testing: bool = False) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secrets.token_hex(32),          # new key per start: sessions do not survive a restart
        DB_PATH=str(db_path or DEFAULT_DB),
        TESTING=testing,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.jinja_env.filters["inr"] = logic.format_inr        # {{ 102000|inr }} -> Rs 1,02,000
    Path(app.config["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    db.connect(app.config["DB_PATH"]).close()      # create the table if needed
    model = load_or_train_model(Path(model_path or DEFAULT_MODEL))
    # Simulated city average per person (kg CO2e/yr) for the meter's reference tick.
    # Read once from the exp0 results file; the app never writes to results/.
    city_per_person = None
    exp0 = ROOT / "results" / "exp0_summary.json"
    if exp0.exists():
        city_per_person = round(json.loads(exp0.read_text(encoding="utf-8"))
                                ["headline_per_capita_t_population_weighted"] * 1000)

    # ------------------------------------------------------------------ helpers
    def current():
        rid = session.get("rid")
        return db.get(app.config["DB_PATH"], rid) if rid else None

    def need(step):
        """Redirect to the first unfinished step (consent -> profile -> quiz)."""
        r = current()
        if r is None:
            return redirect(url_for("consent"))
        if step in ("quiz", "results") and not r.get("profile_json"):
            return redirect(url_for("profile"))
        if step == "results" and (not r.get("answers_json")
                                  or len(r["answers_json"]) < len(r["quiz_json"])):
            return redirect(url_for("quiz"))
        return None

    # ------------------------------------------------------------------ routes
    @app.route("/", methods=["GET", "POST"])
    def consent():
        error = None
        if request.method == "POST":
            if request.form.get("agree") == "yes":
                session.clear()
                session["rid"] = db.create_response(app.config["DB_PATH"])
                return redirect(url_for("profile"))
            error = "Please tick the box to agree before continuing."
        return render_template("consent.html", error=error)

    @app.route("/profile", methods=["GET", "POST"])
    def profile():
        if (r := need("profile")) is not None:
            return r
        errors, form = {}, {}
        if request.method == "POST":
            form = request.form
            household, errors = logic.validate_profile(form)
            if not errors:
                db.update(app.config["DB_PATH"], session["rid"], profile_json=household)
                if not current().get("quiz_json"):
                    rng = np.random.default_rng(int(session["rid"], 16))   # reproducible per participant
                    db.update(app.config["DB_PATH"], session["rid"], quiz_json=logic.new_quiz(rng),
                              answers_json=[])
                return redirect(url_for("quiz"))
        return render_template("profile.html", errors=errors, form=form, L=logic,
                               city_per_person=city_per_person,
                               status=400 if errors else 200), (400 if errors else 200)

    @app.route("/quiz", methods=["GET", "POST"])
    def quiz():
        if (r := need("quiz")) is not None:
            return r
        rec = current()
        qz, answers = rec["quiz_json"], rec["answers_json"] or []
        if request.method == "POST":
            i = len(answers)
            if i >= len(qz):
                return redirect(url_for("results"))
            shown = logic.shown_question(qz[i])
            choice = request.form.get("choice")
            if choice not in [str(k) for k in range(len(shown["options"]))]:
                return render_template("quiz.html", q=shown, n=i + 1, total=len(qz),
                                       error="Please choose an answer.", feedback=None), 400
            choice = int(choice)
            answers.append({"id": shown["id"], "choice": choice, "correct": choice == shown["answer_index"]})
            db.update(app.config["DB_PATH"], session["rid"], answers_json=answers)
            return render_template("quiz.html", q=shown, n=i + 1, total=len(qz), error=None,
                                   feedback={"choice": choice, "correct": choice == shown["answer_index"]},
                                   last=len(answers) == len(qz))
        if len(answers) >= len(qz):
            return redirect(url_for("results"))
        return render_template("quiz.html", q=logic.shown_question(qz[len(answers)]),
                               n=len(answers) + 1, total=len(qz), error=None, feedback=None)

    @app.route("/results")
    def results():
        if (r := need("results")) is not None:
            return r
        rec = current()
        key = request.args.get("budget", "10000")
        if key not in BUDGETS:
            abort(400)
        scores = logic.score(rec["quiz_json"], [a["choice"] for a in rec["answers_json"]])
        out = logic.build_plan(rec["profile_json"], scores, model, BUDGETS[key])
        plans = rec.get("plans_json") or {}
        plans[key] = [p["id"] for p in out["plan"]]
        db.update(app.config["DB_PATH"], session["rid"], scores_json=scores,
                  footprint_json=out["footprint"], plans_json=plans)
        fp = out["footprint"]
        hh = rec["profile_json"]["household_size"]
        fp_chart = bar_chart([(d.capitalize(), fp[d]) for d in DOMAINS], "kg CO2e/yr")
        k_chart = bar_chart([(logic.TOPIC_LABELS[t], scores[t] * 100) for t in TOPICS], "%",
                            max_value=100, colour="#3b528b")
        return render_template("results.html", out=out, fp=fp, per_capita=fp["total"] / hh,
                               fp_chart=Markup(fp_chart), k_chart=Markup(k_chart),
                               budget=key, n_correct=sum(a["correct"] for a in rec["answers_json"]),
                               total=len(rec["answers_json"]))

    @app.route("/community")
    def community():
        snippet = ROOT / "figures" / "ward_map_snippet.svg"
        pri = ROOT / "results" / "exp5_priorities.json"
        if not snippet.exists() or not pri.exists():
            return render_template("community.html", svg=None, lines=[], my_ward=None)
        lines = json.loads(pri.read_text(encoding="utf-8"))["priorities"]
        rec = current()
        my_ward = rec["profile_json"]["ward_id"] if rec and rec.get("profile_json") else None
        return render_template("community.html", svg=Markup(snippet.read_text(encoding="utf-8")),
                               lines=lines, my_ward=my_ward)

    @app.route("/api/footprint", methods=["POST"])
    def api_footprint():
        """
        Live carbon meter: takes the (possibly unfinished) profile form and returns
        the footprint from footprint.compute_footprint via logic.footprint_preview.
        Stateless and stores nothing.
        """
        data = request.get_json(silent=True) or request.form.to_dict()
        result, errors = logic.footprint_preview(data)
        if errors:
            return jsonify({"errors": errors}), 422
        result["city_per_person_kg"] = city_per_person
        return jsonify(result)

    @app.route("/export")
    def export():
        text = db.export_csv(app.config["DB_PATH"], TOPICS, DOMAINS)
        return Response(text, mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=greenloop_responses.csv"})

    return app
