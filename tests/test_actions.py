"""Tests for the action catalogue (SPEC §5): preconditions, caps, savings, awareness-only."""

import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop.actions import (DEFAULT_ACTIONS, action_saving, co2_actions,  # noqa: E402
                               domain_baseline, household_savings, is_eligible, load_actions)
from greenloop.datagen import generate_population                                # noqa: E402
from greenloop.footprint import compute_footprint, load_factors                  # noqa: E402

# Stage-2 test household + the fields the action table assumed (approved 2026-11-29).
TEST_HH = dict(household_size=4, electricity_kwh_month=250.0, primary_mode="two_wheeler_petrol",
               km_month=400.0, secondary_mode="none", secondary_km_month=0.0, diet_type="mixed",
               waste_kg_person_day=0.5, waste_kg_day=2.0, water_kl_month=16.2,
               dwelling_type="apartment", segregates_waste=False, composts=False,
               lighting_type="mixed", has_ac=True, ac_hours_day=4.0)
INDEP_HH = {**TEST_HH, "dwelling_type": "independent"}

# Expected savings, worked out by hand from actions.yaml + factors.yaml (kg CO2e/yr).
EXPECTED_TEST_HH = {
    "E1": 12 * 12 * 0.71,                            # 102.24
    "E2": 1.2 * 4 * 30 * 12 * 0.5 * 0.06 * 4 * 0.71,  # 147.23 (864 kWh AC/yr)
    "E4": 150 * 0.71,                                # 106.5
    "E5": 10 * 24 * 365 / 1000 * 0.71,               # 62.20
    "E7": 0.5 * 720 * (1.2 - 0.06) * 0.71,           # 291.38
    "T1": 0.4286 * 4800 * (0.045 - 0.025),           # 41.15
    "T3": 0.05 * 4800 * 0.045,                       # 10.80
    "T4": 4800 * (0.045 - 0.020),                    # 120.0
    "T5": 0.05 * 4800 * 0.045,                       # 10.80
    "T6": 0.03 * 4800 * 0.045,                       # 6.48
    "T7": 0.6 * 0.2 * 4800 * 0.045,                  # 25.92
    "W2": 730 * 0.17 * (0.60 - 0.05),                # 68.26
    "W5": 730 * 0.51 * (0.60 - 0.10),                # 186.15
    "A1": 21.6 * 365 / 1000 * 0.35,                  # 2.76
    "A2": 16.2 * 12 * 0.3 * 0.4 * 0.35,              # 8.16
    "A4": 4 * 3 * 2 * 365 / 1000 * 0.35,             # 3.07
    "C1": (883.3 - 839.5) / 7 * 4,                   # 25.03
    "C2": 883.3 * 4 * 0.0514 * 0.5,                  # 90.80
}
EXPECTED_INDEP_ONLY = {
    "E3": 2130.0,                                    # capped at the whole electricity footprint
    "E6": 4 * 25 * 20 * 0.001163 * 120 * 0.7 * 0.71,  # 138.72 (below the 15% cap of 450 kWh)
    "W1": 730 * 0.51 * (0.60 - 0.10),                # 186.15
    "A3": 100 * 0.8 * 0.8 * 0.35,                    # 22.40
}


@pytest.fixture(scope="module")
def cat():
    params, actions = load_actions()
    return params, actions, {a["id"]: a for a in actions}, load_factors()


# ---------------- catalogue structure ----------------

def test_28_actions_across_5_topics(cat):
    _, actions, _, _ = cat
    assert len(actions) == 28
    assert {a["topic"] for a in actions} == {"energy", "transport", "waste", "water", "consumption"}


def test_awareness_only_set_and_exclusion(cat):
    params, actions, by_id, f = cat
    aware = {a["id"] for a in actions if a["awareness_only"]}
    assert aware == {"W3", "W4", "C3", "C4", "C5"}
    assert len(co2_actions(actions)) == 23
    assert not aware & {a["id"] for a in co2_actions(actions)}
    for aid in aware:
        assert action_saving(TEST_HH, by_id[aid], f, params) is None
    assert not aware & set(household_savings(TEST_HH, actions, f, params))


def test_every_parameter_has_a_source():
    raw = yaml.safe_load(open(DEFAULT_ACTIONS, encoding="utf-8"))
    for name, entry in raw["parameters"].items():
        assert entry.get("source", "").strip(), name
    for a in raw["actions"]:
        assert a["cost_verify"] is True, a["id"]          # user rule: all costs "(verify)"


def test_config_files_have_no_duplicate_keys():
    # Plain YAML silently keeps the LAST of two duplicate keys, which can hide
    # an overwritten source or value. This loader refuses duplicates.
    class StrictLoader(yaml.SafeLoader):
        pass

    def no_duplicates(loader, node, deep=False):
        keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
        dup = {k for k in keys if keys.count(k) > 1}
        assert not dup, f"duplicate YAML keys {dup} near line {node.start_mark.line + 1}"
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, no_duplicates)
    for name in ["actions.yaml", "factors.yaml", "quiz.yaml"]:
        yaml.load(open(DEFAULT_ACTIONS.parent / name, encoding="utf-8"), Loader=StrictLoader)


def test_w1_w5_mutually_exclusive(cat):
    _, _, by_id, _ = cat
    assert "W5" in by_id["W1"]["excludes"] and "W1" in by_id["W5"]["excludes"]


# ---------------- test-household savings ----------------

def test_test_household_savings(cat):
    params, actions, _, f = cat
    got = household_savings(TEST_HH, actions, f, params)
    assert set(got) == set(EXPECTED_TEST_HH)            # exactly these are eligible
    for aid, expected in EXPECTED_TEST_HH.items():
        assert got[aid] == pytest.approx(expected, abs=0.01), aid


def test_independent_house_unlocks_roof_and_yard_actions(cat):
    params, actions, _, f = cat
    got = household_savings(INDEP_HH, actions, f, params)
    for aid, expected in EXPECTED_INDEP_ONLY.items():
        assert got[aid] == pytest.approx(expected, abs=0.01), aid


# ---------------- preconditions ----------------

@pytest.mark.parametrize("aid, change, allowed", [
    ("E1", {"lighting_type": "all_led"}, False),
    ("E2", {"has_ac": False, "ac_hours_day": 0.0}, False),
    ("E7", {"has_ac": False, "ac_hours_day": 0.0}, False),
    ("E3", {"dwelling_type": "apartment"}, False),
    ("E6", {"dwelling_type": "shared"}, False),
    ("W1", {"dwelling_type": "independent", "composts": True}, False),
    ("A3", {"dwelling_type": "apartment"}, False),
    ("T2", {"primary_mode": "two_wheeler_petrol"}, False),
    ("T2", {"primary_mode": "car_petrol"}, True),
    ("T1", {"primary_mode": "two_wheeler_electric"}, False),   # e-2W emits less than the bus
    ("T1", {"primary_mode": "bus"}, False),
    ("T1", {"primary_mode": "car_diesel"}, True),
    ("T3", {"primary_mode": "metro_rail"}, False),
    ("T5", {"primary_mode": "walk_cycle"}, False),
    ("T6", {"primary_mode": "auto_rickshaw_cng"}, False),
    ("T7", {"primary_mode": "walk_cycle"}, False),
    ("T7", {"primary_mode": "bus"}, True),
    ("T4", {"primary_mode": "car_petrol"}, False),
    ("T4", {"primary_mode": "car_petrol", "secondary_mode": "two_wheeler_petrol",
            "secondary_km_month": 100.0}, True),
    ("W2", {"segregates_waste": True}, False),
    ("W5", {"composts": True}, False),
    ("C1", {"diet_type": "vegetarian"}, False),
    ("C1", {"diet_type": "eggetarian"}, False),
    ("C1", {"diet_type": "non_veg_frequent"}, True),
])
def test_preconditions(cat, aid, change, allowed):
    _, _, by_id, f = cat
    assert is_eligible({**TEST_HH, **change}, by_id[aid], f) is allowed


# ---------------- caps ----------------

def test_saving_never_exceeds_domain_footprint_on_population(cat):
    params, actions, by_id, f = cat
    pop = generate_population(500, seed=42)
    for _, row in pop.iterrows():
        u = row.to_dict()
        fp = compute_footprint(u, f)
        for aid, s in household_savings(u, actions, f, params).items():
            cap = domain_baseline(u, by_id[aid], f, params, fp)
            assert 0.0 <= s <= cap + 1e-9, (aid, u["user_id"], s, cap)


def test_cap_binds_for_solar_on_low_use_house(cat):
    params, _, by_id, f = cat
    small = {**INDEP_HH, "electricity_kwh_month": 80.0}
    # 3 kW x 1600 = 4800 kWh/yr would far exceed this home's 960 kWh/yr.
    assert action_saving(small, by_id["E3"], f, params) == pytest.approx(80 * 12 * 0.71)


def test_water_heater_cap_binds_for_large_low_use_household(cat):
    params, _, by_id, f = cat
    hh = {**INDEP_HH, "household_size": 8, "electricity_kwh_month": 100.0}
    # Physics estimate (390.8 kWh) exceeds 15% of 1,200 kWh = 180 kWh, so the cap applies.
    assert action_saving(hh, by_id["E6"], f, params) == pytest.approx(0.15 * 1200 * 0.71)


# ---------------- savings scale with the household's own profile ----------------

def test_savings_scale_with_profile(cat):
    params, _, by_id, f = cat
    s = lambda aid, **ch: action_saving({**TEST_HH, **ch}, by_id[aid], f, params)
    assert s("E1", lighting_type="incandescent") > s("E1", lighting_type="cfl")
    assert s("E2", ac_hours_day=8.0) == pytest.approx(2 * s("E2", ac_hours_day=4.0))
    assert s("T1", km_month=800.0) == pytest.approx(2 * s("T1", km_month=400.0))
    assert s("T1", primary_mode="car_petrol") > s("T1")
    assert s("C1", household_size=8) == pytest.approx(2 * s("C1"))
    assert s("C1", diet_type="non_veg_frequent") > s("C1")
    assert s("W2", waste_kg_day=4.0) == pytest.approx(2 * s("W2"))
