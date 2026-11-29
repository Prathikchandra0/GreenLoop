"""
Experiment 2 — strategy comparison: THE headline result  (SPEC §7, §9, Addendum A)
=================================================================================

QUESTION (H1, pre-registered in SPEC §0): does ranking by expected realised
saving (GreenLoop) produce more REALISED CO2 reduction than ranking by paper
saving (max_saving) or by saving per rupee (cost_effective)?

PROTOCOL — fixed in SPEC §0 Addendum A before this script existed
  * Same 2,000 households, same eligible CO2 actions, same constraints for
    every strategy: K=5, budget Rs 10,000, effort cap 12, per-domain cap, excludes.
  * P_adopt (GreenLoop's belief) is out-of-sample: 5-fold user-level cross-fitting.
  * Ground truth: R=30 fresh draws from the behavioural model, with common
    random numbers (one pair gets the same luck under every strategy).
  * realised   = sum of savings of ADOPTED recommended actions (domain-capped)
    theoretical = sum of savings of ALL recommended actions (domain-capped)
  * H1 supported only if GreenLoop beats BOTH max_saving and cost_effective with
    two-sided Wilcoxon p < 0.05; effect size Cliff's delta (Romano et al. 2006).

This is the CLAUDE.md stage-6 hard checkpoint: whatever the result, stop and report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, wilcoxon
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenloop import adoption as ad                       # noqa: E402
from greenloop import recommender as rec                    # noqa: E402
from greenloop.actions import co2_actions, load_actions     # noqa: E402
from greenloop.datagen import generate_population           # noqa: E402
from greenloop.footprint import DOMAINS, load_factors       # noqa: E402
from greenloop.quiz import load_bank, simulate_quiz_scores  # noqa: E402

N_REPS = 30
NEVER_AFFORDABLE = {"E3", "T4", "E4", "E6", "A3"}          # each costs more than Rs 10,000


def cliffs_delta(x, y) -> float:
    """
    Cliff's delta: P(x > y) - P(x < y) over all pairs of households.
    Computed from the Mann-Whitney U statistic: delta = 2U/(n*m) - 1.
    """
    u = mannwhitneyu(x, y, alternative="two-sided").statistic
    return float(2 * u / (len(x) * len(y)) - 1)


def magnitude(d: float) -> str:
    """Romano et al. (2006) thresholds, fixed in Addendum A."""
    d = abs(d)
    return "negligible" if d < 0.147 else "small" if d < 0.33 else "medium" if d < 0.474 else "large"


def ci95(v) -> list:
    """Normal-approximation 95% confidence interval of a mean over households."""
    v = np.asarray(v, dtype=float)
    half = 1.96 * v.std(ddof=1) / np.sqrt(len(v))
    return [round(float(v.mean() - half), 2), round(float(v.mean() + half), 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--reps", type=int, default=N_REPS)
    args = ap.parse_args()
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)

    # ---- data: identical to exp1 ----
    pop = generate_population(args.n, args.seed)
    quiz = simulate_quiz_scores(pop, load_bank(), seed=args.seed)
    params, actions = load_actions()
    factors = load_factors()
    pairs = ad.build_pairs(pop, quiz, actions, factors, params)
    acts = {a["id"]: a for a in co2_actions(actions)}
    pairs["domain"] = pairs["action_id"].map(lambda i: acts[i]["domain"])
    excludes = {i: a.get("excludes", []) for i, a in acts.items()}

    # ---- training labels = the exp1 label draw; P_adopt cross-fitted ----
    _, labels = ad.draw_adoption(pairs, np.random.default_rng([args.seed, 5]))
    pairs["p_adopt"] = ad.crossfit_p_adopt(pairs, labels, args.seed)
    oof_auc = round(float(roc_auc_score(labels, pairs["p_adopt"])), 4)

    # ---- ground truth: R draws with common random numbers ----
    crn = np.random.default_rng([args.seed, 6])
    z = ad.behavioural_logit(pairs)                                   # noise-free part
    noise = crn.normal(0, ad.NOISE_SD, size=(len(pairs), args.reps))  # one column per repetition
    coin = crn.random((len(pairs), args.reps))
    adopted = coin < 1 / (1 + np.exp(-(z[:, None] + noise)))         # True = adopted in that rep

    rng_random = np.random.default_rng([args.seed, 8])                # for the random strategy
    rows = []
    for uid, cands in pairs.groupby("user_id", sort=True):
        fp = {d: float(cands.iloc[0][f"fp_{d}"]) for d in DOMAINS}
        saving = dict(zip(cands["action_id"], cands["saving_kg"]))
        domain = dict(zip(cands["action_id"], cands["domain"]))
        pos = dict(zip(cands["action_id"], cands.index))               # row in `adopted`
        for strat in rec.STRATEGIES:
            chosen = rec.select(cands.reset_index(drop=True), fp, strat, excludes, rng_random)
            theo = rec.capped_total({a: saving[a] for a in chosen}, domain, fp)
            real = [rec.capped_total({a: saving[a] for a in chosen if adopted[pos[a], r]}, domain, fp)
                    for r in range(args.reps)]
            rows.append({
                "user_id": uid, "strategy": strat, "n_recommended": len(chosen),
                "cost_inr": float(sum(acts[a]["cost_inr"] for a in chosen)),
                "effort": float(sum(acts[a]["effort"] for a in chosen)),
                "theoretical_kg": theo, "realised_kg": float(np.mean(real)),
                "realised_sd_over_reps": float(np.std(real)),
                "adoption_share": float(np.mean([adopted[pos[a], :].mean() for a in chosen])) if chosen else 0.0,
                "actions": " ".join(chosen),
            })
    per_user = pd.DataFrame(rows)
    per_user.to_csv(ROOT / "results" / "exp2_per_user.csv", index=False)

    # Sanity: no strategy can ever pick an action that costs more than the budget.
    picked = set(" ".join(per_user["actions"]).split())
    assert not picked & NEVER_AFFORDABLE, picked & NEVER_AFFORDABLE

    wide = per_user.pivot(index="user_id", columns="strategy", values="realised_kg")
    summary = {}
    for strat in rec.STRATEGIES:
        d = per_user[per_user.strategy == strat]
        freq = pd.Series(" ".join(d["actions"]).split()).value_counts(normalize=False)
        summary[strat] = {
            "mean_realised_kg": round(float(d.realised_kg.mean()), 2),
            "ci95_realised": ci95(d.realised_kg),
            "median_realised_kg": round(float(d.realised_kg.median()), 2),
            "mean_theoretical_kg": round(float(d.theoretical_kg.mean()), 2),
            "ci95_theoretical": ci95(d.theoretical_kg),
            "realised_over_theoretical": round(float(d.realised_kg.sum() / d.theoretical_kg.sum()), 4),
            "gap_theoretical_minus_realised_kg": round(float((d.theoretical_kg - d.realised_kg).mean()), 2),
            "mean_adoption_share_of_recommended": round(float(d.adoption_share.mean()), 4),
            "mean_n_recommended": round(float(d.n_recommended.mean()), 3),
            "mean_cost_inr": round(float(d.cost_inr.mean()), 1),
            "mean_effort": round(float(d.effort.mean()), 2),
            "top_actions_share_of_households": (freq / len(d)).round(3).head(10).to_dict(),
        }

    comparisons = {}
    for base in ["max_saving", "cost_effective", "random"]:
        diff = wide["greenloop"] - wide[base]
        w = wilcoxon(wide["greenloop"], wide[base], alternative="two-sided")
        delta = cliffs_delta(wide["greenloop"].to_numpy(), wide[base].to_numpy())
        comparisons[f"greenloop_vs_{base}"] = {
            "mean_difference_kg": round(float(diff.mean()), 2),
            "ci95_difference": ci95(diff),
            "relative_difference": round(float(diff.mean() / wide[base].mean()), 4),
            "wilcoxon_statistic": float(w.statistic), "wilcoxon_p_two_sided": float(w.pvalue),
            "cliffs_delta": round(delta, 4), "cliffs_magnitude": magnitude(delta),
            "share_households_greenloop_higher": round(float((diff > 0).mean()), 4),
            "share_households_equal": round(float((diff == 0).mean()), 4),
        }

    h1 = {b: comparisons[f"greenloop_vs_{b}"]["mean_difference_kg"] > 0
          and comparisons[f"greenloop_vs_{b}"]["wilcoxon_p_two_sided"] < 0.05
          for b in ["max_saving", "cost_effective"]}
    out = {
        "seed": args.seed, "n_households": int(wide.shape[0]), "monte_carlo_reps": args.reps,
        "constraints": {"K": rec.K_ACTIONS, "budget_inr": rec.BUDGET_INR,
                        "effort_cap": rec.EFFORT_CAP, "k_floor": rec.K_FLOOR},
        "p_adopt_out_of_fold_auc_vs_training_labels": oof_auc,
        "never_affordable_actions_check": sorted(NEVER_AFFORDABLE),
        "strategies": summary,
        "comparisons": comparisons,
        "H1": {"beats_max_saving": bool(h1["max_saving"]),
               "beats_cost_effective": bool(h1["cost_effective"]),
               "supported": bool(all(h1.values())),
               "rule": "GreenLoop mean realised > baseline AND two-sided Wilcoxon p < 0.05, for BOTH max_saving and cost_effective (SPEC §0 Addendum A item 10)"},
    }
    json.dump(out, open(ROOT / "results" / "exp2_summary.json", "w"), indent=2)

    # ---- quick figure ----
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    names = rec.STRATEGIES
    real = [summary[s]["mean_realised_kg"] for s in names]
    err = [summary[s]["mean_realised_kg"] - summary[s]["ci95_realised"][0] for s in names]
    ax[0].bar(names, real, yerr=err, capsize=5, color=["#999", "#c0504d", "#d9a441", "#3a7d44"])
    ax[0].set_title("Mean realised saving per household (kg CO2e/yr, 95% CI)")
    x = np.arange(len(names))
    ax[1].bar(x - 0.2, [summary[s]["mean_theoretical_kg"] for s in names], 0.4, label="theoretical")
    ax[1].bar(x + 0.2, real, 0.4, label="realised")
    ax[1].set_xticks(x, names); ax[1].legend(); ax[1].set_title("Theoretical vs realised")
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "exp2_strategies.png", dpi=120)

    print(f"households={wide.shape[0]}  reps={args.reps}  P_adopt OOF AUC={oof_auc}")
    for s in names:
        v = summary[s]
        print(f"{s:15s} realised {v['mean_realised_kg']:7.2f} {v['ci95_realised']}  "
              f"theoretical {v['mean_theoretical_kg']:7.2f}  ratio {v['realised_over_theoretical']:.3f}  "
              f"adopt {v['mean_adoption_share_of_recommended']:.3f}  n {v['mean_n_recommended']:.2f}")
    for k, v in comparisons.items():
        print(f"{k:32s} diff {v['mean_difference_kg']:7.2f} {v['ci95_difference']}  "
              f"p={v['wilcoxon_p_two_sided']:.3g}  delta={v['cliffs_delta']:.3f} ({v['cliffs_magnitude']})  "
              f"higher {v['share_households_greenloop_higher']:.3f}")
    print("H1:", out["H1"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
