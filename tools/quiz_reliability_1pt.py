"""
Quiz reliability with ONE question per topic (the app's short 5-question quiz)
=============================================================================

DESCRIPTIVE ONLY. The paper's simulation used 3 questions per topic; the app
now asks 1 per topic by default (app/logic.py QUIZ_PER_TOPIC). This script
measures how well a 1-question-per-topic score tracks hidden true knowledge,
in exactly the same way as results/quiz_reliability.json:

  * same population (datagen, seed 42, 2,000 households),
  * same answer model (slope a, difficulty b, noise sigma from greenloop/quiz.py),
  * same Laplace-smoothed score (quiz.score_quiz) and Pearson r (quiz.correlation_report).

Only the question PICKER differs: one question per topic, any difficulty, at
random (the app additionally prefers questions linked to the household's
actions; the simulation has no such preference, as in the paper).

SELF-CHECK: the same loop run with quiz.py's own 3-per-topic picker must
reproduce the existing main_3_per_topic r values exactly; otherwise the
script stops without writing anything.

Writes a NEW file results/quiz_reliability_1pt.json. It never touches
results/quiz_reliability.json or anything else in results/.

    python tools/quiz_reliability_1pt.py --seed 42
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from greenloop import quiz as Q                                  # noqa: E402
from greenloop.datagen import generate_population               # noqa: E402

OUT = ROOT / "results" / "quiz_reliability_1pt.json"


def pick_one_per_topic(bank: list, rng: np.random.Generator) -> list:
    """One question per topic, any difficulty, chosen at random (topic order as in TOPICS)."""
    chosen = []
    for topic in Q.TOPICS:
        options = [q for q in bank if q["topic"] == topic]       # the topic's 6 questions
        chosen.append(options[int(rng.integers(len(options)))])
    return chosen


def simulate(pop: pd.DataFrame, bank: list, picker, seed: int,
             a: float = Q.A_SLOPE, b: float = Q.B_DIFF, sigma: float = Q.SIGMA) -> pd.DataFrame:
    """
    The same loop as quiz.simulate_quiz_scores, with the question picker passed
    in. Random numbers are drawn in the same order, so with quiz.py's own
    picker it gives exactly the same scores (checked in main()).
    """
    rng = np.random.default_rng(seed)
    rows = []
    for _, user in pop.iterrows():
        quiz = [Q.present_question(q, rng) for q in picker(bank, rng)]   # selected AND shuffled
        answers = []
        for q in quiz:
            k = user[f"true_knowledge_{q['topic']}"]
            logit = a * (k - Q.K_CENTRE) - b * Q.DIFFICULTY_VALUE[q["difficulty"]] + rng.normal(0, sigma)
            if rng.random() < Q._sigmoid(logit):
                answers.append(q["answer_index"])
            else:                                       # a wrong answer: one of the other 3 options
                wrong = [i for i in range(4) if i != q["answer_index"]]
                answers.append(wrong[int(rng.integers(3))])
        scores = Q.score_quiz(quiz, answers)
        rows.append({"user_id": user["user_id"], **{f"quiz_{t}": scores[t] for t in Q.TOPICS}})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    bank = Q.load_bank()
    pop = generate_population(args.n, args.seed)

    # Self-check against the existing file (read only).
    existing = json.loads((ROOT / "results" / "quiz_reliability.json").read_text(encoding="utf-8"))
    three = Q.correlation_report(pop, simulate(pop, bank, lambda bk, r: Q.select_questions(bk, r, 3), args.seed))
    if three != existing["main_3_per_topic"]["pearson_r"]:
        sys.exit(f"Self-check failed: {three} != {existing['main_3_per_topic']['pearson_r']}")
    print("self-check OK: 3-per-topic r reproduced exactly")

    out = {"seed": args.seed, "n_users": args.n,
           "coefficients": {"a": Q.A_SLOPE, "b": Q.B_DIFF, "sigma": Q.SIGMA, "k_centre": Q.K_CENTRE},
           "note": "Descriptive only. The app asks 1 question per topic by default; the paper's "
                   "simulation used 3. Score levels with 1 question: 1/3 or 2/3 (Laplace smoothing).",
           "self_check_3_per_topic_reproduced": True}
    runs = {"one_per_topic": dict(),
            # Same "no luck" reference as the existing file: answers fully set by knowledge.
            "no_luck_1_per_topic": dict(a=1000.0, b=125.0, sigma=0.0)}
    for name, kw in runs.items():
        sc = simulate(pop, bank, pick_one_per_topic, args.seed, **kw)
        out[name] = {"pearson_r": Q.correlation_report(pop, sc),
                     "mean_score": {t: round(float(sc[f"quiz_{t}"].mean()), 3) for t in Q.TOPICS},
                     "settings": {"per_topic": 1, **kw}}
        print(f"{name:24s} r = {out[name]['pearson_r']}")
    out["for_comparison_3_per_topic"] = existing["main_3_per_topic"]["pearson_r"]   # copied, unchanged
    if OUT.exists():
        print(f"(overwriting {OUT.name}, which this script made earlier)")
    json.dump(out, open(OUT, "w"), indent=2)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
