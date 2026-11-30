"""
Experiment 4 — sensitivity sweep  (SPEC §9, stage 8; DESCRIPTIVE robustness only)
================================================================================

QUESTION: do the stage 6/7 conclusions survive when the settings change?
This is NOT a new hypothesis test. It reruns the exact exp2 protocol (shared
harness greenloop/evaluation.py) while changing ONE setting at a time away
from the baseline, at both budget settings (Rs 10,000 and no budget).

SWEEPS
  ranking settings (same data, re-rank):  k_floor, budget B, K
  behavioural model (data rebuilt):       noise sigma, b1..b5 (each x0.5 and x1.5;
                                          b0 held at -1.51, adoption rate reported)
  action assumptions (data rebuilt):      commute_share_of_km, fan_replace_share,
                                          ac_degrees_raised, public_transport_share,
                                          water_heating_max_share
  (The Module 4 1.10x threshold is swept at stage 9, when Module 4 exists.)

WHAT "THE CONCLUSION HOLDS" MEANS (fixed here before any sweep result existed)
  At B = Rs 10,000 (the H1 setting):
     C1  GreenLoop is NOT meaningfully better than max_saving: |Cliff's delta| < 0.147
     C2  GreenLoop beats cost_effective by the pre-registered rule (higher, p < 0.05)
  With no budget (the H3 setting):
     C3  GreenLoop beats max_saving AND cost_effective by the rule
     C4  ...and the effect vs max_saving is at most small: |Cliff's delta| < 0.33
  For the budget sweep itself, C1/C2 are checked at budgets <= Rs 10,000 and
  C3/C4 at the unlimited budget; intermediate budgets are reported descriptively.

Outputs: results/exp4_sensitivity.csv, results/exp4_sensitivity_summary.json,
         figures/exp4_sensitivity.png
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenloop import adoption as ad        # noqa: E402
from greenloop import evaluation as ev      # noqa: E402
from greenloop import recommender as rec    # noqa: E402

STRATS = ["max_saving", "cost_effective", "greenloop"]
BUDGETS = {"budget_10000": 10_000, "no_budget": np.inf}
NEGLIGIBLE, SMALL = 0.147, 0.33

RANKING_SWEEPS = {
    "k_floor": [0.0, 0.15, 0.3, 0.5, 0.7, 1.0],
    "K": [3, 5, 7],
}
BUDGET_SWEEP = [5_000, 10_000, 20_000, 50_000, 100_000, np.inf]
NOISE_SWEEP = [0.3, 0.6, 0.9]
BETA_MULTIPLIERS = [0.5, 1.5]
ACTION_SWEEPS = {
    "commute_share_of_km": [0.4, 0.6, 0.8],
    "fan_replace_share": [0.25, 0.5, 0.75],
    "ac_degrees_raised": [2, 4, 6],
    "public_transport_share": [2 / 7, 0.4286, 4 / 7],
    "water_heating_max_share": [0.10, 0.15, 0.25],
}
BASELINE = {"k_floor": 0.3, "K": 5, "noise_sd": 0.6, "commute_share_of_km": 0.6,
            "fan_replace_share": 0.5, "ac_degrees_raised": 4, "public_transport_share": 0.4286,
            "water_heating_max_share": 0.15}


def evaluate(data, budget, k=rec.K_ACTIONS, k_floor=rec.K_FLOOR) -> dict:
    """Run the three strategies once and return the headline comparisons."""
    pu = ev.run(data, STRATS, budget=budget, k=k, k_floor=k_floor)
    ms, ce = ev.compare(pu, "greenloop", "max_saving"), ev.compare(pu, "greenloop", "cost_effective")
    means = pu.groupby("strategy")["realised_kg"].mean()
    return {
        "mean_greenloop": round(float(means["greenloop"]), 2),
        "mean_max_saving": round(float(means["max_saving"]), 2),
        "mean_cost_effective": round(float(means["cost_effective"]), 2),
        "diff_vs_max_saving": ms["mean_difference_kg"], "rel_vs_max_saving": ms["relative_difference"],
        "p_vs_max_saving": ms["wilcoxon_p_two_sided"], "delta_vs_max_saving": ms["cliffs_delta"],
        "beats_max_saving": ev.decide(ms),
        "diff_vs_cost_effective": ce["mean_difference_kg"], "rel_vs_cost_effective": ce["relative_difference"],
        "p_vs_cost_effective": ce["wilcoxon_p_two_sided"], "delta_vs_cost_effective": ce["cliffs_delta"],
        "beats_cost_effective": ev.decide(ce),
        "same_set_as_max_saving": ms["share_identical_recommendation_sets"],
    }


def holds(row: dict, setting: str) -> bool:
    """The pre-fixed conclusion checks C1-C4 (see docstring)."""
    if setting == "budget_10000":
        return abs(row["delta_vs_max_saving"]) < NEGLIGIBLE and row["beats_cost_effective"]
    return (row["beats_max_saving"] and row["beats_cost_effective"]
            and abs(row["delta_vs_max_saving"]) < SMALL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()
    out_csv = ROOT / "results" / "exp4_sensitivity.csv"
    rows, t0 = [], time.time()

    def record(sweep, value, setting, data, res):
        r = {"sweep": sweep, "value": value, "setting": setting,
             "training_adoption_rate": round(data["training_adoption_rate"], 4), **res}
        if setting in BUDGETS:
            r["conclusion_holds"] = holds(r, setting)
        rows.append(r)
        pd.DataFrame(rows).to_csv(out_csv, index=False)          # save as we go
        print(f"[{time.time() - t0:6.0f}s] {sweep}={value} {setting}: GL {r['mean_greenloop']} "
              f"MS {r['mean_max_saving']} CE {r['mean_cost_effective']} "
              f"dMS {r['diff_vs_max_saving']} (d={r['delta_vs_max_saving']}) "
              f"holds={r.get('conclusion_holds')}", flush=True)

    # ---- baseline data (reused by all ranking sweeps) ----
    base = ev.prepare(args.seed, args.n)

    for sweep, values in RANKING_SWEEPS.items():
        for v in values:
            for setting, budget in BUDGETS.items():
                kw = {"k_floor": v} if sweep == "k_floor" else {"k": v}
                record(sweep, v, setting, base, evaluate(base, budget, **kw))

    for b in BUDGET_SWEEP:
        setting = "budget_10000" if b <= 10_000 else ("no_budget" if np.isinf(b) else "intermediate")
        record("budget", "none" if np.isinf(b) else b, setting, base, evaluate(base, b))

    # ---- sweeps that rebuild the data ----
    def data_sweep(sweep, value, **prep_kw):
        d = base if prep_kw.get("_is_baseline") else ev.prepare(
            args.seed, args.n, **{k: v for k, v in prep_kw.items() if not k.startswith("_")})
        for setting, budget in BUDGETS.items():
            record(sweep, value, setting, d, evaluate(d, budget))

    for s in NOISE_SWEEP:
        data_sweep("noise_sd", s, noise_sd=s, _is_baseline=(s == BASELINE["noise_sd"]))
    for b in ["b1", "b2", "b3", "b4", "b5"]:
        for m in BETA_MULTIPLIERS:
            data_sweep(f"{b}_x", m, betas={**ad.BETAS, b: ad.BETAS[b] * m})
    for p, values in ACTION_SWEEPS.items():
        for v in values:
            data_sweep(p, round(v, 4), param_overrides={p: v}, _is_baseline=(abs(v - BASELINE[p]) < 1e-3))

    df = pd.DataFrame(rows)
    df.to_csv(out_csv, index=False)
    judged = df[df["conclusion_holds"].notna()]
    summary = {
        "seed": args.seed, "n_households": args.n, "status": "descriptive robustness, not hypothesis tests",
        "criteria": {"budget_10000": "C1 |delta vs max_saving| < 0.147 AND C2 beats cost_effective",
                     "no_budget": "C3 beats max_saving AND cost_effective AND C4 |delta vs max_saving| < 0.33"},
        "points_judged": int(len(judged)),
        "points_conclusion_holds": int(judged["conclusion_holds"].sum()),
        "failures": judged[~judged["conclusion_holds"].astype(bool)][
            ["sweep", "value", "setting", "diff_vs_max_saving", "delta_vs_max_saving",
             "p_vs_max_saving", "beats_cost_effective"]].to_dict("records"),
        "holds_by_sweep_and_setting": judged.groupby(["sweep", "setting"])["conclusion_holds"]
            .agg(lambda x: f"{int(x.sum())}/{len(x)}").unstack().fillna("-").to_dict(),
        "range_rel_gain_vs_max_saving": {
            s: [round(float(judged[judged.setting == s]["rel_vs_max_saving"].min()), 4),
                round(float(judged[judged.setting == s]["rel_vs_max_saving"].max()), 4)]
            for s in BUDGETS},
        "range_delta_vs_max_saving": {
            s: [round(float(judged[judged.setting == s]["delta_vs_max_saving"].min()), 4),
                round(float(judged[judged.setting == s]["delta_vs_max_saving"].max()), 4)]
            for s in BUDGETS},
    }
    json.dump(summary, open(ROOT / "results" / "exp4_sensitivity_summary.json", "w"), indent=2, default=str)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sweeps = [s for s in df["sweep"].unique() if s != "budget"]
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), sharey=False)
    for ax, setting in zip(axes, BUDGETS):
        d = df[(df.setting == setting) & (df.sweep != "budget")]
        labels = [f"{r.sweep}={r.value}" for r in d.itertuples()]
        ax.barh(labels, d["rel_vs_max_saving"] * 100,
                color=["#3a7d44" if h else "#c0504d" for h in d["conclusion_holds"]])
        ax.axvline(0, color="k", lw=0.8)
        ax.set_title(f"{setting}: GreenLoop vs max_saving, % realised gain (green = conclusion holds)")
        ax.tick_params(axis="y", labelsize=6)
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "exp4_sensitivity.png", dpi=120)
    print(json.dumps({k: summary[k] for k in ["points_judged", "points_conclusion_holds",
                                              "range_rel_gain_vs_max_saving", "range_delta_vs_max_saving"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
