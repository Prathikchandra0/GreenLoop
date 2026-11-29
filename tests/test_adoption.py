"""Tests for the adoption model (SPEC §6, §11): no leakage, user split, behavioural model."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop import adoption as ad                       # noqa: E402
from greenloop.actions import co2_actions, load_actions     # noqa: E402
from greenloop.datagen import generate_population           # noqa: E402
from greenloop.footprint import load_factors                # noqa: E402
from greenloop.quiz import load_bank, simulate_quiz_scores  # noqa: E402


@pytest.fixture(scope="module")
def pairs():
    pop = generate_population(400, seed=42)
    quiz = simulate_quiz_scores(pop, load_bank(), seed=42)
    params, actions = load_actions()
    return ad.build_pairs(pop, quiz, actions, load_factors(), params)


def test_only_co2_actions_and_eligible_pairs(pairs):
    params, actions = load_actions()
    assert set(pairs["action_id"]) <= {a["id"] for a in co2_actions(actions)}
    assert not set(pairs["action_id"]) & {"W3", "W4", "C3", "C4", "C5"}
    # Example eligibility check: rooftop solar only for independent houses.
    assert (pairs.loc[pairs.action_id == "E3", "dwelling_type"] == "independent").all()


def test_feature_matrix_has_no_hidden_traits(pairs):
    X = ad.feature_matrix(pairs)
    hidden = {"latent_true_knowledge", "latent_env_attitude", "latent_social_connectivity",
              "env_attitude", "social_connectivity", "monthly_income"}
    assert not hidden & set(X.columns)
    assert not any("true_knowledge" in c for c in X.columns)
    assert "quiz_score" in X.columns                        # the observed proxy IS used


def test_user_split_disjoint_and_complete(pairs):
    s = ad.user_split(pairs["user_id"], seed=42)
    assert not (s["train"] & s["val"]) and not (s["train"] & s["test"]) and not (s["val"] & s["test"])
    assert s["train"] | s["val"] | s["test"] == set(pairs["user_id"])
    n = len(set(pairs["user_id"]))
    assert abs(len(s["train"]) / n - 0.70) < 0.01 and abs(len(s["test"]) / n - 0.15) < 0.01
    # Same seed -> same split.
    assert ad.user_split(pairs["user_id"], seed=42) == s


def test_behavioural_logit_matches_hand_calculation():
    row = pd.DataFrame([{"cost_inr": 1500, "monthly_income": 50_000, "effort": 1, "visibility": 1,
                         "latent_true_knowledge": 0.6, "latent_env_attitude": 0.5,
                         "latent_social_connectivity": 0.4}])
    b = ad.BETAS
    expected = (b["b0"] - b["b1"] * 1500 / 150_000 - b["b2"] * 0.2 + b["b3"] * 0.6
                + b["b4"] * 0.5 + b["b5"] * 0.4 * 0.2)
    assert ad.behavioural_logit(row)[0] == pytest.approx(expected)


def test_only_b0_differs_from_spec():
    spec = {"b1": 2.5, "b2": 1.8, "b3": 1.5, "b4": 1.2, "b5": 0.8}
    assert {k: ad.BETAS[k] for k in spec} == spec
    assert ad.NOISE_SD == 0.6 and ad.SPEC_BETA0 == -0.5


def test_labels_reproducible_and_rate_in_target(pairs):
    _, y1 = ad.draw_adoption(pairs, np.random.default_rng([42, 5]))
    _, y2 = ad.draw_adoption(pairs, np.random.default_rng([42, 5]))
    assert (y1 == y2).all()
    lo, hi = ad.TARGET_RATE
    assert lo <= y1.mean() <= hi


def test_calibrators_keep_probabilities_valid():
    rng = np.random.default_rng(0)
    p = rng.random(500); y = (rng.random(500) < p).astype(int)
    for m in ["none", "platt", "isotonic"]:
        q = ad.Calibrator(m).fit(p, y).transform(p)
        assert ((q >= 0) & (q <= 1)).all() and not np.isnan(q).any()
