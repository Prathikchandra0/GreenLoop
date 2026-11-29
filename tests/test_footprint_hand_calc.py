"""
Stage 2 gate: Module 1 must reproduce a household calculated BY HAND.

The expected totals below were worked out on paper from config/factors.yaml
(values as of 2026-11-29) and approved by the user before this test was
written. They were NOT produced by running footprint.py.

Test household: 4 people, 250 kWh/month, petrol two-wheeler 400 km/month
(no second mode), mixed diet, 0.5 kg waste per person per day (= 2.0 kg/day
for the household), water 135 litres/person/day (= 16.2 kL/month).

Hand calculation (kg CO2e per year)
    electricity  250 x 12 x 0.71          = 2130.00
    transport    400 x 12 x 0.045         =  216.00
    diet         883.3 x 4                = 3533.20
    water        16.2 x 12 x 0.35         =   68.04
    waste  case A (no segregation, no compost):
                 2.0 x 365 x 0.60         =  438.00
           case B (segregates + composts):
                 factor = 0.51x0.10 + 0.17x0.05 + 0.32x0.60 = 0.2515
                 2.0 x 365 x 0.2515       =  183.595
    TOTAL  case A = 6385.24      case B = 6130.835
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from greenloop.footprint import compute_footprint, load_factors  # noqa: E402

TOLERANCE_KG = 1.0      # gate: within 1 kg (CLAUDE.md §6, stage 2)

BASE_HOUSEHOLD = {
    "household_size": 4,
    "electricity_kwh_month": 250.0,
    "primary_mode": "two_wheeler_petrol",
    "km_month": 400.0,
    "secondary_mode": "none",
    "secondary_km_month": 0.0,
    "diet_type": "mixed",
    "waste_kg_person_day": 0.5,
    "waste_kg_day": 2.0,                 # household total = 0.5 x 4
    "water_kl_month": 16.2,              # 135 L x 4 people x 30 days / 1000
}

# Case A: an apartment that neither segregates nor composts.
CASE_A = {**BASE_HOUSEHOLD, "dwelling_type": "apartment",
          "segregates_waste": False, "composts": False}
# Case B: composting needs a yard/terrace, so this household is an independent house.
CASE_B = {**BASE_HOUSEHOLD, "dwelling_type": "independent",
          "segregates_waste": True, "composts": True}

EXPECTED_COMMON = {"electricity": 2130.00, "transport": 216.00,
                   "diet": 3533.20, "water": 68.04}


@pytest.fixture(scope="module")
def factors():
    return load_factors()


@pytest.mark.parametrize("case, waste, total", [
    (CASE_A, 438.00, 6385.24),
    (CASE_B, 183.595, 6130.835),
], ids=["A_no_diversion", "B_segregates_and_composts"])
def test_hand_calculated_household(factors, case, waste, total):
    fp = compute_footprint(case, factors)
    # Every domain is checked, not just the total, so an error in one domain
    # cannot be hidden by an opposite error in another.
    for domain, expected in {**EXPECTED_COMMON, "waste": waste}.items():
        assert fp[domain] == pytest.approx(expected, abs=TOLERANCE_KG), domain
    assert fp["total"] == pytest.approx(total, abs=TOLERANCE_KG)


def test_composting_and_segregation_lower_waste_only(factors):
    # Diverting waste changes the waste domain and nothing else.
    a, b = compute_footprint(CASE_A, factors), compute_footprint(CASE_B, factors)
    assert b["waste"] < a["waste"]
    for d in ["electricity", "transport", "diet", "water"]:
        assert a[d] == b[d]
