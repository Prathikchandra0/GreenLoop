"""Tests for Module 2 — quiz bank, selection, scoring and simulation (SPEC §4, §11)."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop.datagen import LATENT_COLUMNS, generate_population      # noqa: E402
from greenloop.quiz import (QUESTIONS_PER_TOPIC, TOPICS, build_quiz, load_bank,  # noqa: E402
                            present_question, score_quiz, select_questions,
                            simulate_quiz_scores, smoothed_score, validate_bank)


@pytest.fixture(scope="module")
def bank():
    return load_bank()


def test_bank_has_30_questions_6_per_topic_2_per_level(bank):
    assert len(bank) == 30
    for t in TOPICS:
        tq = [q for q in bank if q["topic"] == t]
        assert len(tq) == 6
        assert Counter(q["difficulty"] for q in tq) == {"easy": 2, "medium": 2, "hard": 2}
        # User rule: >= 3 practical questions per topic, each linked to an action.
        assert sum(q["kind"] == "practical" and len(q["linked_actions"]) > 0 for q in tq) >= 3


def test_every_question_has_a_source_and_explanation(bank):
    for q in bank:
        assert q["source"].strip() and q["explanation"].strip(), q["id"]


def test_validator_catches_a_bad_bank(bank):
    broken = [dict(q) for q in bank]
    broken[0]["answer_index"] = 7
    with pytest.raises(ValueError):
        validate_bank(broken)


def test_answer_positions_are_balanced(bank):
    # Stored correct answers are spread over A-D (7-8 each), not bunched on B.
    counts = Counter(q["answer_index"] for q in bank)
    assert all(7 <= counts[i] <= 8 for i in range(4)), counts


def test_laplace_smoothing_values():
    # The four possible scores with 3 questions per topic.
    assert QUESTIONS_PER_TOPIC == 3
    assert smoothed_score(0, 3) == 0.2
    assert smoothed_score(1, 3) == 0.4
    assert smoothed_score(2, 3) == 0.6
    assert smoothed_score(3, 3) == 0.8
    assert smoothed_score(0, 0) == 0.5          # no evidence -> neutral


def test_selection_is_balanced(bank):
    rng = np.random.default_rng(0)
    for _ in range(50):
        quiz = select_questions(bank, rng)                        # default: 3 per topic
        assert len(quiz) == 15
        assert len({q["id"] for q in quiz}) == 15                 # no repeats
        for t in TOPICS:
            levels = sorted(q["difficulty"] for q in quiz if q["topic"] == t)
            assert levels == ["easy", "hard", "medium"]           # one of each
        assert Counter(q["difficulty"] for q in quiz) == {"easy": 5, "medium": 5, "hard": 5}


def test_two_per_topic_reference_selection_still_balanced(bank):
    # Kept only for the reliability comparison in the paper.
    quiz = select_questions(bank, np.random.default_rng(3), per_topic=2)
    assert len(quiz) == 10
    assert sorted(Counter(q["difficulty"] for q in quiz).values()) == [3, 3, 4]


def test_shuffled_question_is_still_scored_correctly(bank):
    rng = np.random.default_rng(7)
    for q in bank:
        for _ in range(5):
            shown = present_question(q, rng)
            # Same four options, and the new answer_index points at the same correct text.
            assert sorted(shown["options"]) == sorted(q["options"])
            assert shown["options"][shown["answer_index"]] == q["options"][q["answer_index"]]
    # End to end: answering the correct TEXT of every shown question scores full marks.
    quiz = build_quiz(bank, np.random.default_rng(8))
    by_id = {q["id"]: q for q in bank}
    answers = [s["options"].index(by_id[s["id"]]["options"][by_id[s["id"]]["answer_index"]])
               for s in quiz]
    assert set(score_quiz(quiz, answers).values()) == {0.8}


def test_shuffle_is_reproducible_and_actually_shuffles(bank):
    a = build_quiz(bank, np.random.default_rng(42))
    b = build_quiz(bank, np.random.default_rng(42))
    assert [q["options"] for q in a] == [q["options"] for q in b]       # same seed, same order
    c = build_quiz(bank, np.random.default_rng(43))
    assert [q["options"] for q in a] != [q["options"] for q in c]       # different seed differs
    # Over many users the correct answer lands in every position.
    rng = np.random.default_rng(0)
    pos = Counter(present_question(bank[0], rng)["answer_index"] for _ in range(400))
    assert set(pos) == {0, 1, 2, 3}


def test_scoring_all_right_and_all_wrong(bank):
    quiz = build_quiz(bank, np.random.default_rng(1))
    right = [q["answer_index"] for q in quiz]
    wrong = [(q["answer_index"] + 1) % 4 for q in quiz]
    assert set(score_quiz(quiz, right).values()) == {0.8}
    assert set(score_quiz(quiz, wrong).values()) == {0.2}


def test_simulation_is_reproducible_and_hides_latent_traits(bank):
    pop = generate_population(200, seed=42)
    a = simulate_quiz_scores(pop, bank, seed=42)
    b = simulate_quiz_scores(pop, bank, seed=42)
    pd.testing.assert_frame_equal(a, b)
    # The model-facing table must not contain any hidden trait.
    assert not set(LATENT_COLUMNS) & set(a.columns)
    assert set(a.columns) == {"user_id"} | {f"quiz_{t}" for t in TOPICS}
