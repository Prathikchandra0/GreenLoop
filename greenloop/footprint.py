"""
GreenLoop — Module 1: household carbon footprint  (SPEC §3)
===========================================================

WHAT IT DOES
    Turns one household's activity data (electricity use, travel, diet, waste,
    water) into kg CO2e per year for each of five domains, plus a total.

        electricity = kWh/month x 12 x grid factor
        transport   = Σ over modes ( km/month x 12 x mode factor )
        diet        = per-person diet factor x household size
        waste       = household kg/day x 365 x effective waste factor
        water       = kL/month x 12 x water-supply factor
        total       = sum of the five

    All factors come from config/factors.yaml — nothing is hard-coded here.

TWO ENTRY POINTS, ONE FORMULA
    compute_footprints(df, factors) -> DataFrame   many households at once (experiments)
    compute_footprint(row, factors) -> dict        one household (Flask app, tests)

    compute_footprint simply wraps the household in a one-row table and calls
    compute_footprints, so the arithmetic exists in exactly one place and the
    two can never disagree.

NOT INCLUDED
    LPG / cooking fuel — deliberately left out to avoid double counting.
    The diet factors (Green et al. 2018) already include a "Cooking" stage for
    every food group (their Appendix A, Table A4). See the note in factors.yaml.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

DOMAINS = ["electricity", "transport", "diet", "waste", "water"]
DEFAULT_FACTORS_PATH = Path(__file__).resolve().parents[1] / "config" / "factors.yaml"


def load_factors(path=DEFAULT_FACTORS_PATH) -> dict:
    """
    Read factors.yaml and flatten every emission factor into one dictionary,
    e.g. {'grid_india': 0.71, 'two_wheeler_petrol': 0.045, 'mixed': 883.3, ...}.
    The `validation` section holds anchors, not factors, so it is skipped.
    """
    raw = yaml.safe_load(open(path, encoding="utf-8"))
    return {key: entry["value"]
            for group, entries in raw.items() if group != "validation"
            for key, entry in entries.items()}


def load_validation(path=DEFAULT_FACTORS_PATH) -> dict:
    """Return the `validation` section of factors.yaml (anchors used by exp0)."""
    return yaml.safe_load(open(path, encoding="utf-8"))["validation"]


def effective_waste_factor(composts, segregates, f: dict):
    """
    kg CO2e per kg of a household's waste, given what it diverts.

    Indian urban waste is ~51% organic, ~17% recyclable, rest inert (factors.yaml).
      * organic share    -> compost factor if the household composts, else landfill
      * recyclable share -> recycling factor if it segregates, else landfill
      * inert remainder  -> always landfill
    `waste_landfill` is a factor for MIXED waste, so any mass that is not
    diverted keeps that factor unchanged.

    Works on single True/False values or on whole columns (np.where handles both).
    """
    org, rec = f["msw_organic_share"], f["msw_recyclable_share"]
    rest = 1.0 - org - rec
    org_f = np.where(composts, f["waste_composted"], f["waste_landfill"])
    rec_f = np.where(segregates, f["waste_recycled"], f["waste_landfill"])
    return org * org_f + rec * rec_f + rest * f["waste_landfill"]


def compute_footprints(df: pd.DataFrame, f: dict) -> pd.DataFrame:
    """
    Footprint of every household in `df`, in kg CO2e per year.
    Returns columns: electricity, transport, diet, waste, water, total.
    """
    out = pd.DataFrame(index=df.index)

    # Electricity: monthly kWh -> yearly kWh -> kg CO2.
    out["electricity"] = df["electricity_kwh_month"] * 12 * f["grid_india"]

    # Transport: primary mode plus the optional secondary mode.
    # .map(f) looks up each household's mode name in the factor dictionary.
    prim = df["primary_mode"].map(f) * df["km_month"]
    # Households without a secondary mode have "none", which is not a factor
    # name, so .map gives NaN; fillna(0) turns that into "no emissions".
    # ONLY "none" may do that: a misspelled mode (e.g. "buss") would also give
    # NaN and silently count as zero, so any other unknown name is an error.
    sec_factor = df["secondary_mode"].map(f)
    unknown_sec = sec_factor.isna() & (df["secondary_mode"] != "none")
    if unknown_sec.any():
        bad = sorted(df.loc[unknown_sec, "secondary_mode"].astype(str).unique())
        raise ValueError(f"Unknown secondary_mode name(s), no factor found: {bad}")
    sec = sec_factor.fillna(0.0) * df["secondary_km_month"]
    out["transport"] = (prim + sec) * 12

    # Diet: the factor is per person per year, so multiply by household size.
    out["diet"] = df["diet_type"].map(f) * df["household_size"]

    # Waste: household kg/day -> kg/year -> kg CO2e via the blended factor.
    eff = effective_waste_factor(df["composts"], df["segregates_waste"], f)
    out["waste"] = df["waste_kg_day"] * 365 * eff

    # Water: monthly kilolitres -> yearly -> kg CO2 (pumping + treatment energy).
    out["water"] = df["water_kl_month"] * 12 * f["water_supply"]

    out["total"] = out[DOMAINS].sum(axis=1)

    # Guard: an unknown mode or diet name would silently become NaN — fail loudly instead.
    if out[["electricity", "transport", "diet"]].isna().any().any():
        bad = df.loc[out.isna().any(axis=1), ["primary_mode", "diet_type"]].drop_duplicates()
        raise ValueError(f"Unknown mode/diet name(s), no factor found:\n{bad}")
    return out


def compute_footprint(user_row, f: dict) -> dict:
    """
    Footprint of ONE household (SPEC §3 signature).
    `user_row` may be a dict or a pandas Series with the same fields as a
    population row. Returns {electricity, transport, diet, waste, water, total}
    in kg CO2e per year.
    """
    row = dict(user_row)
    # Fields a hand-entered household may leave out (e.g. in the Flask form).
    row.setdefault("secondary_mode", "none")
    row.setdefault("secondary_km_month", 0.0)
    one = pd.DataFrame([row])                      # one-row table -> same formula as above
    res = compute_footprints(one, f).iloc[0]
    return {k: float(res[k]) for k in DOMAINS + ["total"]}
