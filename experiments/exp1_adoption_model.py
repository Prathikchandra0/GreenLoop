"""
Experiment 1 — adoption classifier  (SPEC §6, §9)
=================================================

QUESTION: from OBSERVED information only, how well can we predict whether a
household will adopt an action?

GATE (CLAUDE.md §6, stage 5): test ROC-AUC >= 0.75 on a USER-level held-out
split. If it is below, it is reported as is — the simulation is not tuned.

PROTOCOL (fixed before running)
  1. Population (seed) -> 3-per-topic shuffled quiz scores -> eligible
     (household, CO2 action) pairs.
  2. Labels from the SPEC §6 behavioural model using the HIDDEN traits.
     Only b0 was changed from SPEC (rate target 25-35%); b1..b5 and noise as SPEC.
  3. Split by user 70/15/15.
  4. Fit majority / logistic / HistGradientBoosting on train (default settings).
  5. Choose the model with the best VALIDATION AUC.
  6. Choose calibration (none / Platt / isotonic) by 5-fold cross-fitting
     INSIDE validation (folds grouped by user), lowest Brier wins; then fit it
     on all of validation.
  7. Evaluate on TEST exactly once (one pass, after steps 5-6 are frozen).

Outputs: results/exp1_metrics.json, exp1_roc.csv, exp1_calibration.csv,
         exp1_feature_importance.csv; figures/exp1_adoption.png
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.metrics import (accuracy_score, brier_score_loss, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenloop import adoption as ad                       # noqa: E402
from greenloop.actions import load_actions                  # noqa: E402
from greenloop.datagen import generate_population           # noqa: E402
from greenloop.footprint import load_factors                # noqa: E402
from greenloop.quiz import load_bank, simulate_quiz_scores  # noqa: E402

CAL_METHODS = ["none", "platt", "isotonic"]


def metrics(y, p, threshold=0.5) -> dict:
    """Standard classification metrics; class decisions use p >= threshold."""
    yhat = (p >= threshold).astype(int)
    return {
        "roc_auc": round(float(roc_auc_score(y, p)), 4) if len(set(p)) > 1 else 0.5,
        "brier": round(float(brier_score_loss(y, p)), 4),
        "accuracy": round(float(accuracy_score(y, yhat)), 4),
        "precision": round(float(precision_score(y, yhat, zero_division=0)), 4),
        "recall": round(float(recall_score(y, yhat, zero_division=0)), 4),
        "f1": round(float(f1_score(y, yhat, zero_division=0)), 4),
        "mean_predicted": round(float(np.mean(p)), 4),
        "observed_rate": round(float(np.mean(y)), 4),
    }


def expected_calibration_error(y, p, bins=10) -> float:
    """Average |predicted - observed| over 10 equal-width bins, weighted by bin size."""
    idx = np.minimum((p * bins).astype(int), bins - 1)
    ece = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            ece += m.mean() * abs(p[m].mean() - y[m].mean())
    return round(float(ece), 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)

    # ---- 1. data ----
    pop = generate_population(args.n, args.seed)
    quiz = simulate_quiz_scores(pop, load_bank(), seed=args.seed)
    params, actions = load_actions()
    factors = load_factors()
    pairs = ad.build_pairs(pop, quiz, actions, factors, params)

    # ---- 2. labels (behavioural model, hidden traits) ----
    label_seed = [args.seed, 5]                                  # stage-5 random stream
    _, y_spec = ad.draw_adoption(pairs, np.random.default_rng(label_seed),
                                 {**ad.BETAS, "b0": ad.SPEC_BETA0})
    _, y = ad.draw_adoption(pairs, np.random.default_rng(label_seed), ad.BETAS)
    pairs["adopted"] = y
    rate = float(y.mean())

    # ---- 3. user-level split ----
    split = ad.user_split(pairs["user_id"], args.seed)
    assert not (split["train"] & split["val"] or split["train"] & split["test"]
                or split["val"] & split["test"])
    part = {k: pairs[pairs["user_id"].isin(v)].reset_index(drop=True) for k, v in split.items()}
    X = {k: ad.feature_matrix(v) for k, v in part.items()}
    Y = {k: v["adopted"].to_numpy() for k, v in part.items()}

    # ---- 4. fit on train ----
    models = ad.make_models(args.seed)
    for m in models.values():
        m.fit(X["train"], Y["train"])

    # ---- 5. model selection on validation ----
    p_val_raw = {name: m.predict_proba(X["val"])[:, 1] for name, m in models.items()}
    val_raw = {name: metrics(Y["val"], p) for name, p in p_val_raw.items()}
    chosen = max(models, key=lambda n: val_raw[n]["roc_auc"])

    # ---- 6. calibration choice by cross-fitting inside validation ----
    groups = part["val"]["user_id"].to_numpy()
    pv = p_val_raw[chosen]
    cross_fit = {meth: np.zeros_like(pv) for meth in CAL_METHODS}
    for tr, te in GroupKFold(n_splits=5).split(pv, Y["val"], groups):
        for meth in CAL_METHODS:
            cal = ad.Calibrator(meth).fit(pv[tr], Y["val"][tr])
            cross_fit[meth][te] = cal.transform(pv[te])
    cal_choice_brier = {meth: round(float(brier_score_loss(Y["val"], cross_fit[meth])), 5)
                        for meth in CAL_METHODS}
    cal_method = min(CAL_METHODS, key=lambda m: cal_choice_brier[m])
    calibrator = ad.Calibrator(cal_method).fit(pv, Y["val"])
    final = ad.AdoptionModel(models[chosen], calibrator, f"{chosen}+{cal_method}")

    # ---- 7. THE SINGLE TEST PASS (selection above is frozen) ----
    p_test_raw = {name: m.predict_proba(X["test"])[:, 1] for name, m in models.items()}
    p_test_final = calibrator.transform(p_test_raw[chosen])
    test_raw = {name: metrics(Y["test"], p) for name, p in p_test_raw.items()}
    test_final = metrics(Y["test"], p_test_final)
    # Reference only (NOT a model): the behavioural model's own noise-free logit,
    # which uses the hidden traits. Shows the best AUC any observed-feature model
    # could hope for, given the noise term.
    oracle_auc = round(float(roc_auc_score(Y["test"], ad.behavioural_logit(part["test"]))), 4)
    cm = confusion_matrix(Y["test"], (p_test_final >= 0.5).astype(int)).tolist()
    fpr, tpr, _ = roc_curve(Y["test"], p_test_final)

    calib_rows = []
    for label, p in [("test_before", p_test_raw[chosen]), ("test_after", p_test_final),
                     ("val_before", pv), ("val_after_crossfit", cross_fit[cal_method])]:
        frac_pos, mean_pred = calibration_curve(Y["test"] if label.startswith("test") else Y["val"],
                                                p, n_bins=10, strategy="uniform")
        for fp_, mp_ in zip(frac_pos, mean_pred):
            calib_rows.append({"set": label, "mean_predicted": round(float(mp_), 4),
                               "observed_rate": round(float(fp_), 4)})

    # ---- feature importance (validation set, so the test pass stays single) ----
    imp = permutation_importance(models[chosen], X["val"], Y["val"], scoring="roc_auc",
                                 n_repeats=5, random_state=args.seed)
    importance = pd.DataFrame({"feature": X["val"].columns,
                               "auc_drop_mean": imp.importances_mean.round(5),
                               "auc_drop_std": imp.importances_std.round(5)}
                              ).sort_values("auc_drop_mean", ascending=False)
    logit_coef = pd.Series(models["logistic"][-1].coef_[0], index=X["train"].columns).round(4)

    out = {
        "seed": args.seed,
        "n_pairs": int(len(pairs)), "n_users": int(pairs["user_id"].nunique()),
        "n_actions": int(pairs["action_id"].nunique()),
        "split_users": {k: len(v) for k, v in split.items()},
        "split_pairs": {k: int(len(v)) for k, v in part.items()},
        "beta0_adjustment": {
            "spec_beta0": ad.SPEC_BETA0, "rate_at_spec_beta0": round(float(y_spec.mean()), 4),
            "used_beta0": ad.BETAS["b0"], "rate_at_used_beta0": round(rate, 4),
            "target_range": list(ad.TARGET_RATE),
            "method": "bisection on b0 only (solve_beta0, target 0.30); b1..b5 and noise unchanged",
        },
        "betas_used": ad.BETAS, "noise_sd": ad.NOISE_SD,
        "adoption_rate_by_action": pairs.groupby("action_id")["adopted"].mean().round(3).to_dict(),
        "validation_raw": val_raw,
        "chosen_model": chosen,
        "calibration_choice_val_crossfit_brier": cal_choice_brier,
        "chosen_calibration": cal_method,
        "validation_ece": {"before": expected_calibration_error(Y["val"], pv),
                           "after_crossfit": expected_calibration_error(Y["val"], cross_fit[cal_method])},
        "test_raw": test_raw,
        "test_final": test_final,
        "test_brier_before_after": {"before": test_raw[chosen]["brier"], "after": test_final["brier"]},
        "test_ece_before_after": {"before": expected_calibration_error(Y["test"], p_test_raw[chosen]),
                                  "after": expected_calibration_error(Y["test"], p_test_final)},
        "test_confusion_matrix_at_0.5": {"rows=true [0,1], cols=pred [0,1]": cm},
        "reference_oracle_auc_hidden_traits_no_noise": oracle_auc,
        "gate_auc_threshold": 0.75,
        "gate_passed": bool(test_final["roc_auc"] >= 0.75),
        "logistic_coefficients_standardised": logit_coef.to_dict(),
    }
    json.dump(out, open(ROOT / "results" / "exp1_metrics.json", "w"), indent=2)
    pd.DataFrame({"fpr": fpr.round(5), "tpr": tpr.round(5)}).to_csv(ROOT / "results" / "exp1_roc.csv", index=False)
    pd.DataFrame(calib_rows).to_csv(ROOT / "results" / "exp1_calibration.csv", index=False)
    importance.to_csv(ROOT / "results" / "exp1_feature_importance.csv", index=False)

    # ---- quick figure ----
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cal = pd.DataFrame(calib_rows)
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.5))
    ax[0].plot(fpr, tpr, label=f"{final.name} AUC={test_final['roc_auc']:.3f}")
    ax[0].plot([0, 1], [0, 1], "k--", lw=0.8); ax[0].set_title("ROC (test)"); ax[0].legend()
    for s, st in [("test_before", "o-"), ("test_after", "s-")]:
        c = cal[cal.set == s]; ax[1].plot(c.mean_predicted, c.observed_rate, st, label=s)
    ax[1].plot([0, 1], [0, 1], "k--", lw=0.8); ax[1].set_title("Calibration (test)"); ax[1].legend()
    top = importance.head(12)[::-1]
    ax[2].barh(top.feature, top.auc_drop_mean); ax[2].set_title("Permutation importance (val, AUC drop)")
    fig.tight_layout(); fig.savefig(ROOT / "figures" / "exp1_adoption.png", dpi=120)

    print(f"pairs={len(pairs)}  users={pairs.user_id.nunique()}  adoption rate={rate:.3f} "
          f"(at SPEC b0 {y_spec.mean():.3f})")
    print("validation AUC:", {k: v['roc_auc'] for k, v in val_raw.items()}, "-> chosen", chosen)
    print("calibration (val cross-fit Brier):", cal_choice_brier, "-> chosen", cal_method)
    print("TEST:", {k: v['roc_auc'] for k, v in test_raw.items()}, "final", test_final)
    print("test Brier before/after:", out["test_brier_before_after"], " ECE:", out["test_ece_before_after"])
    print("oracle AUC (hidden traits, no noise):", oracle_auc)
    print(f"GATE: test AUC {test_final['roc_auc']:.3f} vs 0.75 -> {'PASS' if out['gate_passed'] else 'FAIL'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
