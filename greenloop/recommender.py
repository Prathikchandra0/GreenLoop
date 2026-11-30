"""
GreenLoop — Module 3: the recommender  (SPEC §7, pre-registration Addendum A)  ⭐
================================================================================

THE CONTRIBUTION
    Rank actions by EXPECTED REALISED saving, not by saving on paper:

        score(u, a) = scaled_saving(u, a) x P_adopt(u, a) x g(knowledge(u, topic(a)))
        g(k)        = k_floor + (1 - k_floor) x k          k_floor = 0.3 (fixed in advance)

    g(k) DAMPENS rather than eliminates: a household with zero measured
    knowledge of a topic still keeps 30% of the score, because a quiz score is
    a noisy estimate and nobody is truly incapable of a simple action.

THE FOUR STRATEGIES (identical constraints for all)
    random          K eligible actions in a random order
    max_saving      highest scaled_saving              <- what current apps do
    cost_effective  highest scaled_saving / (cost + 1)
    greenloop       highest score above

CONSTRAINTS (Addendum A): at most K = 5 actions, total cost <= B = Rs 10,000,
total effort <= E = 12, never two actions that `exclude` each other, and no
action whose domain is already "full" (recommended savings in that domain
already reach the household's footprint there).

WHY GREEDY AND NOT AN OPTIMAL KNAPSACK
    We walk down the ranked list and take each action that still fits. With
    only ~10-20 eligible actions per household and loose limits, greedy is
    almost always the same as the best possible set, and it is far easier to
    explain: "we take the best-ranked action that still fits, then the next".
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

K_FLOOR = 0.3
K_ACTIONS = 5
BUDGET_INR = 10_000
EFFORT_CAP = 12
STRATEGIES = ["random", "max_saving", "cost_effective", "greenloop"]


def g(k, k_floor: float = K_FLOOR):
    """Knowledge readiness multiplier: 0.3 at k = 0, rising linearly to 1.0 at k = 1."""
    return k_floor + (1.0 - k_floor) * np.asarray(k)


def strategy_key(cands: pd.DataFrame, strategy: str, rng: np.random.Generator | None = None,
                 k_floor: float = K_FLOOR) -> np.ndarray:
    """
    The number each strategy sorts by (higher = recommended first).
    `cands` needs columns saving_kg, cost_inr and, for greenloop, p_adopt and quiz_score.
    """
    if strategy == "max_saving":
        return cands["saving_kg"].to_numpy()
    if strategy == "cost_effective":
        return (cands["saving_kg"] / (cands["cost_inr"] + 1)).to_numpy()
    if strategy == "greenloop":
        return (cands["saving_kg"] * cands["p_adopt"] * g(cands["quiz_score"], k_floor)).to_numpy()
    if strategy == "random":
        return rng.random(len(cands))                  # a random order, then the same greedy rule
    # ---- stage 7 ablation variants (each drops one term of the GreenLoop score) ----
    if strategy == "saving_x_padopt":                  # GreenLoop without the knowledge term g(k)
        return (cands["saving_kg"] * cands["p_adopt"]).to_numpy()
    if strategy == "saving_x_gk":                      # GreenLoop without P_adopt
        return (cands["saving_kg"] * g(cands["quiz_score"], k_floor)).to_numpy()
    # ---- EXPLORATORY oracle (not a real strategy): GreenLoop using the TRUE
    # behavioural adoption probability instead of the classifier's estimate ----
    if strategy == "greenloop_true_p":
        return (cands["saving_kg"] * cands["p_true"] * g(cands["quiz_score"], k_floor)).to_numpy()
    raise ValueError(f"unknown strategy {strategy}")


def select(cands: pd.DataFrame, domain_footprint: dict, strategy: str,
           excludes: dict, rng: np.random.Generator | None = None,
           k: int = K_ACTIONS, budget: float = BUDGET_INR, effort_cap: float = EFFORT_CAP,
           k_floor: float = K_FLOOR) -> list:
    """
    Greedy selection for ONE household. Returns the chosen action ids, best first.

    cands           : that household's eligible CO2 actions (one row each), in
                      catalogue order (used to break ties)
    domain_footprint: {domain: kg CO2e/yr} for this household
    excludes        : {action_id: [ids it cannot be combined with]}
    """
    key = strategy_key(cands, strategy, rng, k_floor)
    # Highest key first; a "stable" sort keeps catalogue order among equal keys.
    order = np.argsort(-key, kind="stable")
    chosen, cost, effort = [], 0.0, 0.0
    domain_used = defaultdict(float)
    for i in order:
        if len(chosen) == k:
            break
        a = cands.iloc[i]
        if cost + a["cost_inr"] > budget:              # over budget -> skip, try the next one
            continue
        if effort + a["effort"] > effort_cap:          # too much effort -> skip
            continue
        if any(x in chosen for x in excludes.get(a["action_id"], [])):
            continue                                   # does the same job as one already chosen
        if domain_used[a["domain"]] >= domain_footprint[a["domain"]]:
            continue                                   # that domain's emissions are already covered
        chosen.append(a["action_id"])
        cost += a["cost_inr"]
        effort += a["effort"]
        domain_used[a["domain"]] += a["saving_kg"]
    return chosen


def capped_total(savings: dict, domains: dict, domain_footprint: dict) -> float:
    """
    Total saving of a set of actions, with the per-domain cap: within each
    domain the savings are added up and then limited to the household's
    footprint in that domain (overlapping actions cannot double count).
    savings: {action_id: kg}, domains: {action_id: domain}
    """
    per_domain = defaultdict(float)
    for aid, s in savings.items():
        per_domain[domains[aid]] += s
    return float(sum(min(v, domain_footprint[d]) for d, v in per_domain.items()))


def explain(row: pd.Series, k_floor: float = K_FLOOR) -> str:
    """Plain-language reason for one recommendation (used by the app, stage 10)."""
    return (f"Saves about {row['saving_kg']:.0f} kg CO2 a year; "
            f"we estimate a {row['p_adopt']:.0%} chance you will actually do it; "
            f"your {row['topic']} knowledge score is {row['quiz_score']:.0%} "
            f"(readiness x{float(g(row['quiz_score'], k_floor)):.2f}).")
