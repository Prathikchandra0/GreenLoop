"""
footprint.py must give EXACTLY the same numbers as the temporary formula that
exp0 used during stage 1 (user requirement, stage 2 note 2).

`_frozen_stage1_footprint` below is a verbatim copy of exp0's `_stage1_footprint`
as it was at the end of stage 1 (2026-11-29). It is kept here, unchanged, as a
reference so that the stage-1 validation results stay valid after exp0 switched
to footprint.py. Do not edit it; if footprint.py changes on purpose, this test
should fail and the change must be reported.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop.datagen import generate_population                      # noqa: E402
from greenloop.footprint import (DOMAINS, compute_footprint,            # noqa: E402
                                 compute_footprints, load_factors)


def _frozen_stage1_footprint(df: pd.DataFrame, f: dict) -> pd.DataFrame:
    # ---- verbatim copy of exp0._stage1_footprint (stage 1, 2026-11-29) ----
    out = pd.DataFrame(index=df.index)
    out["electricity"] = df["electricity_kwh_month"] * 12 * f["grid_india"]
    prim = df["primary_mode"].map(f) * df["km_month"]
    sec = df["secondary_mode"].map(f).fillna(0.0) * df["secondary_km_month"]
    out["transport"] = (prim + sec) * 12
    out["diet"] = df["diet_type"].map(f) * df["household_size"]
    org, rec = f["msw_organic_share"], f["msw_recyclable_share"]
    rest = 1.0 - org - rec
    org_f = np.where(df["composts"], f["waste_composted"], f["waste_landfill"])
    rec_f = np.where(df["segregates_waste"], f["waste_recycled"], f["waste_landfill"])
    eff = org * org_f + rec * rec_f + rest * f["waste_landfill"]
    out["waste"] = df["waste_kg_day"] * 365 * eff
    out["water"] = df["water_kl_month"] * 12 * f["water_supply"]
    out["total"] = out[DOMAINS].sum(axis=1)
    return out


@pytest.fixture(scope="module")
def data():
    f = load_factors()
    pop = generate_population(2000, seed=42)
    return pop, f


def test_matches_stage1_formula_exactly(data):
    pop, f = data
    # check_exact=True: every one of the 2000 x 6 numbers must be bit-identical.
    pd.testing.assert_frame_equal(compute_footprints(pop, f),
                                  _frozen_stage1_footprint(pop, f),
                                  check_exact=True)


@pytest.mark.parametrize("seed", [1, 7, 2025])
def test_matches_stage1_formula_other_seeds(data, seed):
    _, f = data
    pop = generate_population(500, seed=seed)
    pd.testing.assert_frame_equal(compute_footprints(pop, f),
                                  _frozen_stage1_footprint(pop, f), check_exact=True)


def test_single_household_matches_table(data):
    # compute_footprint (one row) must agree with compute_footprints (whole table).
    pop, f = data
    table = compute_footprints(pop, f)
    for i in [0, 17, 999, 1999]:
        one = compute_footprint(pop.iloc[i], f)
        for k in DOMAINS + ["total"]:
            assert one[k] == pytest.approx(table.loc[i, k], rel=0, abs=1e-9)


def test_unknown_mode_raises(data):
    pop, f = data
    bad = pop.head(3).copy()
    bad.loc[0, "primary_mode"] = "hovercraft"
    with pytest.raises(ValueError):
        compute_footprints(bad, f)


def test_misspelled_secondary_mode_raises(data):
    # Only "none" may mean "no secondary mode"; a typo must not count as zero.
    pop, f = data
    bad = pop.head(3).copy()
    bad.loc[0, "secondary_mode"] = "buss"
    bad.loc[0, "secondary_km_month"] = 50.0
    with pytest.raises(ValueError, match="secondary_mode"):
        compute_footprints(bad, f)
