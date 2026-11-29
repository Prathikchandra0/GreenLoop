"""
GreenLoop — action catalogue: eligibility and personalised CO2 savings  (SPEC §5)
=================================================================================

WHAT IT DOES
    For one household and one action it answers two questions:
      1. Can this household do this action?          -> is_eligible()
      2. If so, how many kg CO2e per year would it save?  -> action_saving()

    Savings are computed from the household's OWN data (kWh, km, diet,
    waste, water, AC hours ...) using config/factors.yaml and the parameters
    in config/actions.yaml. There are no fixed per-action numbers.

THE THREE RULES
    * Preconditions: an action is only offered when every `requires` condition
      in actions.yaml holds (e.g. rooftop solar needs an independent house).
    * Cap: a saving can never exceed the household's own footprint in that
      domain (an action cannot save more CO2 than the domain emits).
    * awareness_only actions (no cited CO2 figure) have NO saving and are
      excluded from every CO2 experiment; the app may still show them.

Each formula below is one line, matching the `formula` text in actions.yaml.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from greenloop.datagen import AC_POWER_KW, AC_SEASON_FRACTION, LIGHT_EXTRA_KWH
from greenloop.footprint import compute_footprint

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ACTIONS = ROOT / "config" / "actions.yaml"

CAR_MODES = {"car_petrol", "car_diesel", "car_cng", "car_electric"}
TWO_WHEELER_MODES = {"two_wheeler_petrol", "two_wheeler_electric"}
PRIVATE_MODES = CAR_MODES | TWO_WHEELER_MODES
FOOTPRINT_DOMAINS = {"electricity", "transport", "diet", "waste", "water"}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_actions(path=DEFAULT_ACTIONS):
    """
    Returns (params, actions):
      params  — {name: value}, e.g. {'ac_saving_per_degree': 0.06, ...}
      actions — list of action dicts in catalogue order
    """
    raw = yaml.safe_load(open(path, encoding="utf-8"))
    params = {k: v["value"] for k, v in raw["parameters"].items()}
    actions = raw["actions"]
    ids = [a["id"] for a in actions]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate action ids")
    for a in actions:
        if not a["awareness_only"] and a["id"] not in SAVING_FORMULAS:
            raise ValueError(f"{a['id']}: no saving formula implemented")
        for key in a.get("requires", {}):
            if key not in _CHECKS:
                raise ValueError(f"{a['id']}: unknown precondition '{key}'")
    return params, actions


# ---------------------------------------------------------------------------
# Preconditions
# ---------------------------------------------------------------------------

def _petrol_2w_km_month(u):
    """km per month on a petrol two-wheeler (main or second mode), else 0."""
    km = 0.0
    if u["primary_mode"] == "two_wheeler_petrol":
        km += u["km_month"]
    if u.get("secondary_mode") == "two_wheeler_petrol":
        km += u.get("secondary_km_month", 0.0)
    return km


# Each check takes (user, value from actions.yaml, factors) and returns True/False.
_CHECKS = {
    "lighting_type_not":      lambda u, v, f: u["lighting_type"] not in v,
    "has_ac":                 lambda u, v, f: bool(u["has_ac"]) == v,
    "dwelling_type":          lambda u, v, f: u["dwelling_type"] in v,
    "private_vehicle":        lambda u, v, f: (u["primary_mode"] in PRIVATE_MODES) == v,
    # Switching to the bus only saves CO2 if your own vehicle emits more than the bus.
    "own_factor_above_bus":   lambda u, v, f: (f[u["primary_mode"]] > f["bus"]) == v,
    "owns_car":               lambda u, v, f: (u["primary_mode"] in CAR_MODES) == v,
    "has_petrol_two_wheeler": lambda u, v, f: (_petrol_2w_km_month(u) > 0) == v,
    "primary_mode_not":       lambda u, v, f: u["primary_mode"] not in v,
    "composts":               lambda u, v, f: bool(u["composts"]) == v,
    "segregates_waste":       lambda u, v, f: bool(u["segregates_waste"]) == v,
    "diet_type":              lambda u, v, f: u["diet_type"] in v,
}


def is_eligible(user, action: dict, factors: dict) -> bool:
    """True if the household meets every precondition of the action."""
    return all(_CHECKS[k](user, v, factors) for k, v in action.get("requires", {}).items())


# ---------------------------------------------------------------------------
# Saving formulas — one line each (kg CO2e per year, before the cap)
# u = household, f = factors.yaml, p = actions.yaml parameters
# ---------------------------------------------------------------------------

def _ac_hours_year(u, p):
    # Same as datagen: hours/day x 30-day months x 12 x share of year needing AC.
    return u["ac_hours_day"] * 30 * 12 * AC_SEASON_FRACTION


def _ac_kwh_year(u, p):
    return AC_POWER_KW * _ac_hours_year(u, p)


def _km_year(u):
    return u["km_month"] * 12          # main mode only


SAVING_FORMULAS = {
    # ---- energy ----
    "E1": lambda u, f, p: LIGHT_EXTRA_KWH[u["lighting_type"]] * 12 * f["grid_india"],
    "E2": lambda u, f, p: _ac_kwh_year(u, p) * p["ac_saving_per_degree"] * p["ac_degrees_raised"] * f["grid_india"],
    "E3": lambda u, f, p: min(p["solar_kw"] * p["solar_kwh_per_kwp_year"],
                              u["electricity_kwh_month"] * 12) * f["grid_india"],
    "E4": lambda u, f, p: p["fridge_kwh_saved_year"] * f["grid_india"],
    "E5": lambda u, f, p: p["standby_watts"] * 24 * 365 / 1000 * f["grid_india"],
    # Physics estimate of geyser energy, capped at a share of the household's own electricity.
    "E6": lambda u, f, p: min(u["household_size"] * p["hot_water_l_per_person_day"]
                              * p["hot_water_temp_rise_c"] * p["kwh_per_litre_per_degree"]
                              * p["water_heating_days_year"] * p["solar_water_heater_fraction"],
                              p["water_heating_max_share"] * u["electricity_kwh_month"] * 12) * f["grid_india"],
    "E7": lambda u, f, p: p["fan_replace_share"] * _ac_hours_year(u, p)
                          * (AC_POWER_KW - p["fan_kw"]) * f["grid_india"],
    # ---- transport ----
    "T1": lambda u, f, p: p["public_transport_share"] * _km_year(u) * (f[u["primary_mode"]] - f["bus"]),
    "T2": lambda u, f, p: p["commute_share_of_km"] * _km_year(u) * f[u["primary_mode"]] * p["carpool_reduction"],
    "T3": lambda u, f, p: p["short_trip_km_share"] * _km_year(u) * f[u["primary_mode"]],
    "T4": lambda u, f, p: _petrol_2w_km_month(u) * 12 * (f["two_wheeler_petrol"] - f["two_wheeler_electric"]),
    "T5": lambda u, f, p: p["errand_km_saved_share"] * _km_year(u) * f[u["primary_mode"]],
    "T6": lambda u, f, p: p["maintenance_fuel_saving"] * _km_year(u) * f[u["primary_mode"]],
    "T7": lambda u, f, p: p["commute_share_of_km"] * p["wfh_days_fraction"] * _km_year(u) * f[u["primary_mode"]],
    # ---- waste ----
    "W1": lambda u, f, p: u["waste_kg_day"] * 365 * f["msw_organic_share"] * (f["waste_landfill"] - f["waste_composted"]),
    "W2": lambda u, f, p: u["waste_kg_day"] * 365 * f["msw_recyclable_share"] * (f["waste_landfill"] - f["waste_recycled"]),
    "W5": lambda u, f, p: u["waste_kg_day"] * 365 * f["msw_organic_share"] * (f["waste_landfill"] - f["waste_composted"]),
    # ---- water ---- (litres -> kL by / 1000)
    "A1": lambda u, f, p: p["leak_litres_per_day"] * 365 / 1000 * f["water_supply"],
    "A2": lambda u, f, p: u["water_kl_month"] * 12 * p["tap_share_of_water"] * p["aerator_flow_reduction"] * f["water_supply"],
    "A3": lambda u, f, p: min(p["roof_area_m2"] * p["annual_rainfall_m"] * p["runoff_coefficient"],
                              u["water_kl_month"] * 12) * f["water_supply"],
    "A4": lambda u, f, p: u["household_size"] * p["ro_purified_l_per_person_day"] * p["ro_reject_per_litre"]
                          * 365 / 1000 * f["water_supply"],
    # ---- consumption ----
    "C1": lambda u, f, p: (f[u["diet_type"]] - f["vegetarian"]) / 7 * u["household_size"],
    "C2": lambda u, f, p: f[u["diet_type"]] * u["household_size"]
                          * p["local_food_transport_storage_share"] * p["local_food_avoided_fraction"],
}


def domain_baseline(user, action: dict, factors: dict, params: dict, footprint=None) -> float:
    """The most an action may save: the household's own emissions in that domain."""
    if action["domain"] in FOOTPRINT_DOMAINS:
        fp = footprint if footprint is not None else compute_footprint(user, factors)
        return fp[action["domain"]]
    raise ValueError(f"{action['id']}: no baseline for domain {action['domain']}")


def action_saving(user, action: dict, factors: dict, params: dict, footprint=None):
    """
    kg CO2e/yr this household would save, capped at its own domain footprint.
    Returns None if the action is awareness_only or the household is not eligible.
    """
    if action["awareness_only"] or not is_eligible(user, action, factors):
        return None
    raw = SAVING_FORMULAS[action["id"]](user, factors, params)
    cap = domain_baseline(user, action, factors, params, footprint)
    return max(0.0, min(raw, cap))        # never negative, never above the domain


def household_savings(user, actions: list, factors: dict, params: dict, footprint=None) -> dict:
    """{action_id: saving} for every action this household can do (CO2 actions only).
    `footprint` may be passed in if already computed (same numbers, just faster)."""
    fp = footprint if footprint is not None else compute_footprint(user, factors)
    out = {}
    for a in actions:
        s = action_saving(user, a, factors, params, footprint=fp)
        if s is not None:
            out[a["id"]] = s
    return out


def co2_actions(actions: list) -> list:
    """Actions that take part in CO2 experiments (awareness_only removed)."""
    return [a for a in actions if not a["awareness_only"]]
