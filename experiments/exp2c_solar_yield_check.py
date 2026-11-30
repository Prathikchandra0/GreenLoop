"""
Experiment 2c — does the solar-yield assumption change H3 / H3b?  (DESCRIPTIVE)
==============================================================================

Action E3 (3 kW rooftop solar) assumes 1,600 kWh per kWp per year. The source
first cited for it did not contain that figure. The official MNRE consumer FAQ
says a 1 kWp plant "can generate 4 to 5.5 units in a day" ON A CLEAR SUNNY DAY,
i.e. at most 1,460-2,008 kWh/yr if every day were clear; the true annual
average is likely lower.

This script reruns the exp2b no-budget comparison (the only setting where E3
can be chosen) with the yield set to:
    1,200  extra point below the MNRE clear-day range (cloudy days, losses)
    1,460  4 kWh/kWp/day x 365  (MNRE clear-day lower end)
    1,600  the value used in the main results (reproduction check)
    2,000  ~5.5 kWh/kWp/day x 365 (MNRE clear-day upper end)
Everything else is exactly the exp2 protocol (shared harness). The main
results files are NOT changed; output goes to results/exp2c_solar_yield_check.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenloop import evaluation as ev      # noqa: E402

YIELDS = [1200, 1460, 1600, 2000]
STRATS = ["max_saving", "cost_effective", "greenloop"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    with open(ROOT / "results" / "exp2b_no_budget_summary.json", encoding="utf-8") as f:
        main_runs = json.load(f)["runs"]
    out = {"seed": args.seed, "status": "descriptive sensitivity check, not a hypothesis test",
           "source_note": "MNRE FAQ: 4-5.5 kWh per kWp per day on a clear sunny day", "yields": {}}
    for y in YIELDS:
        data = ev.prepare(args.seed, args.n, param_overrides={"solar_kwh_per_kwp_year": y})
        res = {}
        for run, drop, label in [("no_budget", (), "H3"), ("no_budget_without_E3", ("E3",), "H3b")]:
            pu = ev.run(data, STRATS, budget=np.inf, drop_actions=drop)
            ms, ce = ev.compare(pu, "greenloop", "max_saving"), ev.compare(pu, "greenloop", "cost_effective")
            means = pu.groupby("strategy")["realised_kg"].mean()
            e3_share = float(pu[pu.strategy == "max_saving"]["actions"].str.split().map(lambda a: "E3" in a).mean())
            res[run] = {
                "mean_realised": {s: round(float(means[s]), 2) for s in STRATS},
                "diff_vs_max_saving": ms["mean_difference_kg"], "rel_vs_max_saving": ms["relative_difference"],
                "delta_vs_max_saving": ms["cliffs_delta"], "magnitude_vs_max_saving": ms["cliffs_magnitude"],
                "p_vs_max_saving": ms["wilcoxon_p_two_sided"],
                "diff_vs_cost_effective": ce["mean_difference_kg"], "delta_vs_cost_effective": ce["cliffs_delta"],
                f"{label}_supported_by_rule": bool(ev.decide(ms) and ev.decide(ce)),
                "share_max_saving_plans_with_E3": round(e3_share, 4),
            }
        out["yields"][str(y)] = res
        print(f"yield {y}: H3 {res['no_budget']['H3_supported_by_rule']} "
              f"(+{100 * res['no_budget']['rel_vs_max_saving']:.1f}%, d={res['no_budget']['delta_vs_max_saving']:.3f}); "
              f"H3b {res['no_budget_without_E3']['H3b_supported_by_rule']} "
              f"(+{100 * res['no_budget_without_E3']['rel_vs_max_saving']:.1f}%, "
              f"d={res['no_budget_without_E3']['delta_vs_max_saving']:.3f}); "
              f"E3 in {100 * res['no_budget']['share_max_saving_plans_with_E3']:.1f}% of max-saving plans", flush=True)

    # Reproduction check: at 1,600 the numbers must equal the main exp2b results.
    for run in ["no_budget", "no_budget_without_E3"]:
        for s in STRATS:
            assert abs(out["yields"]["1600"][run]["mean_realised"][s]
                       - main_runs[run]["strategies"][s]["mean_realised_kg"]) < 0.005, (run, s)
    out["reproduces_exp2b_at_1600"] = True
    with open(ROOT / "results" / "exp2c_solar_yield_check.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("reproduces exp2b at 1,600:", True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
