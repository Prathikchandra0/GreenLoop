"""
GreenLoop — Module 2: knowledge quiz  (SPEC §4)
===============================================

WHAT IT DOES
    1. Loads and checks the 30-question bank in config/quiz.yaml.
    2. Picks a 10-question quiz: 2 per topic, difficulty-balanced.
    3. Scores answers into a knowledge score per topic, with Laplace smoothing.
    4. (Experiments only) simulates how a synthetic user would answer, from
       their hidden "true" knowledge, so we can measure how well the quiz
       score tracks true knowledge.

THE SCORE
    knowledge_score[topic] = (correct + 1) / (attempted + 2)      <- Laplace smoothing

    WHY SMOOTH? With only 2 questions per topic a raw score can only be 0, 0.5
    or 1. A raw 0 would tell the recommender "knows nothing" after just two
    questions, and a raw 1 "knows everything". Smoothing pulls scores towards
    0.5 when there is little evidence: 0/2 -> 0.25, 1/2 -> 0.5, 2/2 -> 0.75.
    (It is the same as imagining one extra right and one extra wrong answer.)

SIMULATED ANSWERS (experiments only — real users answer for themselves)
    P(correct) = sigmoid( a * (true_knowledge - 0.5) - b * difficulty + noise )
        difficulty: easy = -1, medium = 0, hard = +1
        noise ~ Normal(0, sigma), drawn fresh for every answer
    SPEC §4 writes sigmoid(a·k − b·difficulty + ε). We centre k at 0.5 so that
    a user of average knowledge has about a 50% chance on a medium question;
    without centring almost everyone would get almost everything right.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BANK = ROOT / "config" / "quiz.yaml"

TOPICS = ["energy", "transport", "waste", "water", "consumption"]
DIFFICULTIES = ["easy", "medium", "hard"]
DIFFICULTY_VALUE = {"easy": -1.0, "medium": 0.0, "hard": 1.0}
QUESTIONS_PER_TOPIC = 2            # SPEC §4: 10 questions = 2 per topic

# Action ids in the SPEC §5 catalogue. actions.yaml is built at stage 4; until
# then the bank is checked against this list.
CATALOGUE_ACTION_IDS = ({f"E{i}" for i in range(1, 8)} | {f"T{i}" for i in range(1, 8)}
                        | {f"W{i}" for i in range(1, 6)} | {f"A{i}" for i in range(1, 5)}
                        | {f"C{i}" for i in range(1, 6)})

# Simulation coefficients (see module docstring). Chosen to be ordinary, not
# tuned to hit a target correlation:
#   A_SLOPE = 8  -> moving from the 10th to the 90th percentile of true knowledge
#                   (about 0.25 -> 0.65) moves P(correct, medium) from ~12% to ~77%.
#                   In item-response-theory terms that is a discrimination of ~1.4
#                   per standard deviation of ability — a typical, not extreme, value.
#   B_DIFF  = 1  -> easy vs hard differ by 2 logits (e.g. 73% vs 27% for an average user).
#   SIGMA   = 0.5 -> answer-to-answer luck (guessing, misreading).
A_SLOPE = 8.0
B_DIFF = 1.0
SIGMA = 0.5
K_CENTRE = 0.5


# ---------------------------------------------------------------------------
# Bank loading and validation
# ---------------------------------------------------------------------------

def load_bank(path=DEFAULT_BANK) -> list[dict]:
    """Read quiz.yaml and check every rule; raise ValueError on any problem."""
    bank = yaml.safe_load(open(path, encoding="utf-8"))["questions"]
    validate_bank(bank)
    return bank


def validate_bank(bank: list[dict]) -> None:
    """The rules a reviewer (or examiner) would check by hand."""
    problems = []
    ids = [q["id"] for q in bank]
    if len(set(ids)) != len(ids):
        problems.append("duplicate question ids")
    for q in bank:
        for field in ["id", "topic", "difficulty", "kind", "linked_actions", "text",
                      "options", "answer_index", "explanation", "source"]:
            if field not in q:
                problems.append(f"{q.get('id')}: missing field {field}")
        if q.get("topic") not in TOPICS:
            problems.append(f"{q['id']}: unknown topic {q.get('topic')}")
        if q.get("difficulty") not in DIFFICULTIES:
            problems.append(f"{q['id']}: unknown difficulty {q.get('difficulty')}")
        if len(q.get("options", [])) != 4:
            problems.append(f"{q['id']}: needs exactly 4 options")
        if not 0 <= q.get("answer_index", -1) < 4:
            problems.append(f"{q['id']}: answer_index out of range")
        if len(set(q.get("options", []))) != len(q.get("options", [])):
            problems.append(f"{q['id']}: duplicate options")
        bad = set(q.get("linked_actions", [])) - CATALOGUE_ACTION_IDS
        if bad:
            problems.append(f"{q['id']}: unknown action ids {sorted(bad)}")
        if q.get("kind") == "practical" and not q.get("linked_actions"):
            problems.append(f"{q['id']}: practical question with no linked action")
    for t in TOPICS:
        tq = [q for q in bank if q["topic"] == t]
        if len(tq) != 6:
            problems.append(f"{t}: has {len(tq)} questions, needs 6")
        for d in DIFFICULTIES:
            n = sum(q["difficulty"] == d for q in tq)
            if n != 2:
                problems.append(f"{t}: has {n} {d} questions, needs 2")
        n_practical = sum(q["kind"] == "practical" for q in tq)
        if n_practical < 3:
            problems.append(f"{t}: only {n_practical} practical questions, needs >= 3")
    if problems:
        raise ValueError("quiz bank problems:\n  " + "\n  ".join(problems))


# ---------------------------------------------------------------------------
# Building a quiz
# ---------------------------------------------------------------------------

def select_questions(bank: list[dict], rng: np.random.Generator,
                     per_topic: int = QUESTIONS_PER_TOPIC) -> list[dict]:
    """
    Pick `per_topic` questions for every topic, each of a DIFFERENT difficulty.

    Difficulty balance across the whole quiz: each topic leaves out one
    difficulty level, and the left-out level rotates from topic to topic
    (starting at a random level). With 5 topics that gives a 3/3/4 split of
    easy/medium/hard questions — as even as 10 questions allow.
    Within a chosen level, which of the 2 questions is used is random.
    """
    start = int(rng.integers(len(DIFFICULTIES)))       # random starting point for the rotation
    chosen = []
    for i, topic in enumerate(TOPICS):
        if per_topic == 2:
            skip = DIFFICULTIES[(start + i) % 3]          # the level this topic leaves out
            levels = [d for d in DIFFICULTIES if d != skip]
        else:                                             # 3 per topic -> one of each level
            levels = DIFFICULTIES[:per_topic]
        for d in levels:
            options = [q for q in bank if q["topic"] == topic and q["difficulty"] == d]
            chosen.append(options[int(rng.integers(len(options)))])
    return chosen


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def smoothed_score(correct: int, attempted: int) -> float:
    """Laplace-smoothed fraction correct: (correct + 1) / (attempted + 2)."""
    return (correct + 1) / (attempted + 2)


def score_quiz(questions: list[dict], answers: list[int]) -> dict:
    """
    questions : the quiz as returned by select_questions
    answers   : the option index the user chose for each question (same order)
    Returns {topic: smoothed score in (0, 1)} for all 5 topics.
    A topic with no questions gets 0.5 (= smoothed 0/0, "no evidence").
    """
    if len(questions) != len(answers):
        raise ValueError("one answer is needed for every question")
    correct = {t: 0 for t in TOPICS}
    attempted = {t: 0 for t in TOPICS}
    for q, a in zip(questions, answers):
        attempted[q["topic"]] += 1
        correct[q["topic"]] += int(a == q["answer_index"])
    return {t: smoothed_score(correct[t], attempted[t]) for t in TOPICS}


# ---------------------------------------------------------------------------
# Simulation (experiments only)
# ---------------------------------------------------------------------------

def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def simulate_quiz_scores(pop: pd.DataFrame, bank: list[dict], seed: int = 42,
                         a: float = A_SLOPE, b: float = B_DIFF, sigma: float = SIGMA,
                         per_topic: int = QUESTIONS_PER_TOPIC) -> pd.DataFrame:
    """
    Every synthetic user sits their own randomly drawn quiz and answers it
    using their hidden true_knowledge_<topic>. Returns one row per user with
    columns quiz_<topic> (smoothed observed score) — the ONLY knowledge
    information later models are allowed to see.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for _, user in pop.iterrows():
        quiz = select_questions(bank, rng, per_topic)
        answers = []
        for q in quiz:
            k = user[f"true_knowledge_{q['topic']}"]
            logit = a * (k - K_CENTRE) - b * DIFFICULTY_VALUE[q["difficulty"]] \
                + rng.normal(0, sigma)
            right = rng.random() < _sigmoid(logit)
            # A wrong answer is recorded as any option other than the right one.
            answers.append(q["answer_index"] if right else (q["answer_index"] + 1) % 4)
        scores = score_quiz(quiz, answers)
        rows.append({"user_id": user["user_id"], **{f"quiz_{t}": scores[t] for t in TOPICS}})
    return pd.DataFrame(rows)


def correlation_report(pop: pd.DataFrame, scores: pd.DataFrame) -> dict:
    """Pearson r between observed quiz score and hidden true knowledge, per topic."""
    merged = pop.merge(scores, on="user_id")
    return {t: round(float(np.corrcoef(merged[f"quiz_{t}"],
                                       merged[f"true_knowledge_{t}"])[0, 1]), 3)
            for t in TOPICS}


def main():
    """Measure how well the quiz tracks true knowledge; write results/quiz_reliability.json."""
    import sys
    sys.path.insert(0, str(ROOT))
    from greenloop.datagen import generate_population

    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    bank = load_bank()
    pop = generate_population(args.n, args.seed)

    runs = {
        "main_2_per_topic": dict(per_topic=2),
        # Reference points, NOT used by the system:
        "ceiling_2_per_topic_no_noise": dict(per_topic=2, a=1000.0, sigma=0.0),
        "option_3_per_topic": dict(per_topic=3),
    }
    out = {"seed": args.seed, "n_users": args.n,
           "coefficients": {"a": A_SLOPE, "b": B_DIFF, "sigma": SIGMA, "k_centre": K_CENTRE},
           "target_r_from_spec": 0.75}
    for name, kw in runs.items():
        sc = simulate_quiz_scores(pop, bank, seed=args.seed, **kw)
        out[name] = {"pearson_r": correlation_report(pop, sc),
                     "mean_score": {t: round(float(sc[f"quiz_{t}"].mean()), 3) for t in TOPICS},
                     "settings": kw}
        print(f"{name:32s} r = {out[name]['pearson_r']}")
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "results" / "quiz_reliability.json", "w"), indent=2)


if __name__ == "__main__":
    main()
