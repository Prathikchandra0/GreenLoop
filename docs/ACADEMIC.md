# GreenLoop — Academic Pack

Paper plan · college outcome mapping · viva material.
Read `../CLAUDE.md` and `SPECIFICATION.md` first.

---

## PART A — IEEE Paper

> **Updated 2026-11-30 after all experiments.** The planned headline (GreenLoop beats current apps) was **not** found. Pre-registered H1 and H2 are not supported; H3 (secondary, registered after H1 failed) shows a negligible-to-small effect with no budget. The section plan below is corrected where the results contradict it. Facts per section: `paper/outline.md`. Numbers: `paper/numbers.md`. Students write all prose (CLAUDE.md §9).

**Target length:** 6 pages, IEEEtran conference class, two-column, 10pt.
**Write only after all experiments have run.** Every number must trace to a file in `results/`.

### Section plan

**I. Introduction** (~0.75 col)
Household emissions matter in rapidly urbanising India. Awareness alone does not change behaviour — the *attitude–behaviour gap*. Existing apps recommend by theoretical savings. State the contribution in a bulleted list. ~~(1) knowledge-aware scoring formula~~ — not supported as an improvement (H2). Use instead: (1) a pre-registered comparison of four ranking rules on realised, not paper, savings; (2) the budget as the condition under which adoption-aware ranking matters; (3) the community-level layer and the offline, pilot-ready demonstrator. Acknowledge `dietz2009wedge` (potential × plasticity) as the closest prior idea.

**II. Related Work** (~1 col)
Four threads: carbon footprint calculators and their recommendation logic; environmental education / ESD platforms; behaviour-change and nudge systems in sustainability; recommender systems with constraints or user-state awareness.
**Must end with an explicit gap statement** — the FRE rubric awards top marks only when the review discusses pros and cons and then states the need for the study. Do not just list papers.
Target 18–25 references, IEEE format, overwhelmingly from the last 6 years.

**III. Proposed System** (~1.5 col)
System architecture block diagram. Then one subsection per module. State the scoring formula as a numbered equation. ~~Include the worked example table from `CLAUDE.md` §2~~ — **that example is ILLUSTRATIVE ONLY (invented numbers) and must not appear as a result.** Use the real worked example in Part D below (from `results/worked_example.json`). Algorithm 1: pseudocode for recommendation selection.

**IV. Experimental Setup** (~0.75 col)
**Open with the synthetic-data statement — do not bury it.** Table of emission factors with citations. Population validation against published per-capita figures. Baseline definitions. Evaluation protocol including the user-level split. Reproducibility note (seed, code availability).

**V. Results and Discussion** (~1.5 col)
- Table I — adoption model performance vs baselines
- Table II — **strategy comparison**: realised saving, theoretical saving, realised share, per strategy with CIs (H1 not supported — report it as the primary result)
- Table III — ablation
- Fig. — realised vs theoretical saving by strategy (the money figure)
- Fig. — ROC + calibration
- Fig. — sensitivity sweep
- Fig. — ward choropleth
Discuss *why* the gap appears, not just that it does.

**VI. Limitations** (~0.3 col)
Short, specific, unflinching. Synthetic data. Adoption-model circularity (use the scheduler-benchmark defence). No longitudinal behaviour. Self-reported activity data. Reviewers respect a paper that names its own weaknesses; it reads as competence, not apology.

**VII. Conclusion and Future Work** (~0.5 col)
**IoT lives here** and must read as deliberate roadmap, not omission:
> "Current activity data is self-reported. Integrating IoT smart energy meters and water-flow sensors would replace declared behaviour with measured behaviour, enabling automatic footprint tracking and verification of whether recommended actions were actually performed — closing the loop between recommendation and measured outcome."
Also: real-world pilot deployment, longitudinal study, regional expansion.

### Figure standards
Vector PDF for LaTeX, PNG for slides. Font ≥ 8pt at final size. Colourblind-safe palette. No chart junk. Every figure must be legible printed in greyscale.

---

## PART B — Corrected college mapping

> ⚠️ **The registered project row contains three errors. Get Mr. M Hari Krishna to approve these corrections — this feeds NBA paperwork and should not be changed by students alone.**

### Error 1 — WK11 and WK12 do not exist
The IEA knowledge profile runs **WK1–WK9 only**. Those numbers leaked across from the PO column. This is the most visible error and an NBA reviewer will spot it immediately.

### Error 2 — SDG 4 is missing
The project is literally environmental *education*. SDG 4 (Quality Education), target 4.7, is education for sustainable development. It is the single most applicable SDG and it is absent.

### Error 3 — SDG 15 is padding
The system does nothing about forests, biodiversity or land degradation. Claiming it is indefensible under questioning.

### Recommended SDG mapping
| SDG | Status | Justification |
|---|---|---|
| **4 — Quality Education** | **ADD** | Adaptive environmental literacy quiz with explanations; target 4.7 |
| **12 — Responsible Consumption** | Keep | Waste reduction and consumption actions |
| **13 — Climate Action** | Keep | CO₂e reduction; target 13.3 is explicitly education and awareness |
| **11 — Sustainable Communities** | Keep | Ward-level aggregation and priority targeting |
| 7 — Affordable Clean Energy | Keep (secondary) | Energy-efficiency and renewable actions in the catalogue |
| ~~15 — Life on Land~~ | **DROP** | Not addressed by the system |

### Recommended PO mapping
Strongly supported: **PO1, PO2, PO3, PO4, PO5, PO6, PO7, PO9, PO10, PO12**

| PO | Note |
|---|---|
| **PO4 — Conduct investigations** | **ADD.** Designed experiments, baselines, ablations, statistical tests. The strongest PO for this project and it was omitted. |
| **PO10 — Communication** | **ADD.** IEEE paper, report, presentation. Omitted despite publication being a core requirement. |
| PO8 — Ethics | Claim **only if** the paper includes the ethics subsection (nudging and autonomy; household data privacy). Otherwise padding. |
| PO11 — Project management | Thin but defensible via the optimiser's explicit cost budgets. Needs a maintained logbook and Gantt chart. |

### Recommended WK mapping
**WK1** natural sciences · **WK2** mathematics, statistics, computing · **WK3** engineering fundamentals · **WK4** specialist CSE knowledge (**ADD** — ML and algorithms; central to a CSE project, omitted) · **WK5** engineering design · **WK6** engineering practice and tools · **WK7** sustainability and societal role · **WK8** research literature (**ADD** — a formal literature review is conducted) · WK9 only with the ethics section.

### Registered technology list — coverage audit
| Listed technology | Coverage |
|---|---|
| IoT for smart energy/water management | **Future Work**, by instruction |
| AI for environmental monitoring | ✅ Footprint estimation, adoption prediction, community monitoring |
| GIS for resource planning | ✅ Module 4 ward mapping and priority planning |
| Renewable energy systems | ✅ Action catalogue (E3, E6) + quiz topic |
| Waste-to-energy solutions | ✅ Action catalogue (W1, W5) + quiz topic |
| Sustainable materials | ✅ Action catalogue (C3, C4) + quiz topic |
| Green manufacturing | ⚠️ **Do not claim.** Industrial process engineering, outside a CSE software project's scope. |

**The defensible framing:** a CSE project does not *build* a waste-to-energy plant — it educates about one and recommends it. These domain technologies appear as the system's *content*, which is the correct role for them in software.

### Course outcome coverage
| CO | Evidence |
|---|---|
| CO1 — plan and implement an investigative project | Staged build with gates |
| CO2 — modern tools and techniques | Python, scikit-learn, Flask |
| CO3 — analyse data, draw conclusions | Four-way strategy comparison with statistics |
| CO4 — regular faculty interaction | Logbook + three DRC reviews *(student responsibility)* |
| CO5 — written and oral communication | IEEE paper, report, viva |
| CO6 — extended independent investigation | Complete system + publication |

PSO1 (ML, web, algorithms) and PSO3 (publication, higher studies) are strong. PSO2 is weak — a recommender is only loosely information retrieval. Do not lean on it.

---

## PART C — Report structure (FRE rubric)

The rubric allocates: Abstract 10 · Introduction 10 · Literature Review 10 · **Methodology 30** · Results 20 · Conclusion 10 · References 5 · Writing 5.

**Methodology carries the most marks and the rubric explicitly demands flowcharts or block diagrams with procedures "in sequence, logical, complete and very clear."** Chapter 4 must contain: system architecture block diagram, data flow diagram, recommendation algorithm flowchart, module-wise pseudocode, and the Flask app screen flow.

```
1. Introduction — background, problem statement, problem identification,
   significance, objectives, scope, thesis organisation  (all 7 elements required)
2. Literature Review — threads, pros/cons, explicit gap statement
3. System Analysis — requirements, feasibility, tools
4. Methodology / Project Work — diagrams and algorithms  ← 30 marks
5. Implementation — module walkthrough with code excerpts
6. Results and Discussion — all tables and figures, with analysis
7. Conclusion and Future Work — IoT roadmap here
8. References — IEEE format, every one correct (rubric penalises per-error)
   Appendices — code listing, quiz bank, action catalogue, CO-PO mapping
```

Reference formatting is scored on an error count: >5 wrong = 2/5, all correct = 5/5. Generate the bibliography from a single `.bib` file rather than typing entries by hand.

---

## PART D — Viva preparation

### The six-line script (updated 2026-11-30 with the real results)
Say it in your own words; these are the facts each line must carry.
1. Purpose: a system that estimates a household's carbon footprint, teaches through a quiz, and recommends actions.
2. Footprint: electricity, travel, food, waste, water, from published Indian emission factors; per-capita 1.568 t in our simulated city.
3. Quiz: 15 questions, 3 per topic, each with an explanation; score smoothed (c+1)/(n+2).
4. Recommendation: rank by saving × chance of adoption × knowledge readiness instead of saving alone.
5. **Honest result:** under a Rs 10,000 budget it did NOT beat the biggest-saving approach (+0.44 kg, p = 0.337); every strategy realised only about a third of its paper saving; with no budget GreenLoop was +9.2% better, a negligible effect.
6. Community: ward map and ward priorities; 6 of 12 wards stand out at 1.10× the city average.

### The real worked example (replaces the illustrative CLAUDE.md table)
Source: `results/worked_example.json`. Independent house, 4 people, 350 kWh/month, AC 6 h/day, petrol car 800 km/month, quiz score 0.6 in every topic (readiness 0.72).

| Budget | GreenLoop plan (saving kg/yr, P_adopt, score) | Paper total | Expected total |
|---|---|---|---|
| Rs 10,000 | T1 (514.3, 0.282, 104.3) · E7 (437.1, 0.331, 104.0) · T2 (432.0, 0.284, 88.2) · E2 (220.8, 0.336, 53.4) · T7 (172.8, 0.329, 41.0) | 1777.0 | 542.9 |
| No limit | E3 solar (2982.0, 0.051, 108.8) · T1 (514.3, 0.282, 104.3) · T2 (432.0, 0.284, 88.2) · T5 (72.0, 0.402, 20.8) | 4000.3 | 447.4 |

- Points to explain on the board: score = saving × P_adopt × readiness, e.g. E3: 2982.0 × 0.051 × 0.72 ≈ 108.8.
- Solar wins with no budget although only about 5% adopt it, because its saving is so large; it fills the electricity cap, so E7 and E2 drop out.
- Expected saving FALLS (542.9 → 447.4) while paper saving rises (1777.0 → 4000.3).
- Max-saving picks the same plans for this house — the typical case (identical sets for 52.4% of households).
- The CLAUDE.md §2 solar/LED table is ILLUSTRATIVE ONLY (invented numbers). Never present it as a result.

### Expected questions and answers (facts to use)

**"What is novel here?"**
- Not the formula itself: `dietz2009wedge` already multiplied potential by behavioural plasticity; `starke2017rasch` matched advice to user ability.
- Contribution: a pre-registered, India-specific, budget-constrained comparison of four ranking rules on realised (not paper) savings, with an honest null result and the budget identified as the condition that matters; plus an offline, pilot-ready demonstrator.

**"Did your method work?"**
- H1 (primary): no — +0.44 kg vs max-saving, 95% CI [-0.09, 0.98], p = 0.337, Cliff's δ 0.002.
- It did beat cost-effective (+34.04 kg, δ 0.221) and random (+132.07 kg).
- With no budget (secondary H3, registered after H1 failed): +9.2%, δ 0.116 — negligible.
- Why report a null: pre-registration (SPEC §0) fixed the test before results; changing the claim afterwards would be dishonest.

**"Why does a smaller saving sometimes beat a larger one — and why didn't it here?"**
- Idea: realised = saving × chance of adoption; a rarely adopted big action (solar, 4.1% adoption; e-two-wheeler 5.0%) can realise less than a likely small one.
- Here: a Rs 10,000 budget already removes those expensive actions for every strategy; the remaining affordable actions have adoption rates of only 0.252–0.413, while their savings span about two orders of magnitude, so multiplying by P_adopt barely changes the order.
- Without a budget, max-saving's paper saving rises 822.77 → 1224.97 kg but its realised saving falls 256.50 → 245.46 kg — the gap the idea predicts.

**"Why does knowledge matter?"**
- Tested as H2: adding g(k) did not help — −0.83 kg at Rs 10,000 and −1.20 kg with no budget.
- Knowledge still matters through the adoption model: the quiz score is its second most important feature. g(k) on top double-counts it.

**"Where is the machine learning?"**
- One classifier predicts P(adopt); logistic regression was chosen on validation (0.608 vs 0.602 for gradient boosting), with Platt calibration.
- Test AUC 0.606. Ceilings under the simulated behaviour: 0.639 (perfect knowledge, no noise) and 0.714 (true probability) — 0.75 was unreachable for any model.
- Calibration matters because the probability is multiplied into the score: ECE 0.0157 → 0.0095.
- Using the TRUE probability instead (exploratory) changed realised saving by only +0.34 / −1.14 kg — the classifier is not the bottleneck.

**"Your data is synthetic — is this valid?"**
- Yes as a simulation study, stated openly; relative claims only (strategy vs strategy on the same households).
- Validated per domain against published statistics: electricity 144.55 vs 156 kWh/household/month, waste 0.45 vs 0.45 kg/person/day, water 146.50 vs 150 L/person/day, diet 889.02 vs 883.3 kg/person/yr, trip length 9.34 vs 8.0 km. The national 1.9 t is a different scope (context only).
- Conclusions hold at 77 of 77 sensitivity points.
- Next step: the real student pilot with the app's CSV export.

**"Why no IoT?"**
- Deliberate scope decision; activity data is self-reported. IoT meters and flow sensors are the documented next phase (measured behaviour, verification that actions were done).

**"Why not deep learning?"**
- Dataset and feature count do not justify it; gradient boosting did not beat logistic regression (0.602 vs 0.608 validation AUC); interpretability matters for advice to a person; and the AUC ceiling (0.714) is set by the behaviour itself, not the model.

**"Why did you change the AUC target?"**
- The 0.75 target was written before the behavioural model existed; even the true probability reaches only 0.714. Replaced on 2026-11-30 (dated addendum in SPEC §6, approved by the project reviewer; confirm with the supervisor) by reporting AUC against both ceilings plus ECE < 0.02. β1–β5 and noise were never tuned.

### Demo sequence (5 minutes)
Profile (use an independent house) → quiz → results page showing the three multiplied terms per recommendation → **switch the budget from Rs 10,000 to No limit** and show the biggest-saving comparison and the expected totals → community map → `/export`, mentioning the planned pilot.
Run it once offline before the review. Have screenshots as a fallback.

---

## PART E — Publication practicalities

> **Warn the students about this explicitly.**

**Predatory conferences are widespread.** Many events advertise "IEEE" and "Scopus indexed" and are neither. Rules: verify the conference on IEEE's own official conference search, not the organiser's site. Genuine peer review takes weeks, not 48 hours. **Never pay anyone who guarantees publication.**

**Cost.** Indian IEEE conference registration typically ₹6,000–12,000 per paper.

**Timeline.** Submit → review (4–8 weeks) → accept → camera-ready → present → IEEE Xplore indexing (a further 2–6 months). To have proof before the end of VIII semester, submit **early** in the semester.

**Proof the college normally accepts:** acceptance letter + registration receipt + certificate of presentation. Do not wait on Xplore indexing — it is usually slower than the college deadline.

**Before submission:** run a plagiarism check, confirm the IEEE template version the conference specifies, and have the supervisor approve the author order and affiliation line.
