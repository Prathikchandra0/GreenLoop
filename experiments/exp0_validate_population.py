"""
Experiment 0 — validate the synthetic population, domain by domain  (SPEC §1, §9)
=================================================================================

QUESTION: does each part of our simulated city look like published Indian data?

GATE (CLAUDE.md §6, stage 1 — revised 2026-11-29): five SEPARATE checks, each
against its own published statistic (anchors + citations in config/factors.yaml,
section `validation`):

    electricity   mean kWh per household per month        vs Prayas
    waste         mean kg per person per day              vs NIUA / CPHEEO
    water         mean litres per person per day          vs CPHEEO 135 lpcd
    diet          mean kg CO2e per person per year        vs Green et al. 2018
    transport     mean trip length (km)                   vs MoUD 2008

Each domain passes or fails on its own. The national 1.9 t per-capita figure is
reported for CONTEXT ONLY: it covers all sectors (industry etc.) and is CO2-only,
whereas we measure a household consumption footprint in CO2e — a different scope.

HONESTY NOTE: the generator was parameterised with these same sources in mind,
so passing is a calibration check (the code does what we said), not independent
evidence that the synthetic city is realistic.

HEADLINE per-capita = population-weighted: total emissions / total people
(how national per-capita figures are computed).

The footprint arithmetic is a temporary copy of the SPEC §3 formulas
(`_stage1_footprint`), to be replaced by greenloop/footprint.py at stage 2.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))                      # so `import greenloop` works when run as a script
from greenloop.datagen import generate_population  # noqa: E402

DOMAINS = ["electricity", "transport", "diet", "waste", "water"]
TRIPS_PER_DAY = 2      # assumption for converting km/month into trip length (out and back)
DAYS_PER_MONTH = 30


def load_config(path=ROOT / "config" / "factors.yaml"):
    """
    Returns (factors, validation):
      factors    — flat {key: value}, e.g. {'grid_india': 0.71, 'mixed': 883.3, ...}
      validation — the `validation` section as-is (value, accept_range, source ...)
    """
    raw = yaml.safe_load(open(path, encoding="utf-8"))
    validation = raw.pop("validation")
    factors = {key: entry["value"] for group in raw.values() for key, entry in group.items()}
    return factors, validation


def _stage1_footprint(df: pd.DataFrame, f: dict) -> pd.DataFrame:
    """
    Household footprint per domain in kg CO2e / year, using SPEC §3 formulas.
    TEMPORARY — superseded by greenloop/footprint.py at stage 2.
    """
    out = pd.DataFrame(index=df.index)
    # Electricity: kWh/month x 12 months x grid factor
    out["electricity"] = df["electricity_kwh_month"] * 12 * f["grid_india"]
    # Transport: sum over the primary and (optional) secondary modes
    prim = df["primary_mode"].map(f) * df["km_month"]
    sec = df["secondary_mode"].map(f).fillna(0.0) * df["secondary_km_month"]  # 'none' -> 0
    out["transport"] = (prim + sec) * 12
    # Diet: per-person factor x number of people
    out["diet"] = df["diet_type"].map(f) * df["household_size"]
    # Waste: household kg/day x 365 x effective factor.
    #   effective = organic share  x (compost factor if composts else landfill)
    #             + recyclable share x (recycle factor if segregates else landfill)
    #             + rest (inert)     x landfill
    # waste_landfill is a factor for MIXED waste, so un-diverted mass uses it as-is.
    org, rec = f["msw_organic_share"], f["msw_recyclable_share"]
    rest = 1.0 - org - rec
    org_f = np.where(df["composts"], f["waste_composted"], f["waste_landfill"])
    rec_f = np.where(df["segregates_waste"], f["waste_recycled"], f["waste_landfill"])
    eff = org * org_f + rec * rec_f + rest * f["waste_landfill"]
    out["waste"] = df["waste_kg_day"] * 365 * eff
    # Water: kL/month x 12 x supply factor
    out["water"] = df["water_kl_month"] * 12 * f["water_supply"]
    out["total"] = out[DOMAINS].sum(axis=1)
    return out


def domain_checks(pop: pd.DataFrame, fp: pd.DataFrame, val: dict) -> dict:
    """Compute each domain's statistic the same way its published source does."""
    people = pop["household_size"]
    stats = {
        # Prayas reports a simple mean over households.
        "electricity_kwh_household_month": pop["electricity_kwh_month"].mean(),
        # Per-person rates are population-weighted: total quantity / total people.
        "waste_kg_person_day": pop["waste_kg_day"].sum() / people.sum(),
        "water_lpcd": pop["water_kl_month"].sum() * 1000 / DAYS_PER_MONTH / people.sum(),
        "diet_kg_person_year": fp["diet"].sum() / people.sum(),
        # Trip length: km per month on the main mode / (trips per day x days).
        "transport_avg_trip_km": (pop["km_month"] / (TRIPS_PER_DAY * DAYS_PER_MONTH)).mean(),
    }
    out = {}
    for key, observed in stats.items():
        lo, hi = val[key]["accept_range"]
        out[key] = {
            "observed": round(float(observed), 3),
            "anchor": val[key]["value"],
            "accept_range": [lo, hi],
            "unit": val[key]["unit"],
            "passed": bool(lo <= observed <= hi),
            "source": val[key]["source"],
            "source_verified": not val[key]["verify"],
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)

    f, val = load_config()
    pop = generate_population(args.n, args.seed)
    fp = _stage1_footprint(pop, f)

    checks = domain_checks(pop, fp, val)
    all_passed = all(c["passed"] for c in checks.values())

    people = int(pop["household_size"].sum())
    weighted_pc_t = fp["total"].sum() / people / 1000                    # HEADLINE
    mean_of_ratios_t = (fp["total"] / pop["household_size"]).mean() / 1000
    domain_share = (fp[DOMAINS].sum() / fp["total"].sum()).round(4).to_dict()
    per_capita_kg_by_domain = (fp[DOMAINS].sum() / people).round(1).to_dict()

    summary = {
        "seed": args.seed, "n_households": int(len(pop)), "n_people": people,
        "gate_passed_all_domains": all_passed,
        "domain_checks": checks,
        "headline_per_capita_t_population_weighted": round(weighted_pc_t, 4),
        "mean_of_household_per_capita_t": round(mean_of_ratios_t, 4),
        "per_capita_kg_by_domain": per_capita_kg_by_domain,
        "domain_share_of_total": domain_share,
        "context_national_per_capita_t": {
            "value": val["india_per_capita_t"]["value"],
            "note": "Context only, not a gate: national figure covers all sectors and is CO2-only; "
                    "ours is a household consumption footprint in CO2e.",
        },
    }

    # Marginal distributions vs. the targets written in SPEC §2.
    marg = {
        "household_size_mean": round(pop["household_size"].mean(), 3),
        "single_person_share": round((pop["household_size"] == 1).mean(), 3),
        "income_median": float(pop["monthly_income"].median()),
        "dwelling_share": pop["dwelling_type"].value_counts(normalize=True).round(3).to_dict(),
        "dwelling_target": {"apartment": 0.55, "independent": 0.35, "shared": 0.10},
        "has_ac_share": round(pop["has_ac"].mean(), 3),
        "lighting_share": pop["lighting_type"].value_counts(normalize=True).round(3).to_dict(),
        "primary_mode_share": pop["primary_mode"].value_counts(normalize=True).round(3).to_dict(),
        "diet_share": pop["diet_type"].value_counts(normalize=True).round(3).to_dict(),
        "segregates_share": round(pop["segregates_waste"].mean(), 3),
        "composts_share": round(pop["composts"].mean(), 3),
        "waste_kg_person_day_range": [float(pop["waste_kg_person_day"].min()),
                                      float(pop["waste_kg_person_day"].max())],
        "mean_true_knowledge": {c.replace("true_knowledge_", ""): round(pop[c].mean(), 3)
                                for c in pop.columns if c.startswith("true_knowledge_")},
    }

    # Per-ward means, and each domain relative to the city average (the
    # Module 4 "main problem" rule approved 2026-11-29: furthest ABOVE average).
    wards = pop.assign(**{f"fp_{c}": fp[c] for c in fp.columns})
    g = wards.groupby(["ward_id", "ward_archetype"])
    ward_tbl = g.agg(households=("user_id", "size"),
                     people=("household_size", "sum"),
                     income_median=("monthly_income", "median"),
                     ac_share=("has_ac", "mean")).reset_index()
    for d in DOMAINS + ["total"]:
        ward_tbl[f"{d}_kg_pc"] = (g[f"fp_{d}"].sum() / g["household_size"].sum()).to_numpy()
    city_pc = {d: per_capita_kg_by_domain[d] for d in DOMAINS}
    ratio = pd.DataFrame({d: ward_tbl[f"{d}_kg_pc"] / city_pc[d] for d in DOMAINS})
    ward_tbl["most_above_city_avg"] = ratio.idxmax(axis=1)
    ward_tbl["ratio_to_city_avg"] = ratio.max(axis=1).round(3)
    ward_tbl = ward_tbl.round(2)

    pop.to_csv(ROOT / "results" / "population.csv", index=False)
    ward_tbl.to_csv(ROOT / "results" / "exp0_ward_summary.csv", index=False)
    json.dump(summary, open(ROOT / "results" / "exp0_summary.json", "w", encoding="utf-8"),
              indent=2, ensure_ascii=False)
    json.dump(marg, open(ROOT / "results" / "exp0_marginals.json", "w"), indent=2)

    # ---- quick distribution figure ----
    import matplotlib
    matplotlib.use("Agg")                      # draw to file, no window (works offline/headless)
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    axes = axes.ravel()
    axes[0].hist(fp["total"] / pop["household_size"] / 1000, bins=50, color="#3a7d44")
    axes[0].axvline(weighted_pc_t, color="k", ls="--", label=f"pop-weighted {weighted_pc_t:.2f} t")
    axes[0].set_title("Household per-capita CO2e (t/yr)"); axes[0].legend(fontsize=8)
    axes[1].hist(pop["electricity_kwh_month"], bins=50, color="#d9a441"); axes[1].set_title("Electricity (kWh/household/month)")
    axes[2].hist(pop["waste_kg_person_day"], bins=40, color="#8a6d3b"); axes[2].set_title("Waste (kg/person/day)")
    axes[3].hist(pop["km_month"] / (TRIPS_PER_DAY * DAYS_PER_MONTH), bins=50, color="#8a5a9e"); axes[3].set_title("Implied trip length (km)")
    axes[4].bar(domain_share.keys(), domain_share.values(), color="#5c946e"); axes[4].set_title("Share of total emissions")
    axes[5].bar(ward_tbl["ward_id"].astype(str), ward_tbl["total_kg_pc"] / 1000, color="#a05c5c")
    axes[5].set_title("Per-capita by ward (t, pop-weighted)")
    fig.tight_layout()
    fig.savefig(ROOT / "figures" / "exp0_distributions.png", dpi=120)

    print(f"seed={args.seed}  households={len(pop)}  people={people}\n")
    print(f"{'domain check':34s} {'observed':>9s}  {'accept range':>16s}  result")
    for k, c in checks.items():
        lo, hi = c["accept_range"]
        print(f"{k:34s} {c['observed']:9.3f}  [{lo:7.2f}, {hi:7.2f}]  {'PASS' if c['passed'] else 'FAIL'}")
    print(f"\nHeadline per-capita (total / people): {weighted_pc_t:.3f} t CO2e/yr")
    print(f"Context: national 1.9 t (different scope, not a gate)")
    print("Domain shares:", domain_share)
    print(f"\nGATE: {'PASS — all 5 domains' if all_passed else 'FAIL — see domains above'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
