"""
GreenLoop — Module 4: community (ward) view  (SPEC §8)
=====================================================

WHAT IT DOES — for each of the 12 wards:
  1. Per-capita footprint, total and per domain = ward emissions / ward people
     (the same "total / people" rule as the headline per-capita figure).
  2. Mean observed quiz score per topic (what the ward's households know).
  3. Share of households for whom GreenLoop recommends each action
     (at the realistic budget of Rs 10,000).
  4. The ward's MAIN PROBLEM: the domain whose per-capita value is furthest
     ABOVE the city average — but only if it is at least 1.10x the city
     average; otherwise "no single domain stands out".
     (Not the largest raw domain: diet is the largest everywhere.)
  5. Weakest quiz topic, and a one-line priority for the ward.

WHY NO CLUSTERING: the wards were generated from 4 archetypes in datagen.py.
K-means on ward features would only rediscover what we put in (circular), so
it is deliberately left out.
"""

from __future__ import annotations

import pandas as pd

from greenloop.footprint import DOMAINS
from greenloop.quiz import TOPICS

THRESHOLD = 1.10
NO_STANDOUT = "no single domain stands out"


def ward_table(pop: pd.DataFrame, footprints: pd.DataFrame, quiz_scores: pd.DataFrame) -> pd.DataFrame:
    """
    One row per ward.
    pop          : population (needs user_id, ward_id, ward_archetype, household_size)
    footprints   : compute_footprints(pop) — same index as pop
    quiz_scores  : simulate_quiz_scores(...) — user_id + quiz_<topic>
    """
    df = pop[["user_id", "ward_id", "ward_archetype", "household_size"]].join(footprints)
    df = df.merge(quiz_scores, on="user_id")
    g = df.groupby("ward_id")
    out = pd.DataFrame({
        "ward_archetype": g["ward_archetype"].first(),
        "households": g.size(),
        "people": g["household_size"].sum(),
    })
    # Per-capita = ward's summed emissions / ward's people (kg CO2e per person per year).
    for d in DOMAINS + ["total"]:
        out[f"{d}_kg_pc"] = g[d].sum() / out["people"]
    for t in TOPICS:
        out[f"quiz_{t}"] = g[f"quiz_{t}"].mean()
    return out.reset_index()


def city_per_capita(pop: pd.DataFrame, footprints: pd.DataFrame) -> dict:
    """City-wide per-capita value of each domain (and total): city emissions / city people."""
    people = pop["household_size"].sum()
    return {d: float(footprints[d].sum() / people) for d in DOMAINS + ["total"]}


def domain_ratios(wards: pd.DataFrame, city: dict) -> pd.DataFrame:
    """Each ward's per-capita value divided by the city's, per domain (1.0 = average)."""
    return pd.DataFrame({d: wards[f"{d}_kg_pc"] / city[d] for d in DOMAINS}, index=wards["ward_id"])


def main_problem(ratios: dict, threshold: float = THRESHOLD):
    """
    ratios: {domain: ward / city}. Returns (domain or NO_STANDOUT, highest ratio).
    The domain must be at least `threshold` times the city average to count.
    """
    domain = max(ratios, key=ratios.get)
    ratio = ratios[domain]
    return (domain if ratio >= threshold else NO_STANDOUT), float(ratio)


def recommendation_shares(recs: pd.DataFrame, pop: pd.DataFrame) -> pd.DataFrame:
    """
    recs: one row per household with an 'actions' column (space-separated ids),
          e.g. GreenLoop's rows of results/exp2_per_user.csv.
    Returns a ward x action table: share of the ward's households recommended it.
    """
    long = (recs[["user_id", "actions"]].assign(action=recs["actions"].fillna("").str.split())
            .explode("action").dropna(subset=["action"]))
    long = long.merge(pop[["user_id", "ward_id"]], on="user_id")
    counts = long.groupby(["ward_id", "action"]).size().unstack(fill_value=0)
    households = pop.groupby("ward_id").size()
    return counts.div(households, axis=0).fillna(0.0)


def weakest_topic(ward_row: pd.Series) -> str:
    """The topic with the lowest mean quiz score in the ward."""
    return min(TOPICS, key=lambda t: ward_row[f"quiz_{t}"])


def priority_line(ward_id: int, problem: str, ratio: float, weak: str, top_actions: list) -> str:
    """One-line ward priority, e.g. 'Ward 7: transport 2.1x city average, weakest topic ...'."""
    head = (f"Ward {ward_id}: {problem} {ratio:.1f}x city average" if problem != NO_STANDOUT
            else f"Ward {ward_id}: {NO_STANDOUT} (highest {ratio:.2f}x)")
    return f"{head}, weakest topic {weak}; most-recommended actions: {', '.join(top_actions)}"
