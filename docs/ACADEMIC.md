# GreenLoop — Academic Pack

Paper plan · college outcome mapping · viva material.
Read `../CLAUDE.md` and `SPECIFICATION.md` first.

---

## PART A — IEEE Paper

**Target length:** 6 pages, IEEEtran conference class, two-column, 10pt.
**Write only after all experiments have run.** Every number must trace to a file in `results/`.

### Section plan

**I. Introduction** (~0.75 col)
Household emissions matter in rapidly urbanising India. Awareness alone does not change behaviour — the *attitude–behaviour gap*. Existing apps recommend by theoretical savings. State the contribution in a bulleted list of three: (1) knowledge-aware scoring formula, (2) the realised-vs-theoretical evaluation framing, (3) the community-level targeting layer.

**II. Related Work** (~1 col)
Four threads: carbon footprint calculators and their recommendation logic; environmental education / ESD platforms; behaviour-change and nudge systems in sustainability; recommender systems with constraints or user-state awareness.
**Must end with an explicit gap statement** — the FRE rubric awards top marks only when the review discusses pros and cons and then states the need for the study. Do not just list papers.
Target 18–25 references, IEEE format, overwhelmingly from the last 6 years.

**III. Proposed System** (~1.5 col)
System architecture block diagram. Then one subsection per module. State the scoring formula as a numbered equation. Include the worked example table from `CLAUDE.md` §2 — it is the clearest possible explanation of the contribution. Algorithm 1: pseudocode for recommendation selection.

**IV. Experimental Setup** (~0.75 col)
**Open with the synthetic-data statement — do not bury it.** Table of emission factors with citations. Population validation against published per-capita figures. Baseline definitions. Evaluation protocol including the user-level split. Reproducibility note (seed, code availability).

**V. Results and Discussion** (~1.5 col)
- Table I — adoption model performance vs baselines
- Table II — **strategy comparison, the headline**: realised saving, theoretical saving, adoption rate, per strategy with CIs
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

### The six-line script
1. "We built a system that reduces household carbon footprint through personalised environmental education."
2. "First we calculate the user's carbon footprint from electricity, travel, food, waste and water using standard published emission factors."
3. "Then a short quiz measures how well they understand each environmental topic."
4. "Then we recommend actions — but instead of recommending whatever saves the most CO₂ on paper, we also consider whether the user will actually do it and whether they understand the topic behind it."
5. "We compared our method against three standard approaches and achieved higher *real* carbon reduction, because users actually follow our recommendations."
6. "Finally we aggregate users by locality and map which wards have the highest emissions, so the community knows where to act first."

### Expected questions and answers

**"What is novel here?"**
Existing systems recommend by theoretical savings. We recommend by savings the user will actually realise. The formula multiplies carbon saving by adoption probability and knowledge readiness.

**"Why does a smaller saving beat a larger one?"**
Walk through the worked example: solar saves 1,200 kg but almost nobody installs it, so 1,200 × 0.05 = 60 kg realised. LED saves 180 kg but 85% do it, so 153 kg realised. *Draw this table on the board.*

**"Why does knowledge matter?"**
People do not sustain actions they do not understand. Recommending a transport action to someone with no understanding of transport emissions wastes the recommendation.

**"Where is the machine learning?"**
One classifier, gradient boosting, predicts adoption probability from user and action features. Quote the actual AUC. Note that it is calibrated, because the probability is multiplied into a score rather than just ranked.

**"Your data is synthetic — is this valid?"**
Yes, as a simulation study, and we say so openly. Every parameter comes from published sources, the population is validated against India's published per-capita emissions, and the claim is *relative* — our strategy versus baselines on identical data. A real pilot is the stated next step.

**"Why no IoT?"**
Deliberate scope decision. The current system uses self-reported data; IoT metering is the documented next phase and would replace declared behaviour with measured behaviour.

**"Why not deep learning?"**
Dataset size and feature count do not justify it, and gradient boosting outperformed logistic regression while staying interpretable. Interpretability matters when the output is advice given to a person.

### Demo sequence (5 minutes)
Profile → quiz → results page showing the three multiplied terms per recommendation → community map → `/export`, mentioning the planned pilot.
Run it once offline before the review. Have screenshots as a fallback.

---

## PART E — Publication practicalities

> **Warn the students about this explicitly.**

**Predatory conferences are widespread.** Many events advertise "IEEE" and "Scopus indexed" and are neither. Rules: verify the conference on IEEE's own official conference search, not the organiser's site. Genuine peer review takes weeks, not 48 hours. **Never pay anyone who guarantees publication.**

**Cost.** Indian IEEE conference registration typically ₹6,000–12,000 per paper.

**Timeline.** Submit → review (4–8 weeks) → accept → camera-ready → present → IEEE Xplore indexing (a further 2–6 months). To have proof before the end of VIII semester, submit **early** in the semester.

**Proof the college normally accepts:** acceptance letter + registration receipt + certificate of presentation. Do not wait on Xplore indexing — it is usually slower than the college deadline.

**Before submission:** run a plagiarism check, confirm the IEEE template version the conference specifies, and have the supervisor approve the author order and affiliation line.
