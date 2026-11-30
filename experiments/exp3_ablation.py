"""
Experiment 3 — ablation of the GreenLoop score  (SPEC §9, H2 in §0, Addendum B)
===============================================================================

QUESTION (H2, pre-registered): does the knowledge term g(k) add realised
saving beyond saving x P_adopt alone?

VARIANTS (each removes one or both terms of the score)
    max_saving       saving                      (= neither term)
    saving_x_padopt  saving x P_adopt            (no knowledge term)
    saving_x_gk      saving x g(k)               (no adoption term)
    greenloop        saving x P_adopt x g(k)     (full score)

H2 = greenloop vs saving_x_padopt, same decision rule as H1 (Addendum A item 10).

SETTINGS (Addendum B): budget Rs 10,000 as planned, then repeated with no
budget. Everything else exactly as exp2 (shared harness greenloop/evaluation.py).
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

VARIANTS = ["max_saving", "saving_x_padopt", "saving_x_gk", "greenloop"]
SETTINGS = {"budget_10000": 10_000, "no_budget": np.inf}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    data = ev.prepare(args.seed, args.n)
    all_rows, out = [], {"seed": args.seed, "n_households": args.n, "reps": data["reps"],
                         "variants": VARIANTS, "settings": {}}
    for name, budget in SETTINGS.items():
        per_user = ev.run(data, VARIANTS, budget=budget)
        per_user.insert(0, "setting", name)
        all_rows.append(per_user)
        comps = {f"greenloop_vs_{v}": ev.compare(per_user, "greenloop", v) for v in VARIANTS[:-1]}
        comps["saving_x_padopt_vs_max_saving"] = ev.compare(per_user, "saving_x_padopt", "max_saving")
        comps["saving_x_gk_vs_max_saving"] = ev.compare(per_user, "saving_x_gk", "max_saving")
        h2 = comps["greenloop_vs_saving_x_padopt"]
        out["settings"][name] = {
            "budget_inr": "none" if np.isinf(budget) else budget,
            "strategies": ev.summarise(per_user),
            "comparisons": comps,
            "H2_supported": ev.decide(h2),
        }

    # Reproducibility check: at Rs 10,000, max_saving and greenloop must match exp2 exactly.
    exp2 = pd.read_csv(ROOT / "results" / "exp2_per_user.csv")
    mine = all_rows[0]
    for s in ["max_saving", "greenloop"]:
        a = exp2[exp2.strategy == s].set_index("user_id")[["actions", "realised_kg", "theoretical_kg"]]
        b = mine[mine.strategy == s].set_index("user_id")[["actions", "realised_kg", "theoretical_kg"]]
        pd.testing.assert_frame_equal(a.sort_index(), b.sort_index(), check_exact=True)
    out["reproduces_exp2_at_budget_10000"] = True

    pd.concat(all_rows).to_csv(ROOT / "results" / "exp3_per_user.csv", index=False)
    json.dump(out, open(ROOT / "results" / "exp3_ablation_summary.json", "w"), indent=2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)
    for axis, (name, res) in zip(ax, out["settings"].items()):
        means = [res["strategies"][v]["mean_realised_kg"] for v in VARIANTS]
        err = [m - res["strategies"][v]["ci95_realised"][0] for m, v in zip(means, VARIANTS)]
        axis.bar(VARIANTS, means, yerr=err, capsize=4, color=["#c0504d", "#4a6fa5", "#d9a441", "#3a7d44"])
        axis.set_title(f"Ablation, {name}: mean realised kg/yr (95% CI)")
        axis.tick_params(axis="x", rotation=20)
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "exp3_ablation.png", dpi=120)

    for name, res in out["settings"].items():
        print(f"--- {name} ---")
        for v in VARIANTS:
            s = res["strategies"][v]
            print(f"  {v:16s} realised {s['mean_realised_kg']:8.2f} {s['ci95_realised']}  theoretical {s['mean_theoretical_kg']:8.2f}")
        for k, c in res["comparisons"].items():
            print(f"  {k:34s} diff {c['mean_difference_kg']:7.2f} {c['ci95_difference']} p={c['wilcoxon_p_two_sided']:.3g} "
                  f"delta={c['cliffs_delta']:.3f} ({c['cliffs_magnitude']}) same-set {c['share_identical_recommendation_sets']:.3f}")
        print("  H2 supported:", res["H2_supported"])
    print("reproduces exp2 at Rs 10,000:", out["reproduces_exp2_at_budget_10000"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
