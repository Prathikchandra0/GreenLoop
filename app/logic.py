"""
GreenLoop app — the logic behind the pages (no Flask here, so it is easy to test)
================================================================================

  validate_profile(form)   -> (household dict in datagen's format, {field: error})
  new_quiz(rng, household)  -> the 15 questions a user sees (1 easy/medium/hard per topic,
                              preferring questions linked to actions this household can do)
  carbon_bill(household, fp) -> the footprint as itemised bill lines (quantity x rate = kg)
  score(quiz, answers)     -> Laplace-smoothed score per topic (exactly quiz.py)
  build_plan(...)          -> footprint, top-5 GreenLoop plan with reasons, awareness actions

The plan uses the SAME functions as the paper's experiments (footprint.py,
actions.py, adoption.build_pairs, recommender.select with the GreenLoop
score), so what the demo shows is what was evaluated.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from greenloop import recommender as rec
from greenloop.actions import co2_actions, household_savings, load_actions
from greenloop.adoption import build_pairs
from greenloop.datagen import DIETS, DWELLINGS, LIGHTING, MODES, WARD_ARCHETYPE
from greenloop.footprint import DOMAINS, compute_footprint, load_factors
from greenloop.footprint import effective_waste_factor
from greenloop.quiz import DIFFICULTIES, TOPICS, load_bank, present_question, score_quiz

# ---------------------------------------------------------------------------
# Labels shown to users (internal names stay the same as in datagen)
# ---------------------------------------------------------------------------
MODE_LABELS = {
    "car_petrol": "Car (petrol)", "car_diesel": "Car (diesel)", "car_cng": "Car (CNG)",
    "car_electric": "Car (electric)", "two_wheeler_petrol": "Two-wheeler (petrol)",
    "two_wheeler_electric": "Two-wheeler (electric)", "auto_rickshaw_cng": "Auto-rickshaw",
    "bus": "Bus", "metro_rail": "Metro rail", "walk_cycle": "Walk / cycle",
}
DIET_LABELS = {"vegetarian": "Vegetarian", "eggetarian": "Vegetarian + eggs",
               "mixed": "Mixed (meat/fish sometimes)", "non_veg_frequent": "Meat/fish most days"}
LIGHT_LABELS = {"incandescent": "Mostly old yellow (incandescent) bulbs", "cfl": "Mostly CFL tubes/bulbs",
                "mixed": "A mix", "all_led": "All LED"}
DWELLING_LABELS = {"apartment": "Apartment / flat", "independent": "Independent house",
                   "shared": "Shared accommodation / hostel"}
# Income band -> the rupee value used in calculations (middle of the band; the
# top band uses Rs 1.5 lakh). The classifier only sees the band and cost/income.
INCOME_BANDS = {"<25k": ("Below Rs 25,000", 18_000), "25-50k": ("Rs 25,000 - 50,000", 37_500),
                "50-100k": ("Rs 50,000 - 1 lakh", 75_000), ">100k": ("Above Rs 1 lakh", 150_000)}
# (value, label) lists used to build the <select> menus on the profile page.
OPTIONS = {
    "income_band": [(k, v[0]) for k, v in INCOME_BANDS.items()],
    "dwelling_type": list(DWELLING_LABELS.items()),
    "ward_id": [(str(i), f"Ward {i}") for i in range(12)],
    "lighting_type": list(LIGHT_LABELS.items()),
    "primary_mode": list(MODE_LABELS.items()),
    "secondary_mode": [("none", "None")] + list(MODE_LABELS.items()),
    "diet_type": list(DIET_LABELS.items()),
    "yesno": [("yes", "Yes"), ("no", "No")],
}
# Travel mode -> which vehicle the living house draws (same mapping as wizard.js).
HOUSE_VEHICLE = {"car_petrol": "car", "car_diesel": "car", "car_cng": "car", "car_electric": "car",
                 "two_wheeler_petrol": "scooter", "two_wheeler_electric": "scooter",
                 "auto_rickshaw_cng": "auto", "bus": "bus", "metro_rail": "metro", "walk_cycle": "walk"}
DEFAULT_WATER_LPCD = 150         # CPHEEO metro norm (SPEC §1)
DEFAULT_WASTE_KG_PP = 0.45        # NIUA urban average (SPEC §1)
TOPIC_LABELS = {"energy": "Energy", "transport": "Transport", "waste": "Waste",
                "water": "Water", "consumption": "Consumption"}


def format_inr(amount) -> str:
    """
    Indian digit grouping: the last 3 digits, then groups of 2.
    102000 -> 'Rs 1,02,000'; 1500 -> 'Rs 1,500'; 0 -> 'Rs 0'.
    """
    n = int(round(float(amount)))
    sign, s = ("-" if n < 0 else ""), str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:                 # peel off pairs of digits from the right
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return f"Rs {sign}{s}"


def format_day(iso: str) -> str:
    """'2026-11-30' -> '30 Nov 2026' (the way dates are usually written in India)."""
    from datetime import date
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b')} {d.year}"


# ---------------------------------------------------------------------------
# Profile validation
# ---------------------------------------------------------------------------

def _num(form, name, lo, hi, errors, label, integer=False, default=None):
    """Read a number from the form; record a clear error if it is missing or out of range."""
    raw = (form.get(name) or "").strip()
    if raw == "" and default is not None:
        return default
    try:
        v = int(raw) if integer else float(raw)
    except ValueError:
        errors[name] = f"{label}: please enter a {'whole ' if integer else ''}number."
        return None
    if not (lo <= v <= hi):
        errors[name] = f"{label}: must be between {lo} and {hi}."
        return None
    return v


def _choice(form, name, allowed, errors, label):
    v = form.get(name)
    if v not in allowed:
        errors[name] = f"{label}: please choose one option."
        return None
    return v


def validate_profile(form) -> tuple:
    """
    Turn the submitted profile form into a household dict in datagen's format.
    Returns (household or None, errors). Every rule gives a plain-English message.
    """
    e = {}
    hh = _num(form, "household_size", 1, 20, e, "People in your household", integer=True)
    band = _choice(form, "income_band", INCOME_BANDS, e, "Monthly household income")
    dwelling = _choice(form, "dwelling_type", DWELLINGS, e, "Type of home")
    kwh = _num(form, "electricity_kwh_month", 0, 3000, e, "Electricity units per month")
    has_ac = _choice(form, "has_ac", ["yes", "no"], e, "Air-conditioner")
    ac_hours = _num(form, "ac_hours_day", 0, 24, e, "AC hours per day", default=0.0)
    if has_ac == "yes" and ac_hours is not None and ac_hours <= 0:
        e["ac_hours_day"] = "AC hours per day: you said you have AC, so enter how many hours a day (more than 0)."
    if has_ac == "no" and ac_hours:
        e["ac_hours_day"] = "AC hours per day: you said you have no AC, so leave this as 0."
    light = _choice(form, "lighting_type", LIGHTING, e, "Lighting")
    mode = _choice(form, "primary_mode", MODES, e, "Main way you travel")
    km = _num(form, "km_month", 0, 10000, e, "Km per month (main)")
    mode2 = _choice(form, "secondary_mode", ["none"] + MODES, e, "Second way you travel")
    km2 = _num(form, "secondary_km_month", 0, 10000, e, "Km per month (second)", default=0.0)
    if mode2 == "none" and km2:
        e["secondary_km_month"] = "Km per month (second): you chose no second mode, so leave this as 0."
    if mode2 and mode2 != "none" and mode2 == mode:
        e["secondary_mode"] = "Second way you travel: choose a different mode from your main one, or 'None'."
    diet = _choice(form, "diet_type", DIETS, e, "Diet")
    seg = _choice(form, "segregates_waste", ["yes", "no"], e, "Waste segregation")
    comp = _choice(form, "composts", ["yes", "no"], e, "Composting")
    if (form.get("ward_id") or "").strip() == "":
        ward = None
        e["ward_id"] = "Ward: please choose your ward (see the Community map)."
    else:
        ward = _num(form, "ward_id", 0, 11, e, "Ward", integer=True)
    lpcd = _num(form, "water_lpcd", 20, 1000, e, "Water use (litres per person per day)",
                default=float(DEFAULT_WATER_LPCD))
    waste_pp = _num(form, "waste_kg_person_day", 0.05, 5, e, "Waste (kg per person per day)",
                    default=DEFAULT_WASTE_KG_PP)
    if e:
        return None, e
    household = {
        "user_id": 0, "ward_id": ward, "ward_archetype": WARD_ARCHETYPE[ward],
        "household_size": hh, "income_band": band, "monthly_income": INCOME_BANDS[band][1],
        "dwelling_type": dwelling, "electricity_kwh_month": kwh,
        "has_ac": has_ac == "yes", "ac_hours_day": ac_hours if has_ac == "yes" else 0.0,
        "lighting_type": light, "primary_mode": mode, "km_month": km,
        "secondary_mode": mode2, "secondary_km_month": km2 if mode2 != "none" else 0.0,
        "diet_type": diet,
        "waste_kg_person_day": waste_pp, "waste_kg_day": waste_pp * hh,     # household total
        "segregates_waste": seg == "yes", "composts": comp == "yes",
        "water_lpcd": lpcd, "water_kl_month": lpcd * hh * 30 / 1000,      # litres/day -> kL/month
    }
    return household, {}


# ---------------------------------------------------------------------------
# Live footprint preview for the carbon meter (POST /api/footprint)
# ---------------------------------------------------------------------------

# Neutral stand-ins for questions the user has NOT answered yet, so the meter
# can move from the first answer. They are only used for this preview; the
# real profile is validated with no defaults (validate_profile above).
PREVIEW_DEFAULTS = {
    "household_size": "4", "income_band": "25-50k", "dwelling_type": "apartment", "ward_id": "0",
    "electricity_kwh_month": "150", "has_ac": "no", "ac_hours_day": "0", "lighting_type": "mixed",
    "primary_mode": "bus", "km_month": "400", "secondary_mode": "none", "secondary_km_month": "0",
    "diet_type": "mixed", "segregates_waste": "no", "composts": "no",
    "waste_kg_person_day": str(DEFAULT_WASTE_KG_PP), "water_lpcd": str(DEFAULT_WATER_LPCD),
}


TYPICAL_AC_HOURS = 4     # also the value the AC-hours slider jumps to when revealed (wizard.js)


def footprint_preview(form) -> tuple:
    """
    Footprint for a possibly half-finished profile. Answered fields are used as
    given; missing ones come from PREVIEW_DEFAULTS. Returns (result dict, errors).
    The arithmetic is footprint.compute_footprint — the formula exists only once.
    """
    merged = dict(PREVIEW_DEFAULTS)
    merged.update({k: v for k, v in form.items() if str(v).strip() != ""})
    # Keep combinations the validator would reject while the user is mid-way:
    if merged["has_ac"] == "no":
        merged["ac_hours_day"] = "0"            # AC hours only count when there is an AC
    if merged["secondary_mode"] == "none" or merged["secondary_mode"] == merged["primary_mode"]:
        merged["secondary_mode"], merged["secondary_km_month"] = "none", "0"
    # Half-finished but plausible: the user said "AC: yes" but has not set the
    # hours yet. The strict check (final submit) rejects 0 hours; the PREVIEW
    # uses a typical value instead and tells the page it did so (a "hint").
    hints = {}
    if merged["has_ac"] == "yes" and _is_zero_or_blank(merged.get("ac_hours_day")):
        merged["ac_hours_day"] = str(TYPICAL_AC_HOURS)
        hints["ac_hours_day"] = f"Using a typical {TYPICAL_AC_HOURS} hours a day until you set it."
    household, errors = validate_profile(merged)
    if errors:
        return None, errors          # a genuinely invalid answer (e.g. 0 people): the page shows a note
    fp = compute_footprint(household, load_factors())
    answered = sum(1 for k in PREVIEW_DEFAULTS if str(form.get(k, "")).strip() != "")
    return {
        "domains": {d: round(fp[d], 1) for d in DOMAINS},
        "total_kg": round(fp["total"], 1),
        "per_person_kg": round(fp["total"] / household["household_size"], 1),
        "answered": answered, "questions": len(PREVIEW_DEFAULTS),
        "hints": hints,
    }, {}


def _is_zero_or_blank(v) -> bool:
    try:
        return float(str(v).strip() or 0) == 0
    except ValueError:
        return False                 # not a number: leave it for the validator to report


# ---------------------------------------------------------------------------
# Quiz
# ---------------------------------------------------------------------------

def eligible_actions(household: dict) -> set:
    """Ids of the CO2 actions this household can do (same eligibility rules as the study)."""
    params, actions = load_actions()
    return set(household_savings(household, co2_actions(actions), load_factors(), params))


# QUIZ LENGTH (app only). 1 = the short check: 5 questions, one per topic.
# 3 = the original long quiz: 15 questions, one easy/medium/hard per topic,
# as in the paper's simulation. Change it here, or start the app with
# `python -m app --quiz-per-topic 3` (see SPEC §14).
QUIZ_PER_TOPIC = 1


def _pick(pool_all: list, eligible: set, rng: np.random.Generator) -> dict:
    """Prefer questions linked to an action this household can do; otherwise any of them."""
    linked = [q for q in pool_all if set(q.get("linked_actions") or []) & eligible]
    pool = linked or pool_all                              # random fallback when none is linked
    return pool[int(rng.integers(len(pool)))]


def personal_questions(bank: list, eligible: set, rng: np.random.Generator,
                       per_topic: int = QUIZ_PER_TOPIC) -> list:
    """
    The app's question choice. Topics come in a random order.
      per_topic = 1: one question per topic, any difficulty (5 questions).
      per_topic = 3: one easy, one medium and one hard per topic (15), like
                     quiz.py's select_questions.
    Within each pool, a question linked to an action this household can do is
    preferred (it prepares them for their own plan); otherwise the pick is
    random. The SIMULATION picked at random and used 3 per topic; scoring is
    the same quiz.score_quiz either way.
    """
    if per_topic not in (1, 3):
        raise ValueError("QUIZ_PER_TOPIC must be 1 (5 questions) or 3 (15 questions)")
    chosen = []
    for i in rng.permutation(len(TOPICS)):                # random topic order
        topic = TOPICS[int(i)]
        if per_topic == 1:
            chosen.append(_pick([q for q in bank if q["topic"] == topic], eligible, rng))
        else:
            for d in DIFFICULTIES:
                chosen.append(_pick([q for q in bank if q["topic"] == topic and q["difficulty"] == d],
                                    eligible, rng))
    return chosen


def new_quiz(rng: np.random.Generator, household: dict | None = None,
             per_topic: int = QUIZ_PER_TOPIC) -> list:
    """
    The questions this participant sees (5 or 15, see QUIZ_PER_TOPIC), options
    shuffled with the same function as quiz.py. Returns compact records
    {id, order} that are small enough to store; `order[i]` = bank index shown
    at position i.
    """
    bank = {q["id"]: q for q in load_bank()}
    eligible = eligible_actions(household) if household else set()
    out = []
    for q in personal_questions(list(bank.values()), eligible, rng, per_topic):
        shown = present_question(q, rng)
        order = [q["options"].index(opt) for opt in shown["options"]]
        out.append({"id": q["id"], "order": order})
    return out


def shown_question(record: dict) -> dict:
    """Rebuild the question as the user sees it from its compact record."""
    q = {x["id"]: x for x in load_bank()}[record["id"]]
    shown = dict(q)
    shown["options"] = [q["options"][i] for i in record["order"]]
    shown["answer_index"] = record["order"].index(q["answer_index"])
    return shown


def score(quiz: list, answers: list) -> dict:
    """Laplace-smoothed knowledge per topic — the exact quiz.score_quiz function."""
    return score_quiz([shown_question(r) for r in quiz], answers)


# ---------------------------------------------------------------------------
# Results: footprint + GreenLoop plan
# ---------------------------------------------------------------------------

def build_plan(household: dict, scores: dict, model, budget: float) -> dict:
    """
    The same pipeline as the experiments, for one real household:
    eligible CO2 actions + personalised savings -> P_adopt from the trained
    model -> GreenLoop score -> greedy selection under K=5, budget, effort 12.
    """
    factors = load_factors()
    params, actions = load_actions()
    fp = compute_footprint(household, factors)
    pop = pd.DataFrame([household])
    quiz_df = pd.DataFrame([{"user_id": 0, **{f"quiz_{t}": scores[t] for t in TOPICS}}])
    pairs = build_pairs(pop, quiz_df, actions, factors, params)
    by_id = {a["id"]: a for a in actions}
    awareness = [a for a in actions if a["awareness_only"]]
    if pairs.empty:
        return {"footprint": fp, "plan": [], "awareness": awareness, "n_eligible": 0, "compare": None}
    pairs["domain"] = pairs["action_id"].map(lambda i: by_id[i]["domain"])
    pairs["p_adopt"] = model.predict_proba(pairs)
    excludes = {i: a.get("excludes", []) for i, a in by_id.items()}
    domain_fp = {d: fp[d] for d in DOMAINS}
    chosen = rec.select(pairs.reset_index(drop=True), domain_fp, "greenloop", excludes, budget=budget)
    # For comparison only (shown on the results page): what a "biggest saving on
    # paper" app would pick under the same budget and limits.
    chosen_ms = rec.select(pairs.reset_index(drop=True), domain_fp, "max_saving", excludes, budget=budget)

    def totals(ids):
        """Paper saving (with the study's per-domain cap) and expected saving = sum of saving x P_adopt."""
        rows = pairs.set_index("action_id").loc[ids] if ids else pairs.iloc[0:0]
        paper = rec.capped_total(dict(zip(ids, rows["saving_kg"])),
                                 dict(zip(ids, rows["domain"])), domain_fp) if ids else 0.0
        expected = float((rows["saving_kg"] * rows["p_adopt"]).sum()) if ids else 0.0
        return {"ids": list(ids), "names": [by_id[i]["name"] for i in ids],
                "paper_kg": paper, "expected_kg": expected}

    compare = {"greenloop": totals(chosen), "max_saving": totals(chosen_ms)}
    plan = []
    for aid in chosen:
        row = pairs[pairs.action_id == aid].iloc[0]
        a = by_id[aid]
        plan.append({
            "id": aid, "name": a["name"], "description": a["description"], "topic": a["topic"],
            "domain": a["domain"],
            "saving_kg": float(row["saving_kg"]), "p_adopt": float(row["p_adopt"]),
            "knowledge": float(row["quiz_score"]), "readiness": float(rec.g(row["quiz_score"])),
            "score": float(row["saving_kg"] * row["p_adopt"] * rec.g(row["quiz_score"])),
            "cost_inr": a["cost_inr"], "effort": a["effort"], "formula": a["formula"],
            "reason": rec.explain(row),
        })
    return {"footprint": fp, "plan": plan, "awareness": awareness, "n_eligible": int(len(pairs)),
            "compare": compare}

# ---------------------------------------------------------------------------
# "Your carbon bill": the footprint itemised like an electricity bill
# ---------------------------------------------------------------------------

FOOD_SHORT = {"vegetarian": "vegetarian", "eggetarian": "vegetarian + eggs",
              "mixed": "meat or fish sometimes", "non_veg_frequent": "meat or fish most days"}


def carbon_bill(household: dict, fp: dict) -> list:
    """
    Bill lines {item, domain, quantity, unit, rate, rate_unit, kg}. Quantity x
    rate = kg for every line; the domain totals match footprint.py exactly (the
    kg column for each domain IS footprint.py's number, split by mode for travel).
    For waste the rate is the EFFECTIVE factor after composting and recycling.
    """
    f = load_factors()
    hh = household
    lines = [{"item": "Electricity", "domain": "electricity",
              "quantity": hh["electricity_kwh_month"] * 12, "unit": "kWh a year",
              "rate": f["grid_india"], "rate_unit": "kg per kWh", "kg": fp["electricity"]}]
    for mode, km in [(hh["primary_mode"], hh["km_month"]),
                     (hh["secondary_mode"], hh["secondary_km_month"])]:
        if mode != "none" and km:
            lines.append({"item": "Travel: " + MODE_LABELS[mode].lower(), "domain": "transport",
                          "quantity": km * 12, "unit": "km a year", "rate": f[mode],
                          "rate_unit": "kg per km", "kg": km * 12 * f[mode]})
    lines.append({"item": "Food: " + FOOD_SHORT[hh["diet_type"]], "domain": "diet",
                  "quantity": hh["household_size"], "unit": "people", "rate": f[hh["diet_type"]],
                  "rate_unit": "kg per person a year", "kg": fp["diet"]})
    waste_kg = hh["waste_kg_day"] * 365
    lines.append({"item": "Waste", "domain": "waste", "quantity": waste_kg, "unit": "kg a year",
                  "rate": float(effective_waste_factor(hh["composts"], hh["segregates_waste"], f)),
                  "rate_unit": "kg per kg (after composting and recycling)", "kg": fp["waste"]})
    lines.append({"item": "Water supply", "domain": "water", "quantity": hh["water_kl_month"] * 12,
                  "unit": "kL a year", "rate": f["water_supply"], "rate_unit": "kg per kL",
                  "kg": fp["water"]})
    return lines


def linked_question(action_id: str, quiz: list, answers: list) -> dict | None:
    """
    The answered quiz question that prepares the user for this action, if any:
    {id, text, correct, explanation}. Used for the "From your quiz" line on a plan card.
    """
    for rec_, ans in zip(quiz, answers):
        q = shown_question(rec_)
        if action_id in (q.get("linked_actions") or []):
            return {"id": q["id"], "text": q["text"], "correct": ans["correct"],
                    "explanation": q["explanation"]}
    return None
