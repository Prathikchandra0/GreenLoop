"""
Experiment 6 — a real worked example for the paper and viva  (stage 12)
======================================================================

Replaces the ILLUSTRATIVE CLAUDE.md §2 example with one household run through
the exact pipeline the app and the experiments use (footprint, action savings,
P_adopt from the model trained on the full simulated data, GreenLoop score,
greedy selection), at both budgets, plus the max-saving plan for comparison.

The household is the "independent demo house" used in the stage-10 review;
quiz scores are fixed at 0.6 in every topic so the example is easy to follow.

Output: results/worked_example.json
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import logic                                   # noqa: E402
from greenloop.adoption import train_full_model         # noqa: E402

HOUSEHOLD_FORM = {
    "household_size": "4", "income_band": "50-100k", "dwelling_type": "independent", "ward_id": "0",
    "electricity_kwh_month": "350", "has_ac": "yes", "ac_hours_day": "6", "lighting_type": "all_led",
    "primary_mode": "car_petrol", "km_month": "800", "secondary_mode": "none", "secondary_km_month": "0",
    "diet_type": "mixed", "segregates_waste": "no", "composts": "no",
    # 0.5 kg waste and 135 L water: the inputs of the stage-2 test household,
    # matching the example recorded in SPEC §12 (cap-rule limitation).
    "waste_kg_person_day": "0.5", "water_lpcd": "135",
}
QUIZ_SCORE = 0.6


def main():
    household, errors = logic.validate_profile(HOUSEHOLD_FORM)
    assert not errors, errors
    model = train_full_model(seed=42)                    # same as the app's saved model
    scores = {t: QUIZ_SCORE for t in logic.TOPICS}
    out = {"household": {k: HOUSEHOLD_FORM[k] for k in HOUSEHOLD_FORM},
           "quiz_score_all_topics": QUIZ_SCORE, "plans": {}}
    for name, budget in [("budget_10000", 10_000), ("no_budget", math.inf)]:
        res = logic.build_plan(household, scores, model, budget)
        out["footprint_kg"] = {k: round(v, 2) for k, v in res["footprint"].items()}
        out["plans"][name] = {
            "greenloop": [{"id": a["id"], "name": a["name"], "saving_kg": round(a["saving_kg"], 1),
                           "p_adopt": round(a["p_adopt"], 3), "readiness": round(a["readiness"], 2),
                           "score": round(a["score"], 1), "cost_inr": a["cost_inr"]} for a in res["plan"]],
            "greenloop_paper_kg": round(res["compare"]["greenloop"]["paper_kg"], 1),
            "greenloop_expected_kg": round(res["compare"]["greenloop"]["expected_kg"], 1),
            "max_saving_ids": res["compare"]["max_saving"]["ids"],
            "max_saving_paper_kg": round(res["compare"]["max_saving"]["paper_kg"], 1),
            "max_saving_expected_kg": round(res["compare"]["max_saving"]["expected_kg"], 1),
        }
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "worked_example.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out["plans"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
