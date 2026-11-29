"""Tests for the synthetic population generator (SPEC §2, §11)."""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop.datagen import LATENT_COLUMNS, WARD_ARCHETYPE, generate_population  # noqa: E402


def test_same_seed_gives_identical_output():
    # Reproducibility rule (CLAUDE.md §3.5): same seed -> identical numbers.
    pd.testing.assert_frame_equal(generate_population(500, seed=42),
                                  generate_population(500, seed=42))


def test_different_seed_gives_different_output():
    a, b = generate_population(500, seed=42), generate_population(500, seed=43)
    assert not a.equals(b)


def test_ranges_and_rules():
    df = generate_population(2000, seed=42)
    assert df["user_id"].tolist() == list(range(2000))
    assert df["ward_id"].between(0, 11).all()
    assert df["household_size"].between(1, 8).all()
    assert df["monthly_income"].between(12_000, 400_000).all()
    # Waste is generated per person, household total = per person x size.
    assert df["waste_kg_person_day"].between(0.20, 0.65).all()
    assert (df["waste_kg_day"] - df["waste_kg_person_day"] * df["household_size"]).abs().max() < 1e-2
    # 1 + Poisson(2.2): ~11% single-person homes, mean ~3.2.
    assert 0.07 < (df["household_size"] == 1).mean() < 0.15
    assert 3.0 < df["household_size"].mean() < 3.4
    # No AC -> zero AC hours.
    assert (df.loc[~df["has_ac"], "ac_hours_day"] == 0).all()
    # Composting requires an independent dwelling.
    assert (df.loc[df["composts"], "dwelling_type"] == "independent").all()
    # Secondary mode is never the same as primary.
    assert (df["secondary_mode"] != df["primary_mode"]).all()
    # Latent traits are probabilities in [0, 1].
    for c in LATENT_COLUMNS:
        assert df[c].between(0, 1).all(), c


def test_four_archetypes_three_wards_each():
    counts = pd.Series(WARD_ARCHETYPE).value_counts()
    assert len(counts) == 4 and (counts == 3).all()
