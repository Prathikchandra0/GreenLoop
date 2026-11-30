"""Tests for Module 3 — the recommender (SPEC §7, Addendum A). Written before exp2 was run."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop import recommender as rec   # noqa: E402

BIG = {d: 1e9 for d in ["electricity", "transport", "diet", "waste", "water"]}   # no domain cap


def cands(rows):
    cols = ["action_id", "domain", "saving_kg", "cost_inr", "effort", "p_adopt", "quiz_score", "topic"]
    return pd.DataFrame(rows, columns=cols)


def test_g_dampens_but_never_zeroes():
    assert rec.g(0.0) == pytest.approx(0.3)
    assert rec.g(1.0) == pytest.approx(1.0)
    assert rec.g(0.5) == pytest.approx(0.65)


def test_illustrative_example_orders_as_in_claude_md():
    # CLAUDE.md §2 illustrative numbers: solar / public transport / LED.
    c = cands([["SOLAR", "electricity", 1200, 0, 1, 0.05, 0.8, "energy"],
               ["PT", "transport", 150, 0, 1, 0.40, 0.3, "transport"],
               ["LED", "electricity", 180, 0, 1, 0.85, 0.8, "energy"]])
    assert rec.select(c, BIG, "max_saving", {}, k=1) == ["SOLAR"]
    assert rec.select(c, BIG, "greenloop", {}, k=1) == ["LED"]
    # greenloop scores: LED 180*.85*.86 = 131.6 > SOLAR 51.6 > PT 30.6
    assert rec.select(c, BIG, "greenloop", {}, k=3) == ["LED", "SOLAR", "PT"]


def test_cost_effective_key():
    c = cands([["A", "water", 100, 999, 1, .5, .5, "water"],
               ["B", "water", 10, 0, 1, .5, .5, "water"]])
    assert rec.select(c, BIG, "cost_effective", {}, k=1) == ["B"]       # 10/1 > 100/1000


def test_budget_effort_and_k_limits_skip_not_stop():
    c = cands([["EXP", "energy_x", 900, 20_000, 1, .5, .5, "energy"],    # over budget -> skipped
               ["HARD", "energy_x", 800, 0, 12, .5, .5, "energy"],       # effort 12 fits alone
               ["EASY1", "energy_x", 700, 0, 1, .5, .5, "energy"],
               ["EASY2", "energy_x", 600, 0, 1, .5, .5, "energy"]])
    fp = {"energy_x": 1e9}
    got = rec.select(c, fp, "max_saving", {}, budget=10_000, effort_cap=12, k=5)
    assert "EXP" not in got                      # never affordable
    assert got == ["HARD"]                       # after HARD the effort cap is full
    got2 = rec.select(c, fp, "max_saving", {}, budget=10_000, effort_cap=3, k=5)
    assert got2 == ["EASY1", "EASY2"]            # HARD skipped, the walk continues
    c6 = cands([[f"X{i}", "energy_x", 100 - i, 0, 1, .5, .5, "energy"] for i in range(8)])
    assert len(rec.select(c6, fp, "max_saving", {}, k=5)) == 5


def test_excludes_rule():
    c = cands([["W1", "waste", 186, 0, 3, .5, .5, "waste"],
               ["W5", "waste", 186, 0, 3, .5, .5, "waste"],
               ["W2", "waste", 68, 0, 2, .5, .5, "waste"]])
    got = rec.select(c, BIG, "max_saving", {"W1": ["W5"], "W5": ["W1"]})
    assert got == ["W1", "W2"]


def test_domain_cap_in_selection_and_totals():
    c = cands([["T1", "transport", 150, 0, 1, .5, .5, "transport"],
               ["T7", "transport", 100, 0, 1, .5, .5, "transport"],
               ["E1", "electricity", 50, 0, 1, .5, .5, "energy"]])
    fp = {"transport": 150.0, "electricity": 1000.0}
    got = rec.select(c, fp, "max_saving", {})
    assert got == ["T1", "E1"]                   # transport already full after T1
    total = rec.capped_total({"T1": 150, "T7": 100, "E1": 50},
                             {"T1": "transport", "T7": "transport", "E1": "electricity"}, fp)
    assert total == pytest.approx(150 + 50)      # transport capped at its footprint


def test_random_strategy_is_reproducible():
    c = cands([[f"X{i}", "water", 10, 0, 1, .5, .5, "water"] for i in range(10)])
    a = rec.select(c, BIG, "random", {}, np.random.default_rng(1))
    b = rec.select(c, BIG, "random", {}, np.random.default_rng(1))
    assert a == b and len(a) == 5


def test_explanation_mentions_all_three_terms():
    row = pd.Series({"saving_kg": 180, "p_adopt": 0.85, "quiz_score": 0.8, "topic": "energy"})
    text = rec.explain(row)
    assert "180 kg" in text and "85%" in text and "80%" in text


def test_ablation_and_oracle_keys():
    # Written before exp3/exp2b were run. Each variant drops one term of the score.
    c = cands([["A", "water", 100, 0, 1, 0.2, 0.0, "water"],
               ["B", "water", 50, 0, 1, 0.6, 1.0, "water"]])
    c["p_true"] = [0.9, 0.1]
    assert list(rec.strategy_key(c, "saving_x_padopt")) == pytest.approx([20.0, 30.0])
    assert list(rec.strategy_key(c, "saving_x_gk")) == pytest.approx([30.0, 50.0])
    assert list(rec.strategy_key(c, "greenloop")) == pytest.approx([6.0, 30.0])
    assert list(rec.strategy_key(c, "greenloop_true_p")) == pytest.approx([27.0, 5.0])
    with pytest.raises(ValueError):
        rec.strategy_key(c, "no_such_strategy")
