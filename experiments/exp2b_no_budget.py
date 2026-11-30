"""
Experiment 2b — no-budget strategy comparison  (SECONDARY: H3, H3b, Addendum B)
==============================================================================

H3 and H3b are SECONDARY hypotheses written AFTER the primary hypothesis H1
failed (SPEC §0 Addendum B). The paper must say so; H1 stays the primary result.

  H3   no budget (B = infinity), K=5, E=12, domain caps and excludes unchanged:
       GreenLoop beats max_saving AND cost_effective (same rule as H1).
  H3b  H3 with E3 (rooftop solar) removed from the catalogue.
       (P_adopt is not refit; E3 is simply no longer a candidate.)

EXPLORATORY ONLY — NOT A HYPOTHESIS:
  'greenloop_true_p' ranks with the TRUE average adoption probability from the
  behavioural model instead of the classifier's P_adopt, in both budget
  settings. It shows whether the weak classifier limits GreenLoop's gain. No
  real system could do this — the true probability is unknowable.

Protocol identical to exp2 (shared harness greenloop/evaluation.py).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenloop import evaluation as ev      # noqa: E402

FOUR = ["random", "max_saving", "cost_effective", "greenloop"]
RUNS = {
    # name: (budget, dropped actions, strategies)
    "no_budget": (np.inf, (), FOUR + ["greenloop_true_p"]),                 # H3 + exploratory
    "no_budget_without_E3": (np.inf, ("E3",), FOUR),                        # H3b
    "budget_10000_exploratory": (10_000, (), ["max_saving", "cost_effective",
                                              "greenloop", "greenloop_true_p"]),  # exploratory only
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    data = ev.prepare(args.seed, args.n)
    out = {"seed": args.seed, "n_households": args.n, "reps": data["reps"],
           "status": "H3/H3b are SECONDARY hypotheses registered after H1 failed (SPEC §0 Addendum B); "
                     "greenloop_true_p is EXPLORATORY, not a hypothesis", "runs": {}}
    rows = []
    for name, (budget, drop, strategies) in RUNS.items():
        per_user = ev.run(data, strategies, budget=budget, drop_actions=drop)
        per_user.insert(0, "run", name)
        rows.append(per_user)
        comps = {}
        for base in ["max_saving", "cost_effective", "random"]:
            if base in strategies:
                comps[f"greenloop_vs_{base}"] = ev.compare(per_user, "greenloop", base)
        if "greenloop_true_p" in strategies:
            for base in ["greenloop", "max_saving", "cost_effective"]:
                comps[f"EXPLORATORY_greenloop_true_p_vs_{base}"] = ev.compare(per_user, "greenloop_true_p", base)
        res = {"budget_inr": "none" if np.isinf(budget) else budget, "dropped_actions": list(drop),
               "strategies": ev.summarise(per_user), "comparisons": comps}
        if name in ("no_budget", "no_budget_without_E3"):
            label = "H3" if name == "no_budget" else "H3b"
            beats = {b: ev.decide(comps[f"greenloop_vs_{b}"]) for b in ["max_saving", "cost_effective"]}
            res[label] = {"beats_max_saving": beats["max_saving"],
                          "beats_cost_effective": beats["cost_effective"],
                          "supported": all(beats.values())}
        out["runs"][name] = res

    # Reproducibility check: at Rs 10,000, max_saving / cost_effective / greenloop equal exp2.
    exp2 = pd.read_csv(ROOT / "results" / "exp2_per_user.csv")
    mine = rows[2]
    for s in ["max_saving", "cost_effective", "greenloop"]:
        a = exp2[exp2.strategy == s].set_index("user_id")[["actions", "realised_kg"]]
        b = mine[mine.strategy == s].set_index("user_id")[["actions", "realised_kg"]]
        pd.testing.assert_frame_equal(a.sort_index(), b.sort_index(), check_exact=True)
    out["reproduces_exp2_at_budget_10000"] = True

    pd.concat(rows).to_csv(ROOT / "results" / "exp2b_per_user.csv", index=False)
    json.dump(out, open(ROOT / "results" / "exp2b_no_budget_summary.json", "w"), indent=2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
    for axis, (name, res) in zip(ax, out["runs"].items()):
        names = list(res["strategies"])
        means = [res["strategies"][s]["mean_realised_kg"] for s in names]
        err = [m - res["strategies"][s]["ci95_realised"][0] for m, s in zip(means, names)]
        axis.bar(names, means, yerr=err, capsize=4)
        axis.set_title(f"{name}: mean realised kg/yr"); axis.tick_params(axis="x", rotation=25)
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "exp2b_no_budget.png", dpi=120)

    for name, res in out["runs"].items():
        print(f"--- {name} ---")
        for s, v in res["strategies"].items():
            print(f"  {s:18s} realised {v['mean_realised_kg']:8.2f} {v['ci95_realised']}  theoretical "
                  f"{v['mean_theoretical_kg']:8.2f}  ratio {v['realised_over_theoretical']:.3f}  "
                  f"top {list(v['top_actions_share_of_households'].items())[:3]}")
        for k, c in res["comparisons"].items():
            print(f"  {k:46s} diff {c['mean_difference_kg']:8.2f} {c['ci95_difference']} p={c['wilcoxon_p_two_sided']:.3g} "
                  f"delta={c['cliffs_delta']:.3f} ({c['cliffs_magnitude']}) a-higher {c['share_households_a_higher']:.3f}")
        for h in ("H3", "H3b"):
            if h in res:
                print(f"  {h}:", res[h])
    print("reproduces exp2 at Rs 10,000:", out["reproduces_exp2_at_budget_10000"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
