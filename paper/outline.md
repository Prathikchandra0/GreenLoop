# GreenLoop paper — fact outline per section

**What this is:** the facts, numbers and citations that belong in each section, as bullet points.
It contains **no ready-made sentences**. The students write all prose themselves (CLAUDE.md §9).

- Every number is quoted exactly as in `paper/numbers.md`. Its ID is in brackets, e.g. [h1.vs_max_saving.diff].
- Citation keys refer to `paper/refs.bib`. Check its NOT-VERIFIED / PARTLY-VERIFIED entries before using them.
- Units: kg CO2e per household per year, unless stated otherwise.

---

## Abstract
- Problem: carbon apps rank actions by saving on paper; adoption ignored.
- Method: simulation study of a synthetic Indian city; 2,000 households [pop.households].
- Compared: 4 strategies (random, max-saving, cost-effective, GreenLoop = saving × P_adopt × g(k)).
- Pre-registered primary result (H1, budget Rs 10,000 [setting.budget]): not supported.
  - GreenLoop vs max-saving: +0.44 [h1.vs_max_saving.diff]; 95% CI [-0.09, 0.98] [h1.vs_max_saving.ci]; p = 0.337 [h1.vs_max_saving.p].
- H2 (knowledge term g(k)): not supported, in either budget setting.
- Secondary, registered after H1 failed (H3): with no budget, +9.2% [h3.vs_max_saving.rel]; Cliff's δ 0.116 [h3.vs_max_saving.delta] = negligible.
- Key gap: every strategy realises only about a third of its paper saving.
  - At Rs 10,000: 31% [h1.max_saving.share] (max-saving) and 32% [h1.greenloop.share] (GreenLoop).
- Keep: the "simulation study" framing; relative claims only.

## I. Introduction
- Context: household consumption share of emissions in urban India; the diet, electricity and transport split in our simulated city.
  - Shares: 56.7% [pop.share.diet], 24.9% [pop.share.electricity], 11.5% [pop.share.transport].
- Attitude-behaviour gap — cite `kollmuss2002gap`.
- Behaviour only modestly predictable: TPB explains about 27% of behaviour variance — cite `armitage2001tpb` (figure from the abstract).
- Recommended actions often skew to low-impact or high-impact without adoption realism — cite `wynes2017gap`, `gardner2008shortlist`.
- **Novelty — what prior work already did** (both must be cited; both limit the claim):
  - `dietz2009wedge`:
    - weights each household action's technical potential by its behavioural plasticity (how much of it is realistically taken up) to get a "reasonably achievable" emission reduction;
    - population-level, for the United States;
    - an estimate per action type, not a per-household recommender;
    - no budget constraint, no knowledge measure, no comparison of ranking rules.
    - Students: check these points against the paper before writing; quote no numbers from it unless read in the original.
  - `starke2017rasch`:
    - energy recommender that places user ability and measure difficulty on one Rasch scale and tailors advice to the user;
    - two user studies with real users: lower effort, more measures adopted (from the abstract);
    - Netherlands / Western households;
    - adoption-aware tailoring, but not ranking by CO2 saved × adoption probability, and not a realised-vs-paper CO2 evaluation.
- **Novelty — what this work adds:**
  - per-household ranking under explicit constraints (K = 5 [setting.K], budget Rs 10,000 [setting.budget], effort cap 12 [setting.effort], domain caps), for Indian urban households with India-specific factors;
  - a pre-registered comparison of four ranking rules on identical households, judged on **realised** saving (Monte Carlo adoption), not paper saving;
  - the **budget as a boundary condition**:
    - no gain at Rs 10,000 (+0.44 [h1.vs_max_saving.diff]);
    - a gain that grows with the budget (+0.2% → +9.2% [sens.budget_10000.gain] [sens.budget_none.gain]);
  - the **theoretical-vs-realised gap** for every strategy:
    - about 31% [h1.max_saving.share] realised at Rs 10,000;
    - max-saving 20% [h3.max_saving.share] with no budget, where its paper saving rises (822.77 → 1224.97) but its realised saving falls (256.50 → 245.46);
  - knowledge measured by a quiz and tested as a separate term (H2: adds nothing beyond P_adopt) — a negative result worth reporting;
  - an offline, pilot-ready demonstrator with CSV export.
- **Do NOT claim:** that GreenLoop beats current apps (H1 not supported), or that multiplying by adoption probability is new (Dietz 2009).
- Research question: does ranking by expected realised saving beat ranking by paper saving?
- Contributions to list (bullet form in the paper is fine):
  - pre-registered simulation comparison of 4 strategies on identical households;
  - realised-vs-theoretical evaluation;
  - budget as the condition under which adoption-aware ranking matters;
  - open, offline demonstrator + pilot-ready data export.
- Do NOT claim: "GreenLoop beats current apps" (H1 not supported).

## II. Related Work
- Thread 1, carbon calculators and their advice logic: `wynes2017gap`, `gardner2008shortlist`.
- Thread 2, behaviour change and intervention studies: `abrahamse2005review`, `kollmuss2002gap`, `armitage2001tpb`.
- Thread 3, adoption-aware or behaviour-aware recommendation:
  - `dietz2009wedge` (plasticity × potential, population level);
  - `starke2017rasch` (Rasch-based energy recommender matching advice to user ability; more measures adopted).
- Thread 4, calibrated probabilities for decision use: `niculescu2005calibration`, `platt1999probabilistic`.
- Gap statement ingredients (see the Introduction novelty bullets for what `dietz2009wedge` and `starke2017rasch` already cover):
  - individual-level, India-specific, budget-constrained comparison of ranking rules on realised (not paper) savings;
  - the budget as the boundary condition;
  - pre-registered;
  - knowledge measured by quiz and tested as a separate term.
- Target: 18–25 references; add recent (last 6 years) work found by the students.

## III. Proposed System
- Module 1, footprint: per-domain formulas, kWh × 12 × grid factor 0.71 [factor.grid], etc.
  - Factors from `config/factors.yaml`; diet factors from `green2018diets` (839.5 [factor.diet.vegetarian], 883.3 [factor.diet.mixed], 1208.2 [factor.diet.non_veg_frequent]).
  - Cooking energy is inside the diet factor (Table A4 of `green2018diets`), so LPG is excluded.
- Module 2, quiz: 30-question bank; 15 asked (3 per topic, one per difficulty); options shuffled; Laplace smoothing (c+1)/(n+2).
- Action catalogue: 28 actions; 23 with a CO2 saving [adopt.actions]; 5 awareness-only.
  - Savings computed from the household's own data.
  - Capped at the domain footprint.
- Adoption model: logistic regression + Platt calibration — cite `pedregosa2011sklearn`, `platt1999probabilistic`.
- Scoring equation (numbered): score = scaled saving × P_adopt × g(k); g(k) = k_floor + (1 − k_floor)·k; k_floor 0.3 [setting.k_floor].
- Selection: greedy under K = 5 [setting.K], budget Rs 10,000 [setting.budget], effort cap 12 [setting.effort], per-domain cap, excludes.
  - Algorithm box (pseudocode).
- Module 4: ward aggregation; main problem = domain at least 1.10× the city average; stylised SVG map.
- Worked example: use a real household from the app (see ACADEMIC.md), not the illustrative CLAUDE.md numbers.

## IV. Experimental Setup
- **Open with:** synthetic data; simulation study.
- Population: 2,000 households [pop.households], 6,312 people [pop.people]; 12 wards from 4 archetypes.
- Validation per domain:
  - electricity 144.55 vs 156 kWh/household/month [pop.electricity_kwh_household_month]
  - waste 0.45 vs 0.45 kg/person/day [pop.waste_kg_person_day]
  - water 146.50 vs 150 L/person/day [pop.water_lpcd]
  - diet 889.02 vs 883.3 kg/person/yr [pop.diet_kg_person_year]
  - transport 9.34 vs 8.0 km per trip [pop.transport_avg_trip_km]
  - All pass (Table tab_validation).
  - Context only: national 1.9 t [pop.national_context_t] has a different scope from our 1.568 t [pop.per_capita_t].
- Quiz reliability (Table tab_quiz): r 0.723–0.750 with 3 per topic [quiz.r3.energy] [quiz.r3.transport].
- Behavioural ground truth:
  - SPEC §6 logit with the hidden traits; β1–β5 and σ unchanged.
  - β0 adjusted from −0.5 to −1.51 [adopt.beta0] to reach an adoption rate of 30.6% [adopt.rate] (50.7% before [adopt.rate_spec_beta0]).
- Adoption model protocol:
  - user-level split 70/15/15; 29,211 pairs [adopt.pairs];
  - model choice on validation; calibration by cross-fitting inside validation; test used once.
- Strategy protocol:
  - cross-fitted P_adopt; 30 Monte Carlo repetitions [setting.reps] with common random numbers;
  - two-sided Wilcoxon `wilcoxon1945`; Cliff's δ `cliff1993dominance` with thresholds `romano2006ordinal`.
- Pre-registration: H1, H2 (SPEC §0); Addendum A (protocol); Addendum B (H3, H3b — secondary).
- Reproducibility: seed 42; all numbers regenerate from code.

## V. Results
- **Adoption model** (Table tab_adoption, Fig fig_adoption_model):
  - test AUC 0.606 [adopt.test_auc.final];
  - ceilings 0.639 without noise [adopt.ceiling_no_noise] and 0.714 with noise [adopt.ceiling_noise];
  - ECE 0.0157 → 0.0095 [adopt.test_ece.before] [adopt.test_ece.after].
  - Do NOT report accuracy, precision or recall at 0.5.
- **H1** (Table tab_strategies, tab_hypotheses; Fig fig_strategy_comparison), realised at Rs 10,000:
  - random 124.87, cost-effective 222.90, max-saving 256.50, GreenLoop 256.94.
  - vs max-saving: +0.44 [h1.vs_max_saving.diff], δ 0.002 [h1.vs_max_saving.delta] → not supported.
  - vs cost-effective: +34.04 [h1.vs_cost_effective.diff], δ 0.221 (small).
  - vs random: +132.07, δ 0.486.
- **Theoretical vs realised** (Fig fig_theoretical_vs_realised):
  - Rs 10,000: about 31–32% realised for every strategy.
  - No budget: max-saving 1224.97 paper vs 245.46 realised (20%) [h3.max_saving.theoretical] [h3.max_saving.realised] [h3.max_saving.share].
- **Key descriptive finding:** removing the budget raises max-saving's paper saving (822.77 → 1224.97) but lowers its realised saving (256.50 → 245.46).
- **H2 ablation** (Table tab_ablation, Fig fig_ablation):
  - Rs 10,000: full −0.83 vs saving × P_adopt [h2.budget_10000.diff].
  - No budget: −1.20 [h2.no_budget.diff].
  - g(k) alone: 256.61 vs 256.50 at Rs 10,000.
  - Gain comes from P_adopt: 269.18 vs 245.46 with no budget.
- **H3 / H3b, secondary** (Table tab_no_budget):
  - H3: +22.53 (+9.2%), δ 0.116 negligible.
  - H3b (no E3): +9.53 (+3.8%), δ 0.067 negligible.
  - vs cost-effective: +45.08 and +37.40 (small).
- **Exploratory:** true probability instead of P_adopt: +0.34 [oracle.budget_10000.diff] at Rs 10,000, −1.14 [oracle.no_budget.diff] with no budget → classifier accuracy not the bottleneck.
- **Sensitivity** (Table tab_sensitivity, Fig fig_gain_vs_budget):
  - conclusions hold at 77 of 77 points [sens.holds] [sens.points];
  - gain vs budget: +0.2% (Rs 10k) → +1.4% (50k) → +2.7% (100k) → +9.2% (none).
- **Community** (Table tab_wards, Fig fig_ward_map):
  - 6 of 12 wards with a standout domain at 1.10× [ward.standout.1.10]; 9 at 1.05× [ward.standout.1.05]; 6 at 1.20×;
  - per-capita 1.33–1.83 t [ward.per_capita_min] [ward.per_capita_max].

## VI. Discussion
- Mechanism:
  - affordable actions' adoption rates span only 0.252–0.413 [adopt.affordable_min] [adopt.affordable_max];
  - savings span about two orders of magnitude;
  - so multiplying by P_adopt barely reorders the ranking.
- Overlap: GreenLoop and max-saving pick the identical set for 52.4% [h1.identical_sets] of households.
- Budget as the condition: the expensive, rarely adopted actions (E3 adoption 4.1% [adopt.rate.E3], T4 5.0% [adopt.rate.T4]) are filtered out by the budget for every strategy.
- Knowledge already enters through P_adopt: the quiz score is the 2nd most important feature in exp1.
- Comparison with `dietz2009wedge` and `starke2017rasch`.
- Practical note: a demo household where removing the budget lowers the expected saving (see limitations.md, cap rule).

## VII. Limitations
- Full list: `paper/limitations.md`. Pick the most important 5–6 for the paper.

## VIII. Conclusion and Future Work
- Conclusion facts: H1 not supported; H2 not supported; H3 negligible effect; the paper-vs-realised gap is large for all strategies.
- Future work:
  - **IoT smart meters and water-flow sensors**: measured rather than self-reported activity; verification that recommended actions were done.
  - a domain cap on expected (not theoretical) saving;
  - a real student pilot (30–60 participants) with the app's export;
  - real GHMC ward boundaries;
  - longitudinal follow-up;
  - India-specific per-household figures for the awareness-only actions.

## Acknowledgment
- Use `paper/acknowledgement_draft.txt`; edit it to match what the students actually did.
