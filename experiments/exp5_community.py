"""
Experiment 5 — community (ward) view and offline SVG map  (SPEC §8)
==================================================================

For each of the 12 wards: per-capita footprint (total and per domain), mean
quiz score per topic, which actions GreenLoop recommends there (B = Rs 10,000,
read from results/exp2_per_user.csv — the exact headline run), the ward's main
problem (domain >= 1.10x city average, else "no single domain stands out"),
its weakest topic and a one-line priority. The main-problem rule is also
reported at 1.05x and 1.20x (descriptive sensitivity of the 1.10x threshold).

Outputs: results/exp5_ward_table.csv, exp5_recommendation_shares.csv,
         exp5_priorities.json; figures/ward_map.svg (standalone) and
         figures/ward_map_snippet.svg (to embed in the Flask app).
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
from greenloop import community as cm                              # noqa: E402
from greenloop.datagen import generate_population                   # noqa: E402
from greenloop.footprint import DOMAINS, compute_footprints, load_factors  # noqa: E402
from greenloop.quiz import TOPICS, load_bank, simulate_quiz_scores  # noqa: E402
from greenloop.svgmap import render_svg                             # noqa: E402

THRESHOLDS = [1.05, 1.10, 1.20]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=2000)
    args = ap.parse_args()

    pop = generate_population(args.n, args.seed)
    fp = compute_footprints(pop, load_factors())
    quiz = simulate_quiz_scores(pop, load_bank(), seed=args.seed)
    wards = cm.ward_table(pop, fp, quiz)
    city = cm.city_per_capita(pop, fp)
    ratios = cm.domain_ratios(wards, city)

    # GreenLoop's recommendations at Rs 10,000 = the exp2 headline run.
    exp2 = pd.read_csv(ROOT / "results" / "exp2_per_user.csv")
    recs = exp2[exp2.strategy == "greenloop"]
    assert set(recs.user_id) == set(pop.user_id), "exp2 results must come from the same population/seed"
    shares = cm.recommendation_shares(recs, pop)

    # Consistency: ward per-capita totals agree with exp0's ward summary.
    exp0 = pd.read_csv(ROOT / "results" / "exp0_ward_summary.csv").set_index("ward_id")
    assert np.allclose(wards.set_index("ward_id")["total_kg_pc"], exp0["total_kg_pc"], atol=0.01)

    rows, lines = [], []
    for _, w in wards.iterrows():
        wid = int(w["ward_id"])
        r = ratios.loc[wid].to_dict()
        weak = cm.weakest_topic(w)
        top = shares.loc[wid].sort_values(ascending=False).head(3)
        row = {**w.to_dict(), **{f"ratio_{d}": round(r[d], 3) for d in DOMAINS},
               "weakest_topic": weak, "top_actions": " ".join(top.index),
               "top_action_shares": " ".join(f"{v:.2f}" for v in top.values)}
        for th in THRESHOLDS:
            row[f"main_problem_at_{th:.2f}"] = cm.main_problem(r, th)[0]
        problem, ratio = cm.main_problem(r, cm.THRESHOLD)
        lines.append(cm.priority_line(wid, problem, ratio, weak, list(top.index)))
        rows.append(row)
    table = pd.DataFrame(rows)
    table.round(4).to_csv(ROOT / "results" / "exp5_ward_table.csv", index=False)
    shares.round(4).to_csv(ROOT / "results" / "exp5_recommendation_shares.csv")

    by_threshold = {f"{th:.2f}": table.set_index("ward_id")[f"main_problem_at_{th:.2f}"].to_dict()
                    for th in THRESHOLDS}
    out = {
        "seed": args.seed, "threshold_used": cm.THRESHOLD,
        "city_per_capita_kg": {k: round(v, 2) for k, v in city.items()},
        "priorities": lines,
        "main_problem_by_threshold": by_threshold,
        "wards_with_standout_domain": {k: sum(v != cm.NO_STANDOUT for v in d.values())
                                       for k, d in by_threshold.items()},
        "recommendations_source": "results/exp2_per_user.csv, strategy=greenloop (B = Rs 10,000)",
        "clustering": "not done: wards come from 4 generator archetypes, so clustering would be circular",
    }
    json.dump(out, open(ROOT / "results" / "exp5_priorities.json", "w"), indent=2)

    values = {int(w): float(v) / 1000 for w, v in zip(wards["ward_id"], wards["total_kg_pc"])}
    (ROOT / "figures" / "ward_map.svg").write_text(render_svg(values, standalone=True), encoding="utf-8")
    (ROOT / "figures" / "ward_map_snippet.svg").write_text(render_svg(values, standalone=False), encoding="utf-8")

    print("city per-capita (kg):", out["city_per_capita_kg"])
    for line in lines:
        print(" ", line)
    print("wards with a standout domain:", out["wards_with_standout_domain"])
    for th, d in by_threshold.items():
        print(f"  at {th}x:", d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
