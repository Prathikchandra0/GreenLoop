"""
Experiment 1b — AUC ceilings for the adoption model  (SPEC §6 addendum)
======================================================================

The stage-5 gate compares the classifier's AUC with two CEILINGS that no
observed-feature model can beat:
  * oracle without noise: ranks pairs by the behavioural model's noise-free
    logit, which uses the HIDDEN traits
  * oracle with noise: ranks pairs by the TRUE probability of each pair
    (hidden traits AND that pair's noise draw) — only the coin flip is left

Both are computed on the VALIDATION split (the test split was used once, in
exp1). exp1 already reports the no-noise oracle on test (0.633). This script
reproduces the stage-5 validation diagnostic and saves it, so figures and
tables can read the ceilings from results/ (written 2026-11-30; the numbers
were first computed on 2026-11-29 and quoted in SPEC §6).

Output: results/exp1_ceilings.json  (exp1_metrics.json is NOT modified)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from greenloop import adoption as ad                       # noqa: E402
from greenloop.actions import load_actions                  # noqa: E402
from greenloop.datagen import generate_population           # noqa: E402
from greenloop.footprint import load_factors                # noqa: E402
from greenloop.quiz import load_bank, simulate_quiz_scores  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    pop = generate_population(args.n, args.seed)
    quiz = simulate_quiz_scores(pop, load_bank(), seed=args.seed)
    params, actions = load_actions()
    pairs = ad.build_pairs(pop, quiz, actions, load_factors(), params)

    # Re-draw the exp1 labels with the same random stream, keeping the noise so the
    # "with noise" oracle can use each pair's true probability.
    rng = np.random.default_rng([args.seed, 5])
    noise = rng.normal(0, ad.NOISE_SD, size=len(pairs))
    u = rng.random(len(pairs))
    z = ad.behavioural_logit(pairs)
    p_true = 1 / (1 + np.exp(-(z + noise)))
    y = (u < p_true).astype(int)
    # Must equal exp1's labels exactly (same function, same stream).
    _, y_exp1 = ad.draw_adoption(pairs, np.random.default_rng([args.seed, 5]))
    assert (y == y_exp1).all()

    split = ad.user_split(pairs["user_id"], args.seed)
    val = pairs["user_id"].isin(split["val"]).to_numpy()
    exp1 = json.load(open(ROOT / "results" / "exp1_metrics.json"))
    out = {
        "seed": args.seed, "split": "validation", "n_validation_pairs": int(val.sum()),
        "oracle_auc_without_noise": round(float(roc_auc_score(y[val], z[val])), 4),
        "oracle_auc_with_noise": round(float(roc_auc_score(y[val], p_true[val])), 4),
        "classifier_validation_auc": exp1["validation_raw"][exp1["chosen_model"]]["roc_auc"],
        "classifier_test_auc": exp1["test_final"]["roc_auc"],
        "oracle_auc_without_noise_test_from_exp1": exp1["reference_oracle_auc_hidden_traits_no_noise"],
    }
    json.dump(out, open(ROOT / "results" / "exp1_ceilings.json", "w"), indent=2)
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
