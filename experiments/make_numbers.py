"""
Paper kit: every number the paper may quote  (stage 12)
======================================================

Reads results/ (and the two config files for settings and factors) and writes
paper/numbers.md: one row per number with an ID, the value exactly as it should
be printed, what it means, and the file + key it comes from. Never recomputes
anything; only reads and rounds.

tests/test_paper_kit.py checks that every number written in the kit's prose
files (outline, limitations, viva material) appears in this list.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "paper" / "numbers.md"


def load(name):
    with open(RES / name, encoding="utf-8") as f:
        return json.load(f)


def build() -> list:
    """Rows: (id, value, meaning, source file, key path)."""
    rows = []

    def add(i, value, meaning, src, key):
        rows.append((i, value, meaning, src, key))

    # ---------------- population validation (exp0) ----------------
    e0 = load("exp0_summary.json")
    add("pop.households", f"{e0['n_households']:,}", "simulated households", "exp0_summary.json", "n_households")
    add("pop.people", f"{e0['n_people']:,}", "simulated people", "exp0_summary.json", "n_people")
    add("pop.per_capita_t", f"{e0['headline_per_capita_t_population_weighted']:.3f}",
        "population-weighted per-capita footprint, t CO2e/yr", "exp0_summary.json",
        "headline_per_capita_t_population_weighted")
    for k, c in e0["domain_checks"].items():
        add(f"pop.{k}", f"{c['observed']:.2f}", f"simulated {k}", "exp0_summary.json", f"domain_checks.{k}.observed")
        add(f"pop.{k}.anchor", f"{c['anchor']}", f"published anchor for {k}", "exp0_summary.json", f"domain_checks.{k}.anchor")
    for d, v in e0["domain_share_of_total"].items():
        add(f"pop.share.{d}", f"{100 * v:.1f}%", f"share of total footprint: {d}", "exp0_summary.json",
            f"domain_share_of_total.{d}")
    add("pop.national_context_t", f"{e0['context_national_per_capita_t']['value']}",
        "national per-capita CO2 (context only, different scope)", "exp0_summary.json", "context_national_per_capita_t.value")

    # ---------------- quiz (quiz_reliability) ----------------
    q = load("quiz_reliability.json")
    for t, r in q["main_3_per_topic"]["pearson_r"].items():
        add(f"quiz.r3.{t}", f"{r:.3f}", f"quiz-knowledge r, 3/topic, {t}", "quiz_reliability.json",
            f"main_3_per_topic.pearson_r.{t}")
    for t, r in q["previous_2_per_topic"]["pearson_r"].items():
        add(f"quiz.r2.{t}", f"{r:.3f}", f"quiz-knowledge r, 2/topic, {t}", "quiz_reliability.json",
            f"previous_2_per_topic.pearson_r.{t}")

    # ---------------- adoption model (exp1, exp1b) ----------------
    m, c = load("exp1_metrics.json"), load("exp1_ceilings.json")
    add("adopt.pairs", f"{m['n_pairs']:,}", "household-action pairs", "exp1_metrics.json", "n_pairs")
    add("adopt.actions", f"{m['n_actions']}", "CO2 actions used", "exp1_metrics.json", "n_actions")
    add("adopt.rate", f"{100 * m['beta0_adjustment']['rate_at_used_beta0']:.1f}%", "overall adoption rate",
        "exp1_metrics.json", "beta0_adjustment.rate_at_used_beta0")
    add("adopt.rate_spec_beta0", f"{100 * m['beta0_adjustment']['rate_at_spec_beta0']:.1f}%",
        "adoption rate at SPEC beta0 = -0.5", "exp1_metrics.json", "beta0_adjustment.rate_at_spec_beta0")
    add("adopt.beta0", f"{m['beta0_adjustment']['used_beta0']}", "intercept used", "exp1_metrics.json",
        "beta0_adjustment.used_beta0")
    for k in ["majority", "logistic", "hist_gb"]:
        add(f"adopt.val_auc.{k}", f"{m['validation_raw'][k]['roc_auc']:.3f}", f"validation AUC, {k}",
            "exp1_metrics.json", f"validation_raw.{k}.roc_auc")
        add(f"adopt.test_auc.{k}", f"{m['test_raw'][k]['roc_auc']:.3f}", f"test AUC, {k}",
            "exp1_metrics.json", f"test_raw.{k}.roc_auc")
    add("adopt.test_auc.final", f"{m['test_final']['roc_auc']:.3f}", "test AUC, final (logistic+Platt)",
        "exp1_metrics.json", "test_final.roc_auc")
    add("adopt.test_brier.before", f"{m['test_brier_before_after']['before']:.4f}", "test Brier before calibration",
        "exp1_metrics.json", "test_brier_before_after.before")
    add("adopt.test_brier.after", f"{m['test_brier_before_after']['after']:.4f}", "test Brier after calibration",
        "exp1_metrics.json", "test_brier_before_after.after")
    add("adopt.test_ece.before", f"{m['test_ece_before_after']['before']:.4f}", "test ECE before calibration",
        "exp1_metrics.json", "test_ece_before_after.before")
    add("adopt.test_ece.after", f"{m['test_ece_before_after']['after']:.4f}", "test ECE after calibration",
        "exp1_metrics.json", "test_ece_before_after.after")
    add("adopt.ceiling_no_noise", f"{c['oracle_auc_without_noise']:.3f}", "AUC ceiling, oracle without noise (val)",
        "exp1_ceilings.json", "oracle_auc_without_noise")
    add("adopt.ceiling_noise", f"{c['oracle_auc_with_noise']:.3f}", "AUC ceiling, oracle with noise (val)",
        "exp1_ceilings.json", "oracle_auc_with_noise")
    add("adopt.ceiling_no_noise_test", f"{c['oracle_auc_without_noise_test_from_exp1']:.3f}",
        "AUC ceiling, oracle without noise (test)", "exp1_ceilings.json", "oracle_auc_without_noise_test_from_exp1")
    for a in ["E3", "T4", "E1", "T5"]:
        add(f"adopt.rate.{a}", f"{100 * m['adoption_rate_by_action'][a]:.1f}%", f"adoption rate of action {a}",
            "exp1_metrics.json", f"adoption_rate_by_action.{a}")
    rates = {k: v for k, v in m["adoption_rate_by_action"].items() if k not in {"E3", "T4", "E4", "E6", "A3"}}
    add("adopt.affordable_min", f"{min(rates.values()):.3f}", "lowest adoption rate among affordable actions",
        "exp1_metrics.json", "min(adoption_rate_by_action excl. E3,T4,E4,E6,A3)")
    add("adopt.affordable_max", f"{max(rates.values()):.3f}", "highest adoption rate among affordable actions",
        "exp1_metrics.json", "max(adoption_rate_by_action excl. E3,T4,E4,E6,A3)")

    # ---------------- strategies (exp2, H1) ----------------
    e2 = load("exp2_summary.json")
    for k, v in e2["strategies"].items():
        add(f"h1.{k}.realised", f"{v['mean_realised_kg']:.2f}", f"mean realised kg/yr, {k}, Rs 10,000",
            "exp2_summary.json", f"strategies.{k}.mean_realised_kg")
        add(f"h1.{k}.theoretical", f"{v['mean_theoretical_kg']:.2f}", f"mean theoretical kg/yr, {k}, Rs 10,000",
            "exp2_summary.json", f"strategies.{k}.mean_theoretical_kg")
        add(f"h1.{k}.share", f"{100 * v['realised_over_theoretical']:.0f}%", f"realised/theoretical, {k}",
            "exp2_summary.json", f"strategies.{k}.realised_over_theoretical")
    for b in ["max_saving", "cost_effective", "random"]:
        cc = e2["comparisons"][f"greenloop_vs_{b}"]
        add(f"h1.vs_{b}.diff", f"{cc['mean_difference_kg']:+.2f}", f"GreenLoop minus {b}, kg/yr",
            "exp2_summary.json", f"comparisons.greenloop_vs_{b}.mean_difference_kg")
        add(f"h1.vs_{b}.delta", f"{cc['cliffs_delta']:.3f}", f"Cliff's delta vs {b}",
            "exp2_summary.json", f"comparisons.greenloop_vs_{b}.cliffs_delta")
    add("h1.vs_max_saving.p", f"{e2['comparisons']['greenloop_vs_max_saving']['wilcoxon_p_two_sided']:.3f}",
        "Wilcoxon p vs max_saving", "exp2_summary.json", "comparisons.greenloop_vs_max_saving.wilcoxon_p_two_sided")
    lo, hi = e2["comparisons"]["greenloop_vs_max_saving"]["ci95_difference"]
    add("h1.vs_max_saving.ci", f"[{lo:.2f}, {hi:.2f}]", "95% CI of difference vs max_saving",
        "exp2_summary.json", "comparisons.greenloop_vs_max_saving.ci95_difference")
    add("setting.K", f"{e2['constraints']['K']}", "actions per plan", "exp2_summary.json", "constraints.K")
    add("setting.budget", f"{e2['constraints']['budget_inr']:,}", "budget, Rs", "exp2_summary.json", "constraints.budget_inr")
    add("setting.effort", f"{e2['constraints']['effort_cap']}", "effort cap", "exp2_summary.json", "constraints.effort_cap")
    add("setting.k_floor", f"{e2['constraints']['k_floor']}", "k_floor", "exp2_summary.json", "constraints.k_floor")
    add("setting.reps", f"{e2['monte_carlo_reps']}", "Monte Carlo repetitions", "exp2_summary.json", "monte_carlo_reps")
    per = pd.read_csv(RES / "exp2_per_user.csv")
    w = per.pivot(index="user_id", columns="strategy", values="actions")
    same = (w.greenloop.map(lambda s: set(s.split())) == w.max_saving.map(lambda s: set(s.split()))).mean()
    add("h1.identical_sets", f"{100 * same:.1f}%", "households where GreenLoop and max_saving pick the same set",
        "exp2_per_user.csv", "share identical action sets (greenloop vs max_saving)")

    # ---------------- ablation (exp3, H2) ----------------
    a = load("exp3_ablation_summary.json")["settings"]
    for s in ["budget_10000", "no_budget"]:
        for v, e in a[s]["strategies"].items():
            add(f"h2.{s}.{v}", f"{e['mean_realised_kg']:.2f}", f"realised kg/yr, {v}, {s}",
                "exp3_ablation_summary.json", f"settings.{s}.strategies.{v}.mean_realised_kg")
        cc = a[s]["comparisons"]["greenloop_vs_saving_x_padopt"]
        add(f"h2.{s}.diff", f"{cc['mean_difference_kg']:+.2f}", f"full minus saving x P_adopt, {s}",
            "exp3_ablation_summary.json", f"settings.{s}.comparisons.greenloop_vs_saving_x_padopt.mean_difference_kg")
        add(f"h2.{s}.delta", f"{cc['cliffs_delta']:.3f}", f"Cliff's delta, H2, {s}",
            "exp3_ablation_summary.json", f"settings.{s}.comparisons.greenloop_vs_saving_x_padopt.cliffs_delta")

    # ---------------- no budget (exp2b, H3/H3b) ----------------
    r = load("exp2b_no_budget_summary.json")["runs"]
    for run, h in [("no_budget", "h3"), ("no_budget_without_E3", "h3b")]:
        for k in ["random", "max_saving", "cost_effective", "greenloop"]:
            v = r[run]["strategies"][k]
            add(f"{h}.{k}.realised", f"{v['mean_realised_kg']:.2f}", f"realised kg/yr, {k}, {run}",
                "exp2b_no_budget_summary.json", f"runs.{run}.strategies.{k}.mean_realised_kg")
            add(f"{h}.{k}.theoretical", f"{v['mean_theoretical_kg']:.2f}", f"theoretical kg/yr, {k}, {run}",
                "exp2b_no_budget_summary.json", f"runs.{run}.strategies.{k}.mean_theoretical_kg")
            add(f"{h}.{k}.share", f"{100 * v['realised_over_theoretical']:.0f}%", f"realised/theoretical, {k}, {run}",
                "exp2b_no_budget_summary.json", f"runs.{run}.strategies.{k}.realised_over_theoretical")
        for b in ["max_saving", "cost_effective"]:
            cc = r[run]["comparisons"][f"greenloop_vs_{b}"]
            add(f"{h}.vs_{b}.diff", f"{cc['mean_difference_kg']:+.2f}", f"GreenLoop minus {b}, {run}",
                "exp2b_no_budget_summary.json", f"runs.{run}.comparisons.greenloop_vs_{b}.mean_difference_kg")
            add(f"{h}.vs_{b}.rel", f"{100 * cc['relative_difference']:+.1f}%", f"relative gain vs {b}, {run}",
                "exp2b_no_budget_summary.json", f"runs.{run}.comparisons.greenloop_vs_{b}.relative_difference")
            add(f"{h}.vs_{b}.delta", f"{cc['cliffs_delta']:.3f}", f"Cliff's delta vs {b}, {run}",
                "exp2b_no_budget_summary.json", f"runs.{run}.comparisons.greenloop_vs_{b}.cliffs_delta")
    for run, lab in [("no_budget", "no_budget"), ("budget_10000_exploratory", "budget_10000")]:
        cc = r[run]["comparisons"]["EXPLORATORY_greenloop_true_p_vs_greenloop"]
        add(f"oracle.{lab}.diff", f"{cc['mean_difference_kg']:+.2f}", f"true-probability GreenLoop minus GreenLoop, {lab}",
            "exp2b_no_budget_summary.json", f"runs.{run}.comparisons.EXPLORATORY_greenloop_true_p_vs_greenloop.mean_difference_kg")

    # ---------------- sensitivity (exp4) ----------------
    s4 = load("exp4_sensitivity_summary.json")
    add("sens.points", f"{s4['points_judged']}", "sweep points judged", "exp4_sensitivity_summary.json", "points_judged")
    add("sens.holds", f"{s4['points_conclusion_holds']}", "points where conclusions hold", "exp4_sensitivity_summary.json",
        "points_conclusion_holds")
    for st in ["budget_10000", "no_budget"]:
        lo, hi = s4["range_rel_gain_vs_max_saving"][st]
        add(f"sens.{st}.gain_min", f"{100 * lo:+.1f}%", f"min relative gain vs max_saving, {st}",
            "exp4_sensitivity_summary.json", f"range_rel_gain_vs_max_saving.{st}[0]")
        add(f"sens.{st}.gain_max", f"{100 * hi:+.1f}%", f"max relative gain vs max_saving, {st}",
            "exp4_sensitivity_summary.json", f"range_rel_gain_vs_max_saving.{st}[1]")
        lo, hi = s4["range_delta_vs_max_saving"][st]
        add(f"sens.{st}.delta_min", f"{lo:.3f}", f"min Cliff's delta vs max_saving, {st}",
            "exp4_sensitivity_summary.json", f"range_delta_vs_max_saving.{st}[0]")
        add(f"sens.{st}.delta_max", f"{hi:.3f}", f"max Cliff's delta vs max_saving, {st}",
            "exp4_sensitivity_summary.json", f"range_delta_vs_max_saving.{st}[1]")
    d4 = pd.read_csv(RES / "exp4_sensitivity.csv")
    for _, row in d4[d4.sweep == "budget"].iterrows():
        add(f"sens.budget_{row['value']}.gain", f"{100 * row['rel_vs_max_saving']:+.1f}%",
            f"GreenLoop gain vs max_saving at budget {row['value']}", "exp4_sensitivity.csv",
            f"sweep=budget, value={row['value']}, rel_vs_max_saving")

    # ---------------- solar-yield check (exp2c, descriptive) ----------------
    s2c = load("exp2c_solar_yield_check.json")
    for y, res in s2c["yields"].items():
        add(f"solar.{y}.yield", f"{int(y):,}", "solar yield tested, kWh per kWp per year", "exp2c_solar_yield_check.json",
            f"yields.{y} (key)")
        for run, h in [("no_budget", "h3"), ("no_budget_without_E3", "h3b")]:
            r_ = res[run]
            add(f"solar.{y}.{h}.rel", f"{100 * r_['rel_vs_max_saving']:+.1f}%",
                f"GreenLoop gain vs max_saving, {run}, solar yield {y} kWh/kWp/yr", "exp2c_solar_yield_check.json",
                f"yields.{y}.{run}.rel_vs_max_saving")
            add(f"solar.{y}.{h}.delta", f"{r_['delta_vs_max_saving']:.3f}",
                f"Cliff's delta vs max_saving, {run}, solar yield {y}", "exp2c_solar_yield_check.json",
                f"yields.{y}.{run}.delta_vs_max_saving")
        add(f"solar.{y}.e3_share", f"{100 * res['no_budget']['share_max_saving_plans_with_E3']:.1f}%",
            f"share of max-saving no-budget plans containing E3, yield {y}", "exp2c_solar_yield_check.json",
            f"yields.{y}.no_budget.share_max_saving_plans_with_E3")

    # ---------------- community (exp5) ----------------
    e5 = load("exp5_priorities.json")
    add("ward.standout.1.10", f"{e5['wards_with_standout_domain']['1.10']}", "wards with a standout domain at 1.10x",
        "exp5_priorities.json", "wards_with_standout_domain.1.10")
    add("ward.standout.1.05", f"{e5['wards_with_standout_domain']['1.05']}", "wards with a standout domain at 1.05x",
        "exp5_priorities.json", "wards_with_standout_domain.1.05")
    add("ward.standout.1.20", f"{e5['wards_with_standout_domain']['1.20']}", "wards with a standout domain at 1.20x",
        "exp5_priorities.json", "wards_with_standout_domain.1.20")
    t5 = pd.read_csv(RES / "exp5_ward_table.csv")
    add("ward.per_capita_min", f"{t5.total_kg_pc.min() / 1000:.2f}", "lowest ward per-capita, t/yr",
        "exp5_ward_table.csv", "min(total_kg_pc)/1000")
    add("ward.per_capita_max", f"{t5.total_kg_pc.max() / 1000:.2f}", "highest ward per-capita, t/yr",
        "exp5_ward_table.csv", "max(total_kg_pc)/1000")

    # ---------------- worked example (exp6) ----------------
    we = load("worked_example.json")
    for plan, lab in [("budget_10000", "b10"), ("no_budget", "nb")]:
        p = we["plans"][plan]
        add(f"we.{lab}.paper", f"{p['greenloop_paper_kg']:.1f}", f"worked example, GreenLoop paper total, {plan}",
            "worked_example.json", f"plans.{plan}.greenloop_paper_kg")
        add(f"we.{lab}.expected", f"{p['greenloop_expected_kg']:.1f}", f"worked example, GreenLoop expected total, {plan}",
            "worked_example.json", f"plans.{plan}.greenloop_expected_kg")
        for i, a in enumerate(p["greenloop"]):
            for field, fmt in [("saving_kg", ".1f"), ("p_adopt", ".3f"), ("score", ".1f")]:
                add(f"we.{lab}.{a['id']}.{field}", format(a[field], fmt), f"worked example {a['id']} {field}, {plan}",
                    "worked_example.json", f"plans.{plan}.greenloop[{i}].{field}")
    add("we.readiness", f"{we['plans']['budget_10000']['greenloop'][0]['readiness']:.2f}",
        "worked example knowledge readiness g(0.6)", "worked_example.json", "plans.budget_10000.greenloop[0].readiness")
    add("we.footprint_total", f"{we['footprint_kg']['total']:.2f}", "worked example household footprint, kg/yr",
        "worked_example.json", "footprint_kg.total")
    for k in ["household_size", "electricity_kwh_month", "ac_hours_day", "km_month", "waste_kg_person_day", "water_lpcd"]:
        add(f"we.input.{k}", we["household"][k], f"worked example input: {k}", "worked_example.json", f"household.{k}")
    add("we.quiz_score", f"{we['quiz_score_all_topics']}", "worked example quiz score (all topics)",
        "worked_example.json", "quiz_score_all_topics")
    add("adopt.spec_beta0", f"{m['beta0_adjustment']['spec_beta0']}", "SPEC starting intercept beta0",
        "exp1_metrics.json", "beta0_adjustment.spec_beta0")

    # ---------------- inputs quoted from config (not results) ----------------
    with open(ROOT / "config" / "factors.yaml", encoding="utf-8") as f:
        fac = yaml.safe_load(f)
    add("factor.grid", f"{fac['electricity']['grid_india']['value']}", "grid factor kg CO2/kWh",
        "config/factors.yaml", "electricity.grid_india.value")
    with open(ROOT / "config" / "actions.yaml", encoding="utf-8") as f:
        act = yaml.safe_load(f)
    add("param.solar_kwh_per_kwp_year", f"{act['parameters']['solar_kwh_per_kwp_year']['value']:,}",
        "assumed solar yield, kWh per kWp per year (source unconfirmed)", "config/actions.yaml",
        "parameters.solar_kwh_per_kwp_year.value")
    for k in ["vegetarian", "mixed", "non_veg_frequent"]:
        add(f"factor.diet.{k}", f"{fac['diet'][k]['value']}", f"diet factor {k}, kg CO2e/person/yr",
            "config/factors.yaml", f"diet.{k}.value")
    return rows


def main():
    rows = build()
    ids = [r[0] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate number IDs"
    lines = ["# GreenLoop — numbers the paper may quote",
             "",
             "Generated by `experiments/make_numbers.py` from `results/` (and two config files for settings and",
             "factors). Do not edit by hand. Quote each number exactly as printed in the Value column.",
             "",
             "| ID | Value | Meaning | File | Key |",
             "|---|---|---|---|---|"]
    lines += [f"| `{i}` | {v} | {m} | `{s}` | `{k}` |" for i, v, m, s, k in rows]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} numbers to {OUT}")


if __name__ == "__main__":
    main()
