"""
GreenLoop — Flask demo and pilot app  (SPEC §10, §14)
====================================================

Pages:  /             welcome: what the study is, then Sign up or Log in
        /signup       create a participant account (consent is part of the form)
        /login        log in with nickname and password
        /logout       log out (POST only)
        /account      change your password (logged-in users)
        /account/delete   delete all your data (POST only, participants)
        /profile      household questionnaire (5-step wizard, live carbon meter)
        /quiz/start   "Quick knowledge check" intro, shown before question 1
        /quiz         flip-card questions (5 by default, 15 with QUIZ_PER_TOPIC = 3)
        /results      carbon bill, knowledge, plan cards, what-if, commit
        /actions      My actions: mark as done, CO2 saved, level, badges
        /resume       old address: redirects to /login
        /community    hex ward map, ward panel, ward leaderboard (aggregate only)
        /about        how it works
        /admin        totals for the pilot (researchers only)
        /export       CSV of all stored responses (researchers only; no usernames)
API:    POST /api/footprint   live footprint for the meter (stores nothing)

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
                   send_from_directory, session, url_for)

from app import auth, db, engage, logic, wards
from greenloop.actions import load_actions
from greenloop.footprint import DOMAINS
from greenloop.quiz import TOPICS

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
DEFAULT_MODEL = APP_DIR / "model" / "adoption_model.joblib"
DEFAULT_DB = APP_DIR / "data" / "pilot.db"
BUDGETS = {"10000": 10_000, "none": math.inf}       # the two settings evaluated in the paper
# The two paper figures shown on /about (served read-only from figures/paper/).
ABOUT_FIGURES = {"fig_strategy_comparison.png", "fig_theoretical_vs_realised.png"}


# Extra instructions sent to the browser with every page (SPEC §15).
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",            # do not guess file types
    "X-Frame-Options": "DENY",                      # no other site may show our pages in a frame (older browsers)
    "Referrer-Policy": "no-referrer",               # do not tell other sites which page a link was on
    # No frames (newer browsers); forms may only post to this app; no changing where links point.
    "Content-Security-Policy": "frame-ancestors 'none'; form-action 'self'; base-uri 'self'",
}


def load_or_train_model(path: Path):
    """Load the saved adoption model; train and save it the first time (about a minute)."""
    if not path.exists():
        from greenloop.adoption import train_full_model
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Training the adoption model once on simulated data -> {path}")
        joblib.dump(train_full_model(), path)
    return joblib.load(path)            # only ever loads the file this app wrote itself


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def create_app(db_path=None, model_path=None, testing: bool = False, quiz_per_topic=None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=secrets.token_hex(32),          # new key per start: sessions do not survive a restart
        DB_PATH=str(db_path or DEFAULT_DB),
        TESTING=testing,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,               # page scripts cannot read the session cookie
        CSRF_ENABLED=not testing,                   # tests switch it off; test_auth.py checks it on
        # Quiz length: 1 question per topic (5 in all) unless the pilot asks for 3 (15).
        QUIZ_PER_TOPIC=int(quiz_per_topic or logic.QUIZ_PER_TOPIC),
    )
    QPT = app.config["QUIZ_PER_TOPIC"]
    if QPT not in (1, 3):
        raise ValueError("QUIZ_PER_TOPIC must be 1 (5 questions) or 3 (15 questions)")
    QUIZ_TOTAL = QPT * len(TOPICS)
    app.jinja_env.filters["inr"] = logic.format_inr        # {{ 102000|inr }} -> Rs 1,02,000
    app.jinja_env.filters["kg"] = lambda v: f"{v:,.0f}"    # {{ 1234.5|kg }} -> 1,234
    app.jinja_env.filters["day"] = logic.format_day        # {{ "2026-11-30"|day }} -> 30 Nov 2026
    DB = app.config["DB_PATH"]
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    db.connect(DB).close()                          # create the tables if needed
    model = load_or_train_model(Path(model_path or DEFAULT_MODEL))
    _, ACTIONS = load_actions()
    ACTION = {a["id"]: a for a in ACTIONS}
    TOPIC_OF = {a["id"]: a["topic"] for a in ACTIONS}

    # Numbers READ from results/ (the app never writes there).
    exp0 = read_json(ROOT / "results" / "exp0_summary.json")
    # Simulated city average per person (kg CO2e/yr): the meter's reference tick.
    city_per_person = round(exp0["headline_per_capita_t_population_weighted"] * 1000) if exp0 else None
    exp2 = read_json(ROOT / "results" / "exp2_summary.json")

        # ------------------------------------------------------------------ security
    app.before_request(auth.check_idle)             # log out people who have been away too long
    app.before_request(auth.check_csrf)             # every POST must carry the CSRF token

    @app.after_request
    def add_security_headers(response):
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("403.html"), 403

    # ------------------------------------------------------------------ helpers
    def current():
        rid = session.get("rid")
        return db.get(DB, rid) if rid else None

    def need(step):
        """Redirect to the first unfinished step (consent -> profile -> quiz -> results)."""
        if not session.get("user_id"):                # authentication: must be logged in
            return redirect(url_for("login", next=request.path))
        r = current()
        if r is None:                                  # a researcher account has no answers of its own
            if session.get("role") == "researcher":
                return redirect(url_for("admin"))
            auth.log_out()                             # a participant whose data was deleted in another browser
            return redirect(url_for("login"))
        if step in ("quiz", "results") and not r.get("profile_json"):
            return redirect(url_for("profile"))
        if step == "results" and (not r.get("answers_json")
                                  or len(r["answers_json"]) < len(r["quiz_json"])):
            return redirect(url_for("quiz"))
        return None

    @app.context_processor
    def nav_state():
        """Values every page can use: the meter's city average, the quiz length, who is logged in."""
        return {"city_per_person": city_per_person, "quiz_total": QUIZ_TOTAL,
                "csrf_token": auth.csrf_token,
                "user": {"name": session.get("username"), "role": session.get("role")}
                        if session.get("user_id") else None}

    # ------------------------------------------------------------------ welcome + accounts
    @app.route("/")
    def consent():
        """Welcome page: what the study is, then Sign up or Log in."""
        return render_template("consent.html", notice=session.pop("notice", None))

    @app.route("/signup", methods=["GET", "POST"])
    def signup():
        """Create a participant account (consent is part of the form), then start the profile."""
        errors, form = {}, {}
        if request.method == "POST":
            form = request.form
            username = form.get("username", "").strip()
            password = form.get("password", "")
            errors = auth.validate_signup(username, password, form.get("confirm", ""),
                                          form.get("agree") == "yes")
            if not errors:
                uid = db.create_user(DB, username, auth.hash_password(password))   # role = participant
                if uid is None:
                    errors["username"] = "That username is already taken. Please choose another."
                else:
                    db.create_response(DB, uid)
                    auth.log_in(db.get_user_by_id(DB, uid))
                    return redirect(url_for("profile"))
        return render_template("signup.html", errors=errors, form=form), (400 if errors else 200)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            user, error = auth.authenticate(request.form.get("username", ""), request.form.get("password", ""))
            if user:
                auth.log_in(user)
                nxt = request.args.get("next", "")
                # Only go back to a page on THIS site (a full URL here could send people elsewhere).
                if auth.safe_next(nxt):
                    return redirect(nxt)
                return redirect(url_for("admin") if user["role"] == "researcher" else url_for("actions"))
        return (render_template("login.html", error=error, username=request.form.get("username", ""),
                                notice=session.pop("notice", None)),
                400 if error else 200)

    @app.route("/logout", methods=["POST"])
    def logout():
        auth.log_out()
        return redirect(url_for("consent"))

    def account_page(errors=None, failed=None):
        """Show the account page. failed = which form had a problem: "change", "delete" or None."""
        return (render_template("account.html", errors=errors or {}, failed=failed, min_password=auth.MIN_PASSWORD,
                                notice=session.pop("notice", None)), 400 if failed else 200)

    @app.route("/account", methods=["GET", "POST"])
    @auth.login_required
    def account():
        """Change your own password (participants and researchers)."""
        user = db.get_user_by_id(DB, session["user_id"])
        if user is None:                               # the account no longer exists
            auth.log_out()
            return redirect(url_for("login"))
        if request.method == "POST":
            password = request.form.get("password", "")
            errors = auth.validate_password_change(user["password_hash"], request.form.get("current", ""),
                                                   password, request.form.get("confirm", ""))
            if errors:
                return account_page(errors, "change")
            db.set_password(DB, user["user_id"], auth.hash_password(password))
            session["notice"] = "Your password has been changed."
            return redirect(url_for("account"))
        return account_page()

    @app.route("/account/delete", methods=["POST"])
    @auth.role_required("participant")                 # researchers cannot delete themselves here
    def account_delete():
        """Withdraw: delete everything stored about the logged-in participant."""
        user = db.get_user_by_id(DB, session["user_id"])
        if user is None:                               # already deleted in another browser
            auth.log_out()
            return redirect(url_for("login"))
        errors = auth.validate_delete(user["password_hash"], request.form.get("delete_password", ""),
                                      request.form.get("understand") == "yes")
        if errors:
            return account_page(errors, "delete")
        db.delete_participant(DB, user["user_id"])
        auth.log_out()
        session["notice"] = "Your data has been deleted."
        return redirect(url_for("consent"))

    @app.route("/resume")
    def resume():
        """Old links to the return-code page now go to the login page."""
        return redirect(url_for("login"))

    # ------------------------------------------------------------------ profile
    @app.route("/profile", methods=["GET", "POST"])
    def profile():
        if (r := need("profile")) is not None:
            return r
        errors, form = {}, {}
        if request.method == "POST":
            form = request.form
            household, errors = logic.validate_profile(form)
            if not errors:
                db.update(DB, session["rid"], profile_json=household)
                if not current().get("quiz_json"):
                    rng = np.random.default_rng(int(session["rid"], 16))   # reproducible per participant
                    db.update(DB, session["rid"], quiz_json=logic.new_quiz(rng, household, QPT),
                              answers_json=[])
                return redirect(url_for("quiz_start"))
        return render_template("profile.html", errors=errors, form=form, L=logic,
                               status=400 if errors else 200), (400 if errors else 200)

    # ------------------------------------------------------------------ quiz
    def correct_run(answers):
        """How many answers in a row, ending with the latest, were right (for the gentle streak chip)."""
        n = 0
        for a in reversed(answers):
            if not a["correct"]:
                break
            n += 1
        return n

    def quiz_page(rec, q, n, total, feedback=None, error=None, last=False, status=200):
        answers = rec["answers_json"] or []
        eligible = logic.eligible_actions(rec["profile_json"])
        mine = [a for a in (q.get("linked_actions") or []) if a in eligible]
        return render_template("quiz.html", q=q, n=n, total=total, feedback=feedback, error=error,
                               last=last, run=correct_run(answers),
                               topic_label=logic.TOPIC_LABELS[q["topic"]],
                               linked=[ACTION[a]["name"] for a in mine]), status

    @app.route("/quiz/start", methods=["GET", "POST"])
    def quiz_start():
        """The intro screen before question 1: what the check is and why (not graded)."""
        if (r := need("quiz")) is not None:
            return r
        rec = current()
        if rec["answers_json"]:                          # already under way: carry on
            return redirect(url_for("quiz"))
        if request.method == "POST":                     # "Start the check"
            session["quiz_started"] = rec["response_id"]
            return redirect(url_for("quiz"))
        n = len(rec["quiz_json"])
        return render_template("quiz_start.html", n=n, minutes=max(1, round(n * 12 / 60)))

    @app.route("/quiz", methods=["GET", "POST"])
    def quiz():
        if (r := need("quiz")) is not None:
            return r
        rec = current()
        qz, answers = rec["quiz_json"], rec["answers_json"] or []
        # Question 1 is always preceded by the intro screen.
        if request.method == "GET" and not answers and session.get("quiz_started") != rec["response_id"]:
            return redirect(url_for("quiz_start"))
        if request.method == "POST":
            i = len(answers)
            if i >= len(qz):
                return redirect(url_for("results"))
            shown = logic.shown_question(qz[i])
            choice = request.form.get("choice")
            if choice not in [str(k) for k in range(len(shown["options"]))]:
                return quiz_page(rec, shown, i + 1, len(qz), error="Please choose an answer.", status=400)
            choice = int(choice)
            answers.append({"id": shown["id"], "choice": choice, "correct": choice == shown["answer_index"]})
            db.update(DB, session["rid"], answers_json=answers)
            rec["answers_json"] = answers
            return quiz_page(rec, shown, i + 1, len(qz),
                             feedback={"choice": choice, "correct": choice == shown["answer_index"]},
                             last=len(answers) == len(qz))
        if len(answers) >= len(qz):
            return redirect(url_for("results"))
        return quiz_page(rec, logic.shown_question(qz[len(answers)]), len(answers) + 1, len(qz))

    # ------------------------------------------------------------------ results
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
        db.update(DB, session["rid"], scores_json=scores, footprint_json=out["footprint"], plans_json=plans)
        # Remember what each plan card showed, so "Commit" stores exactly those numbers.
        cache = session.get("plan_cards", {})
        cache[key] = {p["id"]: [round(p["saving_kg"], 2), round(p["p_adopt"], 4)] for p in out["plan"]}
        session["plan_cards"] = cache
        for p in out["plan"]:
            p["quiz"] = logic.linked_question(p["id"], rec["quiz_json"], rec["answers_json"])
        hh = rec["profile_json"]
        fp = out["footprint"]
        committed = {c["action_id"] for c in db.commitments(DB, session["rid"])}
        # The biggest single saving on the plan sets the scale for every card's bar,
        # so the cards can be compared with each other (the comparison has its own scale).
        scale = max([p["saving_kg"] for p in out["plan"]] + [1])
        return render_template(
            "results.html", out=out, fp=fp, hh=hh, per_person=fp["total"] / hh["household_size"],
            bill=logic.carbon_bill(hh, fp), scores=scores, topics=TOPICS, labels=logic.TOPIC_LABELS,
            budget=key, n_correct=sum(a["correct"] for a in rec["answers_json"]),
            per_topic=len(rec["quiz_json"]) // len(TOPICS),     # this participant's quiz: 1 or 3
            total=len(rec["answers_json"]), committed=committed, bar_scale=scale,
            house={"dwelling": hh["dwelling_type"], "ac": "yes" if hh["has_ac"] else "no",
                   "light": hh["lighting_type"], "people": min(8, hh["household_size"]),
                   "vehicle": logic.HOUSE_VEHICLE.get(hh["primary_mode"], "none"),
                   "bins": "segregated" if hh["segregates_waste"] else "mixed",
                   "compost": "yes" if hh["composts"] else "no", "diet": hh["diet_type"],
                   "viewbox": "4 16 476 286"})

    @app.route("/commit", methods=["POST"])
    def commit():
        """Commit to one action from the plan just shown; then go to My actions."""
        if (r := need("results")) is not None:
            return r
        key, aid = request.form.get("budget", "10000"), request.form.get("action_id", "")
        card = session.get("plan_cards", {}).get(key, {}).get(aid)
        if card is None:                  # only actions on a plan this person was shown
            abort(400)
        db.commit(DB, session["rid"], aid, key, card[0], card[1])
        return redirect(url_for("actions", _anchor=f"act-{aid}"))

    # ------------------------------------------------------------------ my actions
    @app.route("/actions")
    def actions():
        if (r := need("results")) is not None:
            return r
        rec = current()
        items = db.commitments(DB, session["rid"])
        for c in items:
            c["name"] = ACTION[c["action_id"]]["name"]
            c["topic"] = TOPIC_OF[c["action_id"]]
        done_ids = [c["action_id"] for c in items if c["done_date"]]
        hh = rec["profile_json"]
        yearly = engage.yearly_saving(items)

        return render_template(
            "actions.html", items=items, yearly=yearly, so_far=engage.saved_so_far(items),
            level=engage.level(yearly), levels=engage.LEVELS, streak=engage.streak(items),
            badges=engage.badges(items, TOPIC_OF),
            celebrate=session.pop("celebrate", False), labels=logic.TOPIC_LABELS,
            house={"dwelling": hh["dwelling_type"], "ac": "yes" if hh["has_ac"] else "no",
                   "light": hh["lighting_type"], "people": min(8, hh["household_size"]),
                   "vehicle": logic.HOUSE_VEHICLE.get(hh["primary_mode"], "none"),
                   "bins": "segregated" if hh["segregates_waste"] else "mixed",
                   "compost": "yes" if hh["composts"] else "no", "diet": hh["diet_type"],
                   "actions": engage.house_tokens(done_ids),
                   "level": engage.level(yearly)["name"].lower(), "viewbox": "4 16 476 286"})

    @app.route("/actions/<aid>/<what>", methods=["POST"])
    def action_change(aid, what):
        """what = done | undo | remove. Only ever changes this participant's own rows."""
        if (r := need("results")) is not None:
            return r
        if what not in ("done", "undo", "remove") or aid not in ACTION:
            abort(400)
        before = db.commitments(DB, session["rid"])
        if aid not in {c["action_id"] for c in before}:
            abort(404)
        if what == "done":
            db.set_done(DB, session["rid"], aid, True)
            # The one celebration moment: the FIRST action ever marked done.
            if not any(c["done_date"] for c in before):
                session["celebrate"] = True
        elif what == "undo":
            db.set_done(DB, session["rid"], aid, False)
        else:
            db.uncommit(DB, session["rid"], aid)
        return redirect(url_for("actions", _anchor=f"act-{aid}" if what != "remove" else None))

    # ------------------------------------------------------------------ community
    @app.route("/community")
    def community():
        ward_list = wards.load_wards(ROOT / "results", city_per_person)
        rec = current()
        my_ward = rec["profile_json"]["ward_id"] if rec and rec.get("profile_json") else None
        sel = request.args.get("ward", type=int)
        if sel is None:
            sel = my_ward if my_ward is not None else 0
        selected = next((w for w in ward_list if w["id"] == sel), None)
        ranked, too_few = wards.leaderboard(db.ward_progress(DB))
        width, height = wards.map_size()
        return render_template("community.html", wards=ward_list, selected=selected, my_ward=my_ward,
                               ranked=ranked, too_few=too_few, steps=wards.STEPS,
                               width=width, height=height, action_names={a: ACTION[a]["name"] for a in ACTION},
                               topic_labels=logic.TOPIC_LABELS)

    # ------------------------------------------------------------------ about
    @app.route("/about")
    def about():
        s = exp2["strategies"] if exp2 else None
        return render_template("about.html", s=s, n_households=exp0["n_households"] if exp0 else None)

    @app.route("/figure/<name>")
    def figure(name):
        """Serve one of the two paper figures used on /about (read-only, whitelisted)."""
        if name not in ABOUT_FIGURES:
            abort(404)
        return send_from_directory(ROOT / "figures" / "paper", name)

    # ------------------------------------------------------------------ API + export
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

    @app.route("/admin")
    @auth.role_required("researcher")                  # authorization: researchers only
    def admin():
        return render_template("admin.html", counts=db.count_summary(DB))

    @app.route("/export")
    @auth.role_required("researcher")
    def export():
        text = db.export_csv(DB, TOPICS, DOMAINS)
        return Response(text, mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=greenloop_responses.csv"})

    return app
