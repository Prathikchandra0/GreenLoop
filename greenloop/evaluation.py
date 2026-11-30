"""
GreenLoop — shared evaluation harness for the strategy experiments
==================================================================

exp2 (H1), exp3 (H2 ablation) and exp2b (H3/H3b, exploratory oracle) must all
use EXACTLY the same protocol (SPEC §0 Addendum A). This module holds that
protocol once:

    prepare()   same households, same eligible pairs, same cross-fitted P_adopt,
                same 30 ground-truth draws (common random numbers)
    run()       greedy selection for a list of strategies under given limits,
                then theoretical and realised (domain-capped) saving per household
    compare()   Wilcoxon signed-rank (two-sided) + Cliff's delta + CI + win share
    decide()    the pre-registered rule: higher mean AND p < 0.05

It reproduces exp2's numbers exactly at B = Rs 10,000 (checked by the
experiment scripts against results/exp2_per_user.csv).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, wilcoxon

from greenloop import adoption as ad
from greenloop import recommender as rec
from greenloop.actions import co2_actions, load_actions
from greenloop.datagen import generate_population
from greenloop.footprint import DOMAINS, load_factors
from greenloop.quiz import load_bank, simulate_quiz_scores

N_REPS = 30
N_TRUE_P_DRAWS = 200      # noise draws used to average the true adoption probability


def prepare(seed: int = 42, n: int = 2000, reps: int = N_REPS,
            betas: dict | None = None, noise_sd: float | None = None,
            param_overrides: dict | None = None) -> dict:
    """
    Build everything the strategy experiments share. With the defaults this is
    identical to exp2's setup. The optional arguments exist ONLY for the stage 8
    sensitivity sweep (exp4):
      betas           behavioural-model coefficients (default adoption.BETAS)
      noise_sd        behavioural-model noise sigma (default adoption.NOISE_SD)
      param_overrides {actions.yaml parameter: new value}
    """
    betas = ad.BETAS if betas is None else betas
    noise_sd = ad.NOISE_SD if noise_sd is None else noise_sd
    pop = generate_population(n, seed)
    quiz = simulate_quiz_scores(pop, load_bank(), seed=seed)
    params, actions = load_actions()
    if param_overrides:
        unknown = set(param_overrides) - set(params)
        assert not unknown, f"unknown actions.yaml parameter(s): {unknown}"
        params = {**params, **param_overrides}
    factors = load_factors()
    pairs = ad.build_pairs(pop, quiz, actions, factors, params)
    acts = {a["id"]: a for a in co2_actions(actions)}
    pairs["domain"] = pairs["action_id"].map(lambda i: acts[i]["domain"])
    excludes = {i: a.get("excludes", []) for i, a in acts.items()}

    # Training labels = exp1's draw; P_adopt is cross-fitted (Addendum A item 5).
    _, labels = ad.draw_adoption(pairs, np.random.default_rng([seed, 5]), betas, noise_sd)
    pairs["p_adopt"] = ad.crossfit_p_adopt(pairs, labels, seed)

    # Ground truth: R draws, common random numbers (Addendum A item 6).
    crn = np.random.default_rng([seed, 6])
    z = ad.behavioural_logit(pairs, betas)
    noise = crn.normal(0, noise_sd, size=(len(pairs), reps))
    coin = crn.random((len(pairs), reps))
    adopted = coin < 1 / (1 + np.exp(-(z[:, None] + noise)))

    # EXPLORATORY oracle input: each pair's TRUE average adoption chance, i.e. the
    # behavioural formula averaged over its noise. Uses its own random stream, so
    # it is independent of the 30 outcome draws above.
    extra = np.random.default_rng([seed, 12]).normal(0, noise_sd, size=(len(pairs), N_TRUE_P_DRAWS))
    pairs["p_true"] = (1 / (1 + np.exp(-(z[:, None] + extra)))).mean(axis=1)

    return {"seed": seed, "reps": reps, "pairs": pairs, "acts": acts,
            "excludes": excludes, "adopted": adopted,
            "training_adoption_rate": float(labels.mean())}


def run(data: dict, strategies: list, budget: float = rec.BUDGET_INR,
        drop_actions: tuple = (), random_seed_stream: int = 8,
        k: int = rec.K_ACTIONS, k_floor: float = rec.K_FLOOR,
        effort_cap: float = rec.EFFORT_CAP) -> pd.DataFrame:
    """
    For every household and strategy: choose actions greedily under K, budget,
    effort cap, excludes and domain cap; return theoretical and realised saving.

    drop_actions: action ids removed from the catalogue (e.g. ("E3",) for H3b).
    The pairs' P_adopt values are NOT refit when an action is dropped.
    """
    pairs, acts, adopted, reps = data["pairs"], data["acts"], data["adopted"], data["reps"]
    rng_random = np.random.default_rng([data["seed"], random_seed_stream])   # only 'random' uses it
    rows = []
    for uid, cands in pairs.groupby("user_id", sort=True):
        if drop_actions:
            cands = cands[~cands["action_id"].isin(drop_actions)]
        fp = {d: float(cands.iloc[0][f"fp_{d}"]) for d in DOMAINS}
        saving = dict(zip(cands["action_id"], cands["saving_kg"]))
        domain = dict(zip(cands["action_id"], cands["domain"]))
        pos = dict(zip(cands["action_id"], cands.index))                   # row in `adopted`
        for strat in strategies:
            chosen = rec.select(cands.reset_index(drop=True), fp, strat, data["excludes"],
                                rng_random, budget=budget, k=k, k_floor=k_floor,
                                effort_cap=effort_cap)
            theo = rec.capped_total({a: saving[a] for a in chosen}, domain, fp)
            real = [rec.capped_total({a: saving[a] for a in chosen if adopted[pos[a], r]}, domain, fp)
                    for r in range(reps)]
            rows.append({
                "user_id": uid, "strategy": strat, "n_recommended": len(chosen),
                "cost_inr": float(sum(acts[a]["cost_inr"] for a in chosen)),
                "effort": float(sum(acts[a]["effort"] for a in chosen)),
                "theoretical_kg": theo, "realised_kg": float(np.mean(real)),
                "realised_sd_over_reps": float(np.std(real)),
                "adoption_share": float(np.mean([adopted[pos[a], :].mean() for a in chosen])) if chosen else 0.0,
                "actions": " ".join(chosen),
            })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Statistics (same definitions as exp2)
# ---------------------------------------------------------------------------

def cliffs_delta(x, y) -> float:
    """P(x > y) - P(x < y) over all household pairs, via Mann-Whitney U: 2U/(nm) - 1."""
    u = mannwhitneyu(x, y, alternative="two-sided").statistic
    return float(2 * u / (len(x) * len(y)) - 1)


def magnitude(d: float) -> str:
    """Romano et al. (2006) thresholds (Addendum A item 10)."""
    d = abs(d)
    return "negligible" if d < 0.147 else "small" if d < 0.33 else "medium" if d < 0.474 else "large"


def ci95(v) -> list:
    v = np.asarray(v, dtype=float)
    half = 1.96 * v.std(ddof=1) / np.sqrt(len(v))
    return [round(float(v.mean() - half), 2), round(float(v.mean() + half), 2)]


def summarise(per_user: pd.DataFrame) -> dict:
    out = {}
    for strat, d in per_user.groupby("strategy", sort=False):
        freq = pd.Series(" ".join(d["actions"]).split()).value_counts()
        out[strat] = {
            "mean_realised_kg": round(float(d.realised_kg.mean()), 2),
            "ci95_realised": ci95(d.realised_kg),
            "mean_theoretical_kg": round(float(d.theoretical_kg.mean()), 2),
            "realised_over_theoretical": round(float(d.realised_kg.sum() / d.theoretical_kg.sum()), 4),
            "mean_adoption_share_of_recommended": round(float(d.adoption_share.mean()), 4),
            "mean_n_recommended": round(float(d.n_recommended.mean()), 3),
            "mean_cost_inr": round(float(d.cost_inr.mean()), 1),
            "top_actions_share_of_households": (freq / len(d)).round(3).head(10).to_dict(),
        }
    return out


def compare(per_user: pd.DataFrame, a: str, b: str) -> dict:
    """Paired comparison of strategy a against strategy b on per-household realised saving."""
    wide = per_user.pivot(index="user_id", columns="strategy", values="realised_kg")
    diff = wide[a] - wide[b]
    if (diff == 0).all():                       # identical recommendations everywhere
        p, stat = 1.0, float("nan")
    else:
        w = wilcoxon(wide[a], wide[b], alternative="two-sided")
        p, stat = float(w.pvalue), float(w.statistic)
    delta = cliffs_delta(wide[a].to_numpy(), wide[b].to_numpy())
    sets = per_user.pivot(index="user_id", columns="strategy", values="actions")
    same = (sets[a].map(lambda s: set(s.split())) == sets[b].map(lambda s: set(s.split()))).mean()
    return {
        "mean_a_kg": round(float(wide[a].mean()), 2), "mean_b_kg": round(float(wide[b].mean()), 2),
        "mean_difference_kg": round(float(diff.mean()), 2), "ci95_difference": ci95(diff),
        "mean_difference_unrounded": float(diff.mean()),           # used by decide()
        "relative_difference": round(float(diff.mean() / wide[b].mean()), 4),
        "wilcoxon_statistic": stat, "wilcoxon_p_two_sided": p,
        "cliffs_delta": round(delta, 4), "cliffs_magnitude": magnitude(delta),
        "share_households_a_higher": round(float((diff > 0).mean()), 4),
        "share_identical_recommendation_sets": round(float(same), 4),
    }


def check_matches_exp2(per_user: pd.DataFrame, exp2_csv, strategies: list,
                       value_cols=("realised_kg", "theoretical_kg")) -> None:
    """
    Assert that `per_user` reproduces exp2 for the given strategies.
    Recommended action sets must match EXACTLY. Numbers must match to a relative
    tolerance of 1e-9: a CSV file does not always store a float to the very last
    bit, so an exact comparison can fail in the 14th decimal place on another
    machine. float_precision="round_trip" makes pandas read the stored text back
    as precisely as possible.
    """
    exp2 = pd.read_csv(exp2_csv, float_precision="round_trip")
    for s in strategies:
        a = exp2[exp2.strategy == s].set_index("user_id").sort_index()
        b = per_user[per_user.strategy == s].set_index("user_id").sort_index()
        pd.testing.assert_series_equal(a["actions"], b["actions"], check_exact=True)
        pd.testing.assert_frame_equal(a[list(value_cols)], b[list(value_cols)],
                                      check_exact=False, rtol=1e-9, atol=0.0)


def decide(comparison: dict) -> bool:
    """Pre-registered rule: a's mean is higher AND two-sided Wilcoxon p < 0.05."""
    return bool(comparison["mean_difference_unrounded"] > 0 and comparison["wilcoxon_p_two_sided"] < 0.05)
