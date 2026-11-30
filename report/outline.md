# College report — chapter outline (FRE rubric, docs/ACADEMIC.md Part C)

**What this is:** bullet points only. The students write every sentence (CLAUDE.md §9).
- Numbers: quote exactly from `paper/numbers.md`. IDs are in brackets.
- Rubric weights: Abstract 10 · Introduction 10 · Literature Review 10 · **Methodology 30** · Results 20 · Conclusion 10 · References 5 · Writing 5.

---

## Front matter
- Title page: the registered title "Environmental Education and Awareness for Sustainable Communities"; system name GreenLoop.
- Certificate, declaration, acknowledgement. The acknowledgement must include the AI-use disclosure (adapt `paper/acknowledgement_draft.txt`).
- Abstract (10 marks), facts only:
  - simulation study; 2,000 households [pop.households];
  - 4 strategies compared;
  - H1 not supported (+0.44 kg, p 0.337) [h1.vs_max_saving.diff] [h1.vs_max_saving.p];
  - H2 not supported;
  - H3 secondary: +9.2% with no budget, negligible effect [h3.vs_max_saving.rel];
  - working offline app + pilot-ready export.
- List of figures, list of tables, abbreviations (P_adopt, g(k), ECE, AUC, lpcd, MSW, HH).

## Chapter 1 — Introduction (all 7 elements required)
- 1.1 Background: household emissions in urban India; the simulated split diet 56.7% / electricity 24.9% / transport 11.5% [pop.share.diet] [pop.share.electricity] [pop.share.transport].
- 1.2 Problem statement: apps rank by paper saving; adoption and understanding ignored.
- 1.3 Problem identification: attitude-behaviour gap (`kollmuss2002gap`); modest predictability of behaviour (`armitage2001tpb`).
- 1.4 Significance: relative comparison of ranking rules on realised saving; education content (SDG 4.7, 13.3).
- 1.5 Objectives: footprint module; quiz; action catalogue; adoption model; recommender; community map; pre-registered evaluation; offline app.
- 1.6 Scope: synthetic city of 12 wards; India-specific factors; no IoT (future work); no real users yet.
- 1.7 Organisation of the report: one line per chapter.

## Chapter 2 — Literature Review
- Threads:
  - carbon calculators and their advice (`wynes2017gap`, `gardner2008shortlist`);
  - behaviour-change interventions (`abrahamse2005review`);
  - adoption-aware recommendation (`dietz2009wedge`, `starke2017rasch`);
  - calibrated probabilities (`niculescu2005calibration`, `platt1999probabilistic`).
- For each source: what it does, its strength, its weakness (pros/cons table).
- **Explicit gap statement**: no individual-level, India-specific, budget-constrained, pre-registered comparison of ranking rules on realised saving.
- Note: `dietz2009wedge` already multiplies potential by plasticity. State how this work differs.

## Chapter 3 — System Analysis
- Functional requirements: footprint, quiz, plan, community view, export.
- Non-functional requirements: offline; explainable; reproducible (seed 42); privacy (no identifiers).
- Feasibility: technical (Python stack); economic (free tools); operational (runs on a laptop).
- Tools: Python 3.12, numpy, pandas, scikit-learn (`pedregosa2011sklearn`), scipy, matplotlib, Flask, SQLite.
- Data sources table: `config/factors.yaml` with citations and verification status.

## Chapter 4 — Methodology / Project Work (30 marks — diagrams required)
- **4.1 System architecture block diagram:** generator → footprint → quiz → actions/savings → adoption model → recommender → community → app.
- **4.2 Data flow diagram:** household profile and quiz answers → footprint and knowledge → eligible pairs → P_adopt → score → plan → stored response → CSV export.
- **4.3 Recommendation algorithm flowchart:** filter eligible actions → score → sort → greedy add under K / budget / effort / excludes / domain cap.
- **4.4 Module-wise pseudocode:** datagen, footprint, quiz scoring (Laplace), savings with cap, adoption (behavioural model + classifier), greedy selection, ward aggregation.
- **4.5 Flask app screen flow:** consent → profile → quiz → results (budget switch) → community → export.
- 4.6 Scoring formula: score = saving × P_adopt × g(k); g(k) = 0.3 + 0.7k (k_floor 0.3 [setting.k_floor]).
- 4.7 Experimental protocol:
  - pre-registration (SPEC §0 + Addenda A, B);
  - user-level split;
  - cross-fitted P_adopt;
  - 30 repetitions [setting.reps] with common random numbers;
  - Wilcoxon + Cliff's δ.
- 4.8 Worked example (real, from results/worked_example.json): independent house, quiz score 0.6 everywhere (readiness 0.72 [we.readiness]).
  - Rs 10,000 plan: T1, E7, T2, E2, T7; paper 1777.0 [we.b10.paper]; expected 542.9 [we.b10.expected].
  - No budget plan: E3 first (saving 2982.0 [we.nb.E3.saving_kg], P_adopt 0.051 [we.nb.E3.p_adopt]); paper 4000.3 [we.nb.paper]; expected 447.4 [we.nb.expected].
  - Max-saving chooses the same sets for this house.

## Chapter 5 — Implementation
- Module walkthrough with short code excerpts: `datagen.py`, `footprint.py`, `quiz.py`, `actions.py`, `adoption.py`, `recommender.py`, `community.py`, `svgmap.py`, `app/`.
- Testing: number of tests, what they cover (hand-calculated household, equivalence, preconditions, caps, no leakage, offline checks).
- Reproducibility: every result regenerates from the scripts; figures and tables only from `results/`.

## Chapter 6 — Results and Discussion
- Population validation table (tab_validation); per-capita 1.568 t [pop.per_capita_t].
- Quiz reliability (tab_quiz): r 0.723–0.750 [quiz.r3.energy] [quiz.r3.transport].
- Adoption model (tab_adoption, fig_adoption_model):
  - AUC 0.606 [adopt.test_auc.final];
  - ceilings 0.639 / 0.714 [adopt.ceiling_no_noise] [adopt.ceiling_noise];
  - ECE 0.0157 → 0.0095.
- H1 (tab_strategies, tab_hypotheses, fig_strategy_comparison): GreenLoop 256.94 vs max-saving 256.50; not supported.
- Paper vs realised (fig_theoretical_vs_realised): about 31% realised at Rs 10,000; max-saving 20% [h3.max_saving.share] with no budget.
- H2 ablation (tab_ablation, fig_ablation): −0.83 [h2.budget_10000.diff] and −1.20 [h2.no_budget.diff].
- H3 / H3b (tab_no_budget): +9.2% / +3.8%, negligible δ.
- Sensitivity (tab_sensitivity, fig_gain_vs_budget): 77/77 [sens.holds] [sens.points].
- Community (tab_wards, fig_ward_map): 6 wards stand out at 1.10× [ward.standout.1.10].
- Discussion:
  - mechanism: adoption-rate spread 0.252–0.413 [adopt.affordable_min] [adopt.affordable_max];
  - identical plans for 52.4% [h1.identical_sets] of households;
  - role of the budget.
- Limitations section: `paper/limitations.md`.

## Chapter 7 — Conclusion and Future Work
- Conclusions: one bullet per hypothesis, plus the paper-vs-realised gap.
- Future work:
  - IoT smart energy meters and water-flow sensors (measured instead of self-reported data; verifying actions);
  - an expected-saving domain cap;
  - the student pilot;
  - real ward boundaries;
  - a longitudinal study.

## Chapter 8 — References
- Generate from `paper/refs.bib` (IEEE style); fix every NOT-VERIFIED entry first. The rubric penalises each error.

## Appendices
- A: code listing (key modules).
- B: quiz bank (30 questions with sources).
- C: action catalogue (28 actions, formulas, preconditions).
- D: CO-PO-PSO and SDG mapping (ACADEMIC.md Part B, after supervisor approval).
- E: pre-registration text (SPEC §0 and its addenda).
- F: test list.
