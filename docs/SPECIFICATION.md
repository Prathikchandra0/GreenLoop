# GreenLoop — Technical Specification

Read `../CLAUDE.md` first. All values marked **VERIFY** are ballpark figures for scaffolding and must be replaced with cited published values before the paper is written.

---

## 0. Pre-registered hypotheses

**Registered: 2026-11-29.** This section was written at the start of build stage 5, **before** the adoption model (exp1) or the strategy comparison (exp2/exp3) had been built or run. At that point `results/` held only the exp0 population checks and the quiz reliability analysis. **Do not edit this section after any exp1, exp2 or exp3 result exists.** Corrections go in a dated addendum below it, and the original text stays unchanged.

- **H1 (main claim).** Ranking actions by expected realised saving (`scaled_saving × P_adopt × g(k)`, §7) gives **higher realised CO₂ saving** than the `max_saving` and `cost_effective` strategies.
- **H2 (ablation).** The knowledge term `g(k)` adds realised saving **beyond `scaled_saving × P_adopt` alone**. P_adopt already uses the quiz score as a feature, so H2 may fail. If it does, we report that honestly, and the paper's claim becomes that knowledge enters the recommendation **through the adoption model**.

How they are tested (fixed in advance, from §7 and §9): realised saving is simulated with the true behavioural model (§6). The analysis uses the same users for every strategy, ≥30 Monte Carlo repetitions per user, and only CO₂ actions (no awareness-only ones). Comparisons use a paired Wilcoxon signed-rank test with Cliff's delta as the effect size. Effect size, not the p-value, decides practical importance. The robustness run without E3 and the per-domain cap on combined recommendations (§7) apply to both hypotheses.

### Addendum A — stage 6 protocol (registered 2026-11-29, before any stage 6 code or result)

§0 above is unchanged. This addendum was written after exp1 but **before** `recommender.py` or `exp2` existed, and no strategy-comparison result had been produced. **Do not edit it after any exp2 or exp3 result exists.**

**Set by the user:**
1. **All four strategies use identical constraints:** K = 5 actions, budget B = ₹10,000 (total cost of the recommended set), effort cap E = 12 (total effort), and the same per-domain cap and `excludes` rules.
2. **With B = ₹10,000, five actions can never be recommended by any strategy**, because each costs more than the whole budget: E3 rooftop solar (₹1,02,000 net), T4 e-two-wheeler (₹90,000), E4 5-star fridge (₹25,000), E6 solar water heater (₹25,000) and A3 rainwater harvesting (₹15,000).
3. **Stage 8 adds a "no budget" setting.** The robustness run without E3 applies to that setting, because E3 is already unreachable at B = ₹10,000.
4. **k_floor = 0.3 is fixed in advance** and is not tuned on results. It is only varied in the stage 8 sensitivity sweep.

**Implementation details fixed now by Claude, because SPEC §7 leaves them open:**

5. **Out-of-sample P_adopt.** Every household's P_adopt comes from a model that never saw that household. Households are split into 5 folds by user. For each fold, the exp1 model choice (logistic regression + Platt calibration) is refit on the other 4 folds, with Platt fitted on a 15% user-level slice of those folds, and then predicts the held-out fold. All 2,000 households are then evaluated. The training labels are the exp1 label draw.
6. **Realised outcomes.** R = 30 Monte Carlo repetitions. Each one draws fresh noise and coin flips from the true behavioural model (§6), independent of the training labels. **Common random numbers:** in a given repetition, a given household–action pair gets the same draw under every strategy, so strategies are compared on identical luck.
7. **Per-domain cap.** For both theoretical and realised saving, the sum over a household's recommended (or adopted) actions within one domain is capped at that household's footprint in that domain. During selection, an action is skipped if its domain's recommended savings already reach the domain footprint.
8. **Greedy selection.** Candidates are sorted by the strategy's key, highest first, with ties broken by catalogue order. Each is added if it keeps the set within K, B, E, `excludes` and the domain cap; otherwise it is skipped and the next one is tried. `random` uses a seeded random order and then the same greedy rule.
9. **Knowledge term.** k = the household's observed, smoothed 3-per-topic quiz score for the action's topic. g(k) = 0.3 + 0.7·k.
10. **H1 decision rule.** H1 is **supported** only if GreenLoop's mean realised saving per household is **higher than both** `max_saving` and `cost_effective`, each with a two-sided Wilcoxon signed-rank p < 0.05 on the per-household means. Effect size is Cliff's delta between the two per-household distributions, read with the thresholds of Romano et al. (2006): |δ| < 0.147 negligible, < 0.33 small, < 0.474 medium, otherwise large. The paired share of households where GreenLoop is higher is also reported. If either comparison fails, H1 is **not supported**: stop and report (the CLAUDE.md stage 6 checkpoint).

### Addendum B — secondary hypotheses (registered 2026-11-29, after H1 failed, before any no-budget run)

§0 and Addendum A above are unchanged. This addendum was written **after** the exp2 result showed H1 is not supported, and **before** any no-budget run, any E3-removed run or any stage 7 ablation existed. **Do not edit it after any of those results exist.**

**Status: H3 and H3b are SECONDARY hypotheses, written after the primary hypothesis H1 failed. The paper must say so explicitly. H1 remains the primary, reported result, and H3/H3b cannot be presented as rescuing it.**

- **H3 (no budget).** With no budget (B = ∞), and K = 5, E = 12, the per-domain cap and the `excludes` rules all unchanged, GreenLoop gives **higher realised saving** than `max_saving` and `cost_effective`. The test rule is the same as for H1 (Addendum A item 10): two-sided Wilcoxon p < 0.05 against **both** baselines, plus Cliff's delta with the Romano et al. (2006) thresholds. Everything else in Addendum A applies unchanged: cross-fitted P_adopt, R = 30 with common random numbers, the greedy rule and k_floor = 0.3.
- **H3b (no budget, without rooftop solar).** H3 still holds when E3 is removed from the catalogue. This checks that any H3 result is not driven by one expensive action.
- **Stage 7 (H2 ablation)** runs at **B = ₹10,000 as planned**, and is **repeated in the no-budget setting**. Both results are reported.

---

## 1. Emission factors — `config/factors.yaml`

Every entry carries `value`, `unit`, `source`, `verify`.

### Electricity
| Key | Value | Unit | Intended source |
|---|---|---|---|
| `grid_india` | 0.71 **VERIFY** | kg CO₂ / kWh | CEA CO₂ Baseline Database for the Indian Power Sector |

### Transport (kg CO₂ / km)
| Mode | Value |
|---|---|
| `car_petrol` | 0.150 **VERIFY** |
| `car_diesel` | 0.170 **VERIFY** |
| `car_cng` | 0.110 **VERIFY** |
| `car_electric` | 0.065 **VERIFY** (grid-dependent) |
| `two_wheeler_petrol` | 0.045 **VERIFY** |
| `two_wheeler_electric` | 0.020 **VERIFY** |
| `auto_rickshaw_cng` | 0.070 **VERIFY** |
| `bus` | 0.025 **VERIFY** (per passenger-km) |
| `metro_rail` | 0.015 **VERIFY** (per passenger-km) |
| `walk_cycle` | 0.0 |

### Diet (kg CO₂e / person / year)
*Revised 2026-11-29.* The original values (1000 / 1250 / 1600 / 2200) had no source and the higher ones resembled Western diets, so they were withdrawn. New values come from Green et al. (2018), *Sci. Total Environ.* 643:1411–1418, Table 1 (full life cycle, Indian Migration Study adults). Green et al. define diets by staple pattern, so the mapping onto our 4 categories is our own assumption and must be stated in the paper.

| Type | Value | Basis |
|---|---|---|
| `vegetarian` | 839.5 | "Wheat & pulses" pattern, 2.30 kg/day (mapping assumption) |
| `eggetarian` | 861.4 **VERIFY** | No source; midpoint of vegetarian and mixed |
| `mixed` | 883.3 | All-pattern mean, 2.42 kg/day |
| `non_veg_frequent` | 1208.2 | "Rice & meat" pattern, 3.31 kg/day |

### Waste / water / fuel
| Key | Value | Unit |
|---|---|---|
| `waste_landfill` | 0.60 **VERIFY** | kg CO₂e / kg waste |
| `waste_composted` | 0.10 **VERIFY** | kg CO₂e / kg waste |
| `waste_recycled` | 0.05 **VERIFY** | kg CO₂e / kg waste |
| `msw_organic_share` | 0.51 **VERIFY** | fraction of MSW mass (NIUA; CPHEEO 2016 gives 50–60%) |
| `msw_recyclable_share` | 0.17 **VERIFY** | fraction of MSW mass (CPHEEO 2016 gives 15–20%) |
| `water_supply` | 0.35 **VERIFY** | kg CO₂ / kilolitre |
| `lpg` | 2.98 **VERIFY** | kg CO₂ / kg LPG |

**LPG is deliberately excluded from the footprint (decided 2026-11-29).** Green et al. 2018, Appendix A Table A4 includes a separate **Cooking** stage in every food group's factor, in kg CO₂e per kg of food. Its footnote says the total adds production, storage, transport, processing & packaging, **cooking** and household waste. Cooking energy is therefore already inside the diet domain, and counting LPG as well would double count it. The `lpg` factor is kept in `factors.yaml` for reference only. *Caveat for the paper:* Table A4 does not name a cooking fuel, so we have not checked whether its per-kg cooking values match real Indian household LPG use.

### Validation anchors (revised 2026-11-29)
`exp0` checks each domain **separately** against its own published statistic. Each one passes or fails on its own. Anchors, acceptance ranges and citations are in `factors.yaml → validation`.

| Domain | Statistic | Anchor | Accept |
|---|---|---|---|
| Electricity | mean kWh / household / month | Prayas, Pune smart-meter study ≈156 | 100–200 |
| Waste | kg / person / day | NIUA 0.45 (CPHEEO range ≈0.1–0.65) | 0.34–0.56 |
| Water | litres / person / day | CPHEEO Table 2.1: 150 lpcd for metropolitan/mega cities with sewerage | 127.5–172.5 |
| Diet | kg CO₂e / person / year | Green et al. 2018 mean 883 | ±15% |
| Transport | mean trip length, km (km_month ÷ 60) | MoUD 2008: 6–7 km medium cities, ~10 km megacities | 6–10 |

The headline per-capita figure is **population-weighted** (total emissions ÷ total people). The national ≈1.9 t figure is reported only as **context**: it covers all sectors and counts CO₂ only, while we measure a household consumption footprint in CO₂e, so the two have different scopes. If a domain fails, retune the generator, **never** the factors. A factor may change only when it is corrected to a cited value.

The generator was built with these same sources in mind. Passing therefore shows calibration, not independent realism; say so in the paper.

---

## 2. Synthetic population — `greenloop/datagen.py`

`generate_population(n=2000, seed=42) -> pd.DataFrame`

| Column | Type | Distribution |
|---|---|---|
| `user_id` | int | 0…n-1 |
| `ward_id` | int | 0…11 (12 wards), non-uniform weights |
| `household_size` | int | 1 + Poisson(λ−1 = 2.2), clipped [1,8] (mean 3.2, ≈11% single-person) |
| `monthly_income` | float | Lognormal, median ₹45,000, clipped [12k, 400k] |
| `dwelling_type` | cat | apartment 0.55 / independent 0.35 / shared 0.10 |
| `electricity_kwh_month` | float | f(income, household_size, dwelling, ward) + noise |
| `has_ac` | bool | P rises with income |
| `ac_hours_day` | float | 0 if no AC, else Gamma |
| `lighting_type` | cat | incandescent / cfl / mixed / all_led — P(led) rises with income |
| `primary_mode` | cat | from transport list, conditioned on income + ward |
| `km_month` | float | Gamma, mean varies by mode |
| `secondary_mode` | cat | optional (≈40%); one of auto / bus / metro / walk-cycle / 2W petrol; never equal to primary; `"none"` if absent |
| `secondary_km_month` | float | *Added 2026-11-29 (approved).* 0 if no secondary mode; else Gamma(shape 3), mean = 25% of that mode's primary-use mean distance. Needed so that Σ_modes in Module 1 has a distance for every mode |
| `diet_type` | cat | from diet list |
| `waste_kg_person_day` | float | 0.20–0.65 kg/person/day (CPHEEO range), rises with income; city mean ≈0.45 (NIUA) |
| `waste_kg_day` | float | **household** total = `waste_kg_person_day × household_size` |
| `segregates_waste` | bool | P ≈ 0.25 |
| `composts` | bool | P ≈ 0.08, needs independent dwelling |
| `water_kl_month` | float | f(household_size, income) |
| `env_attitude` | float | Beta(2,2) — latent pro-environment disposition |
| `social_connectivity` | float | Beta(2,3) — exposure to community norms |
| `true_knowledge_{topic}` | float ×5 | Beta, mean rises with education proxy |

**Ward structure matters.** Wards must differ systematically — some high-income/high-AC, some transport-heavy, some waste-heavy — so Module 4's map shows real variation rather than noise. Define 4 ward archetypes and assign 3 wards to each.

`env_attitude`, `social_connectivity` and `true_knowledge_*` are **latent** — used to generate quiz responses and adoption outcomes, but never given to any model as a feature. Models see only observed quiz scores.

---

## 3. Module 1 — Footprint · `greenloop/footprint.py`

```
compute_footprint(user_row, factors) -> dict
```

Returns per-domain kg CO₂e/year plus total:
`{electricity, transport, diet, waste, water, total}`

| Domain | Formula |
|---|---|
| Electricity | `kwh_month × 12 × grid_india` |
| Transport | `Σ_modes km_month × 12 × factor[mode]` |
| Diet | `diet_factor × household_size` |
| Waste | `waste_kg_day × 365 × effective_factor`, with `effective_factor = organic_share × (composts ? composted : landfill) + recyclable_share × (segregates ? recycled : landfill) + (1 − organic − recyclable) × landfill`. `waste_landfill` is a mixed-waste factor, so any mass not diverted uses it unchanged |
| Water | `water_kl_month × 12 × water_supply` |

No cooking-fuel (LPG) term: cooking is already inside the diet factors (see §1).

**Unit test:** a hand-calculated test household (approved 2026-11-29) must reproduce to within 1 kg. The `CLAUDE.md` §2 example is illustrative only and is not used as a test.

---

## 4. Module 2 — Quiz · `config/quiz.yaml` + `greenloop/quiz.py`

Five topics: `energy`, `transport`, `waste`, `water`, `consumption`.

Question bank: **30 questions**, 6 per topic, each with `id`, `topic`, `difficulty` (easy/medium/hard), `text`, `options` (4), `answer_index`, `explanation`.

Content must be factually correct and India-relevant. The `explanation` field is shown after answering — this is the *education* half of the project.

- Administer **15 questions: 3 per topic, one easy, one medium and one hard** (decided 2026-11-29; originally 10 questions, 2 per topic, see below).
- **Options are shuffled for every user** with the seeded rng when the quiz is shown, and scoring follows the shuffled positions. Stored correct positions are also balanced (A 8, B 8, C 7, D 7). Medium and hard questions use plausible misconceptions as distractors.
- `knowledge_score[topic] ∈ [0,1]` = fraction correct in that topic.
- With only 3 questions/topic the raw score is coarse (0, ⅓, ⅔, 1). **Apply Laplace smoothing:** `(correct + 1) / (attempted + 2)`, giving 0.2 / 0.4 / 0.6 / 0.8. Document this — a reviewer will ask.

**Question design (added 2026-11-29).** The topic score feeds the recommender as *knowledge readiness*, so each question must test knowledge needed to **act** on the actions in §5. Rule: at least 3 of each topic's 6 questions are `kind: practical`, each with a non-empty `linked_actions` list of §5 action ids. Every question also carries a `source` field, and any number in it must match `factors.yaml` or a named source. Question ids use a `Q` prefix (QE1…) so they are never confused with action ids (E1…).

**Selection rule:** each topic gets one question at each difficulty level, chosen at random from the 2 bank questions at that level. The 15 questions split 5/5/5. The old 2-per-topic rule (rotating which level is left out, a 3/3/4 split) is kept in code only for the reliability comparison.

**Simulating responses for experiments:** `P(correct) = sigmoid(a·(true_knowledge[topic] − 0.5) − b·difficulty + ε)`, with difficulty easy = −1, medium = 0, hard = +1 and ε ~ N(0, σ) drawn per answer. Centring at 0.5 is our addition: it gives an average user about a 50% chance on a medium question. Values used: a = 8, b = 1, σ = 0.5. These are ordinary values: a = 8 is roughly an IRT discrimination of 1.4 per SD of ability.

**Reliability (measured 2026-11-29, seed 42, n = 2000, options shuffled; `results/quiz_reliability.json`)** — Pearson r between observed quiz score and latent true knowledge:

| Setting | energy | transport | waste | water | consumption |
|---|---|---|---|---|---|
| **3 per topic, a = 8 (used)** | **0.723** | **0.750** | **0.732** | **0.748** | **0.743** |
| 2 per topic, a = 8 (original design) | 0.664 | 0.652 | 0.652 | 0.673 | 0.664 |
| 2 per topic, no luck (reference) | 0.878 | 0.878 | 0.869 | 0.874 | 0.858 |
| 3 per topic, no luck (reference) | 0.939 | 0.940 | 0.933 | 0.941 | 0.922 |

"No luck" means answers are fully determined by knowledge, with each question keeping its difficulty threshold (a = 1000, b = 125, σ = 0).

Slope sweep, mean r over topics:

| a | 2 per topic | 3 per topic |
|---|---|---|
| 6 | 0.564 | 0.653 |
| 8 | 0.661 | 0.739 |
| 10 | 0.726 | 0.788 |
| 14 | 0.792 | 0.841 |

With 3 per topic, r ≈ 0.72–0.75: at or just under the 0.75 guide value. The coefficients were not tuned to reach it.

---

## 5. Action catalogue — `config/actions.yaml`

28 actions. Each has: `id`, `topic`, `domain`, `name`, `description`, `formula` (a one-line text explanation), `requires` (preconditions), `excludes`, `cost_inr`, `cost_verify`, `effort` (1–5), `visibility` (1–5, our own judgement — verify) and `awareness_only`.

> **Revised 2026-11-29: `config/actions.yaml` and `greenloop/actions.py` are now authoritative.** The `base_saving_kg` columns in the tables below were rough placeholders written before any cited data existed. Several were inconsistent with it: C1 was 110 kg against a 44 kg/person/yr gap in Green et al., and the water actions exceeded a household's whole water footprint (about 58 kg). Those columns are **retired**. Every saving is now **computed from the household's own data**, `factors.yaml` and the cited or "(verify)" parameters in `actions.yaml`, and each formula fits on one line. The cost and effort columns still apply. Costs are marked verify, and E3 is shown **net of the PM Surya Ghar subsidy** (₹1,80,000 − ₹78,000 = ₹1,02,000).
>
> **Awareness-only actions:** W3, W4, C3, C4 and C5. No solid cited per-household CO₂ figure was found for them (one search each). C5's only figure, about 22 kg CO₂e per person per year, came via a secondary source, and another source gives about 3 kg. They have `awareness_only: true` and no saving. The app may show them, but they are **excluded from every CO₂ experiment**, so the CO₂ experiments use **23 actions**.

**Savings must scale with the user's own profile** — LED retrofit saves more in a high-lighting-load household. Each saving is capped at the household's own footprint in the action's `domain` (an action cannot save more than the domain emits). E4 (fridge), E5 (standby) and A1 (leak) are the same for every household, because the generator has no fridge, standby or leak data. A4 scales only with household size.

### Energy
| id | Action | base_saving_kg | cost_inr | effort |
|---|---|---|---|---|
| E1 | Replace all bulbs with LED | 180 | 1,500 | 1 |
| E2 | Set AC to 24°C instead of 20°C | 320 | 0 | 2 |
| E3 | Rooftop solar PV (3 kW) | 2,400 | 180,000 | 5 |
| E4 | Upgrade to 5-star refrigerator | 250 | 25,000 | 3 |
| E5 | Eliminate standby power draw | 80 | 0 | 2 |
| E6 | Solar water heater | 600 | 25,000 | 4 |
| E7 | Use ceiling fan in place of AC where viable | 400 | 0 | 2 |

### Transport
| id | Action | base_saving_kg | cost_inr | effort |
|---|---|---|---|---|
| T1 | Public transport 3 days/week | 150 | 0 | 3 |
| T2 | Carpool for commute | 300 | 0 | 3 |
| T3 | Walk/cycle trips under 2 km | 90 | 0 | 2 |
| T4 | Switch to electric two-wheeler | 180 | 90,000 | 4 |
| T5 | Combine errands into one trip | 70 | 0 | 1 |
| T6 | Maintain tyre pressure and servicing | 60 | 1,000 | 1 |
| T7 | Work from home one day/week | 200 | 0 | 2 |

### Waste  *(covers "waste-to-energy" from the registered technology list)*
| id | Action | base_saving_kg | cost_inr | effort |
|---|---|---|---|---|
| W1 | Home composting of food waste | 120 | 1,200 | 3 |
| W2 | Segregate dry and wet waste | 60 | 200 | 2 |
| W3 | Route e-waste to authorised recycler | 40 | 0 | 2 |
| W4 | Refuse single-use plastic | 25 | 150 | 1 |
| W5 | Join community biogas / waste-to-energy scheme | 180 | 500 | 3 |

### Water
| id | Action | base_saving_kg | cost_inr | effort |
|---|---|---|---|---|
| A1 | Repair leaking taps | 45 | 500 | 1 |
| A2 | Install low-flow aerators | 70 | 800 | 2 |
| A3 | Rainwater harvesting | 150 | 15,000 | 4 |
| A4 | Reuse RO reject water | 35 | 0 | 2 |

### Consumption  *(covers "sustainable materials")*
| id | Action | base_saving_kg | cost_inr | effort |
|---|---|---|---|---|
| C1 | One meat-free day per week | 110 | 0 | 2 |
| C2 | Buy local and seasonal produce | 90 | 0 | 2 |
| C3 | Repair rather than replace appliances | 130 | 2,000 | 3 |
| C4 | Choose recycled / sustainable-material goods | 80 | 1,000 | 2 |
| C5 | Reduce new clothing purchases | 100 | 0 | 2 |

**Preconditions** (enforced in `actions.py`, revised 2026-11-29):

- E1: not if all-LED.
- E2 and E7: need AC.
- E3, E6, W1 and A3: need an independent dwelling.
- T1: needs a private vehicle whose factor is above the bus factor, which rules out e-two-wheelers.
- T2: needs a car.
- T3, T5 and T6: need a private vehicle.
- T4: needs a petrol two-wheeler as the main or second mode.
- T7: main mode is not walking/cycling.
- W1 and W5: not if already composting.
- W2: not if already segregating.
- C1: mixed or non_veg_frequent only (eggetarians already eat no meat).

**W1 and W5 are mutually exclusive** (`excludes`), because both divert the same organic waste.

---

## 6. ML component — Adoption model · `greenloop/adoption.py`

Predicts **P(user adopts action)**.

### Label generation (simulation only — never seen by the model)
```
cost_barrier   = cost_inr / (monthly_income × 3)
logit = β0
      − β1 · cost_barrier
      − β2 · (effort / 5)
      + β3 · true_knowledge[topic]
      + β4 · env_attitude
      + β5 · social_connectivity · visibility/5
      + ε,     ε ~ Normal(0, 0.6)
adopted ~ Bernoulli(sigmoid(logit))
```
Starting coefficients: `β0=-0.5, β1=2.5, β2=1.8, β3=1.5, β4=1.2, β5=0.8`.

**Used (2026-11-29): β0 = −1.51**, with β1–β5 and σ = 0.6 unchanged. With β0 = −0.5 the adoption rate was 50.7%, outside the 25–35% target. Only the intercept was moved: bisection on β0 to a 30% target gave −1.5066, rounded to −1.51, and the rate became 30.6%.
Target overall adoption rate ≈ 25–35%. The noise term is essential — without it the task is trivially learnable and the AUC is meaningless.

### Features the model actually receives
User: income band, household size, dwelling type, domain footprints, **observed quiz score** for the action's topic, ward archetype.
Action: topic (one-hot), cost, effort, visibility, scaled saving, cost-to-income ratio.

> The model never sees `true_knowledge`, `env_attitude` or `social_connectivity`. It sees the noisy quiz score as a proxy. This gap is what makes the task non-trivial.

### Model and protocol
- `GradientBoostingClassifier` or `HistGradientBoostingClassifier`
- Baselines: majority class, logistic regression
- **Split by `user_id`, not by row** — 70/15/15 train/val/test. A user-action pair leaking across the split inflates AUC; state the protocol in the paper.
- Report: accuracy, precision, recall, F1, ROC-AUC, Brier score, calibration curve
- **Calibration matters more than accuracy here** — the probability is multiplied into the recommendation score, so it must be meaningful, not just rank-correct. Apply isotonic or Platt calibration on the validation split and report before/after.

**Protocol as run (2026-11-29, `experiments/exp1_adoption_model.py`):**

- Labels come from the behavioural model with the true hidden traits. Only CO₂ actions and only eligible pairs are used: 29,211 pairs, 2,000 users, 23 actions.
- The model sees the 3-per-topic shuffled quiz score as its only knowledge signal. Hidden traits and income in rupees are excluded; the income band and the cost-to-income ratio are included.
- Users are split 70/15/15: 1,400 / 300 / 300 users, or 20,422 / 4,320 / 4,469 pairs.
- The model is chosen on validation AUC. The calibration method (none, Platt or isotonic) is chosen by 5-fold cross-fitting inside validation, with folds grouped by user. The test split is evaluated in one frozen pass.

**Result: the stage-5 gate (test AUC ≥ 0.75) FAILS.**

- Logistic regression was chosen (val AUC 0.608 vs HistGB 0.602), with Platt calibration.
- **Test AUC is 0.606.** Test Brier goes from 0.2039 to 0.2036 after calibration, and ECE from 0.0157 to 0.0095.
- The ceilings under the SPEC behavioural model (validation): an oracle using the hidden traits without the noise gets AUC 0.639, and the true probability *including* its noise draw gets **0.714**. **AUC 0.75 is therefore unreachable by any model** with these SPEC coefficients: the remaining randomness is the Bernoulli draw itself.
- The simulation was **not** tuned to reach 0.75.

**Addendum — stage 5 gate replaced (2026-11-29, approved by the user).** The AUC ≥ 0.75 target was set in this spec before the behavioural model existed, and it is unreachable under that model: even the true probability scores only 0.714. **New gate:**
- report test AUC next to **both ceilings**: the oracle without noise (hidden traits, noise-free logit) and the oracle with noise (the true probability);
- **test ECE < 0.02**.

Result: test AUC 0.606 against ceilings of 0.633 (test) and 0.714 (validation), and test ECE 0.0095. **The gate passes.** β1–β5 and σ are unchanged. *Context for the paper:* behaviour is only modestly predictable even with rich psychological measures. Armitage & Conner (2001), *Br. J. Soc. Psychol.* 40:471–499, a meta-analysis of 185 studies, found that the Theory of Planned Behaviour "accounted for 27% and 39% of the variance in behaviour and intention", and only R² = .21 for objectively measured behaviour. (Confirmed from the abstract; the full text was not read.)

**What exp1 reports in the paper:** test AUC, Brier score, ECE, the calibration curve, and the two ceilings. **Accuracy, precision, recall and F1 at a 0.5 threshold are NOT reported as results.** No predicted probability reaches 0.5, so every household is classified "not adopted": precision and recall are 0, and accuracy (0.696) just equals the majority-class baseline. The recommender uses the calibrated probability, never a 0/1 decision. The exp1 script still writes these numbers to the JSON for completeness.

---

## 7. Module 3 — Recommender · `greenloop/recommender.py` ⭐

This is the contribution. Do not change the formula without asking.

```
score(u, a) = scaled_saving(u, a) × P_adopt(u, a) × g(knowledge(u, topic(a)))

g(k) = k_floor + (1 − k_floor) · k        # k_floor = 0.3
```

`k_floor` prevents a zero-knowledge topic from zeroing the score outright — it dampens rather than eliminates. Justify this choice in the paper and include `k_floor` in the sensitivity sweep.

Select top-`K` (default K=5) eligible actions by score, subject to a budget `B` (default ₹10,000) and effort cap `E` (default 12). Greedy selection by score under the constraints — **not** a DP knapsack. Greedy is near-optimal at this scale and far easier to defend in a viva. Note this reasoning in a code comment.

### The four strategies to compare
| Name | Selection rule |
|---|---|
| `random` | K eligible actions at random |
| `max_saving` | highest `scaled_saving` — *the baseline representing current apps* |
| `cost_effective` | highest `scaled_saving / (cost + 1)` |
| `greenloop` | highest `score` as above |

### Measuring the outcome
For each user and each strategy, simulate whether each recommended action is adopted, using the **true** behavioural model from §6 (not the classifier — the classifier is the system's belief; the behavioural model is ground truth).

```
realised_saving = Σ_{a ∈ recommended}  scaled_saving(u,a) × 1[adopted]
theoretical_saving = Σ_{a ∈ recommended} scaled_saving(u,a)
```

Average over ≥30 Monte Carlo repetitions per user to reduce variance.

**Recorded for stage 8 (exp4 sensitivity, 2026-11-29):** besides `k_floor`, B, K, σ and the β coefficients, the sweep must include the key action assumptions in `actions.yaml`: `commute_share_of_km`, `fan_replace_share`, `ac_degrees_raised`, `public_transport_share` and `water_heating_max_share`. It must also include the Module 4 threshold of 1.10× (§8).

**Recorded for stage 6 (2026-11-29, user-approved):**
1. **Per-domain cap on combined recommendations.** Each action is capped on its own, but overlapping actions can double count: E2 and E7 both cut AC use, all transport actions cut the same km, and C1 and C2 both act on diet. The sum of recommended savings within a domain must not exceed that domain's footprint, for theoretical and realised savings alike.
2. **Mutually exclusive actions** (`excludes`, e.g. W1/W5) can never both be recommended.
3. **Robustness run without E3 (rooftop solar).** Repeat the full strategy comparison with E3 removed from the catalogue, so the result cannot be explained by one expensive action. E3 is eligible for 34% of households, with a mean capped saving of 1,362 kg/yr.
4. **Awareness-only actions** (W3, W4, C3, C4, C5) are excluded from every strategy and every CO₂ metric.

---

## 8. Module 4 — Community · `greenloop/community.py` + `svgmap.py`

- Aggregate users by `ward_id`: mean total footprint, per-domain means, mean knowledge per topic, adoption rate.
- Identify each ward's **main emission problem** = the domain whose per-capita value is furthest **above the city average** (largest ward ÷ city ratio), *not* its largest raw domain. Diet is the largest raw domain everywhere, so the raw rule would be uninformative (approved 2026-11-29). Also identify its **weakest knowledge topic**.
- **Threshold (recorded 2026-11-29; implement at stage 9):** a domain counts as the ward's main problem only if its ratio to the city average is **≥ 1.10**. If no domain reaches 1.10×, label the ward **"no single domain stands out"**. Without this, peri-urban wards would be labelled "water" or "diet" at 1.00–1.02×, which is meaningless. The threshold goes in the `exp4` sensitivity notes.
- Emit a priority recommendation per ward: *"Ward 7 — highest emissions, transport-dominated, weakest topic: transport. Prioritise transport awareness."*
- ~~Optional K-means~~ **Dropped (user decision, 2026-11-30).** The 12 wards were *generated* from 4 archetypes in `datagen.py`. Clustering the ward features would only rediscover the structure we put in, which is circular, so it is not done and not reported.

**Map rendering:** hand-written SVG. Define 12 ward polygons as a static coordinate list (a stylised grid/hex layout is fine — it does not need real geography). Colour-fill by mean footprint on a sequential scale, with a legend and ward labels. Must render with no network access. Output both standalone `.svg` and an embeddable snippet for the Flask app.

**As built (2026-11-30):**
- Per-capita figures are computed as ward emissions ÷ ward people.
- The main problem is the domain with the highest ward ÷ city ratio, provided it is ≥ 1.10×; otherwise "no single domain stands out". The rule is also reported at 1.05× and 1.20×.
- Recommendation shares come from GreenLoop at B = ₹10,000, read from the exp2 run itself (`results/exp2_per_user.csv`).
- The map is a **stylised** 3 × 4 hexagon grid, **not real geography**. It is coloured on a 5-step viridis scale (colourblind-safe, light = low, dark = high), with ward labels, `<title>` tooltips and a legend. It is fully offline: no fonts, tiles or external links.
- **Real GHMC ward boundaries are future work.**
- Outputs: `figures/ward_map.svg` (standalone) and `figures/ward_map_snippet.svg` (for the Flask app).

---

## 9. Experiments

| Script | Produces |
|---|---|
| `exp0_validate_population.py` | Per-domain validation against published statistics (§1); distribution plots; per-ward domain ratios to city average |
| `exp1_adoption_model.py` | Classifier metrics, ROC curve, calibration curve, confusion matrix, feature importances |
| `exp2_strategy_comparison.py` | **Main result.** Mean realised saving per strategy, with 95% CI; Wilcoxon signed-rank, GreenLoop vs each baseline; Cliff's delta effect size; theoretical-vs-realised gap |
| `exp3_ablation.py` | Remove `P_adopt`; remove `g(k)`; remove both. Isolates each term's contribution |
| `exp4_sensitivity.py` | Sweep `k_floor`, budget B, K, noise σ, β coefficients. Show the ranking is stable |
| `exp5_community.py` | Ward table, SVG map, per-ward priorities |

All write to `results/*.csv` and `results/*.json`. `make_figures.py` reads only from `results/` — never recomputes.

### Statistics
Paired tests across users (same users, different strategies). Report effect sizes alongside p-values. With n=2000 everything is significant; **effect size is what matters** and the paper must say so.

---

## 10. Flask app — `app/`

Five routes, no login, SQLite or in-memory.

| Route | Purpose |
|---|---|
| `/` | Landing + start |
| `/profile` | Footprint questionnaire |
| `/quiz` | 10 questions, explanation shown after each |
| `/results` | Footprint breakdown chart, knowledge radar, **top-5 action plan with reasons** |
| `/community` | SVG ward map + priorities |
| `/export` | CSV download of all collected responses |

`/export` exists specifically to enable the real-world pilot described in `CLAUDE.md` §8.

The `/results` page must show **why** each action was recommended — the three multiplied terms, in plain language. This is the viva demo moment.

Must run fully offline: no CDN links, no web fonts, no map tiles. Vendor any CSS locally.

---

### As built (stage 10, 2026-11-30)

**Run steps (Windows; works offline once installed):**

```
cd greenloop-handoff
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python experiments\exp5_community.py     # only if results/exp5_* or figures/ward_map_snippet.svg are missing
python -m app
```

Then open **http://127.0.0.1:5000**. The app binds to 127.0.0.1 only, with debug off. On the first start it trains the adoption model once (about a minute) and saves it to `app/model/adoption_model.joblib`. Responses are stored in `app/data/pilot.db`. Both folders are git-ignored. Stop the app with Ctrl+C.

**Pages:**
- `/` — consent (anonymous, research only, checkbox required)
- `/profile` — questionnaire with field-level validation messages
- `/quiz` — 15 questions (3 per topic), options shuffled per participant, explanation after each answer
- `/results` — footprint chart, knowledge chart, the top-5 plan with a budget switch (₹10,000 / no limit) and reasons, and the awareness-only actions listed separately with "no CO2 estimate"
- `/community` — the ward map snippet and the ward priorities
- `/export` — a CSV of all responses

**Same pipeline as the paper.** The plan uses `footprint.compute_footprint`, `actions` savings, `adoption.build_pairs`, the trained P_adopt and `recommender.select` with the GreenLoop score (K = 5, effort cap 12, per-domain cap, excludes, k_floor 0.3). Quiz scoring calls `quiz.score_quiz`.

**P_adopt for real users** comes from `adoption.train_full_model()`: logistic regression + Platt (the exp1 choice), trained **once on the full simulated population**. **Adoption estimates for real users therefore come from a model trained on simulated data.** The results page says so.

**Profile → model inputs:**
- Income band maps to a rupee value at the middle of the band (₹18k / 37.5k / 75k / 150k).
- Water defaults to 150 lpcd and waste to 0.45 kg/person/day; the user can override both.
- The ward's archetype is taken from the stylised ward the user picks.

**Privacy:**
- No names, phone numbers, emails or addresses are collected.
- Each participant is a random 12-character code.
- Only the date (not the time) is stored.
- The export contains no personal identifiers.
- `/export` has no password. It is protected only by the app being bound to the local machine, so run the pilot on a laptop you control.

**Offline:** there are no CDN links, web fonts or external scripts. Charts are inline SVG drawn on the server, and the stylesheet is local. Tests check every template and rendered page for external URLs.

**Before the pilot:** the students **must confirm with their supervisor whether college ethics approval is needed** before collecting data from real participants, and keep a record of that decision.

**Pilot on several laptops:** the app binds to 127.0.0.1, so each laptop runs its own copy with its own `app/data/pilot.db`. Run it on as many laptops as needed and **merge the exported CSVs** afterwards. Every row has a unique random `response_id`, so the files can simply be concatenated; drop duplicate header lines.

**Results-page comparison (added 2026-11-30, app only):** under the GreenLoop plan, the page also shows what a "biggest saving on paper" app would pick: `recommender.select` with `max_saving`, the same budget and the same limits. For both plans it shows the total paper saving (with the study's per-domain cap) and the total **expected** saving (sum of saving × P_adopt), labelled as estimates from simulated data. Nothing used by the experiments was changed. Rupee amounts use Indian grouping (Rs 1,02,000).

## 11. Testing

`pytest` covering: footprint arithmetic against hand-computed values; action precondition enforcement; scaled saving never exceeding its domain footprint; quiz scoring including the smoothing; reproducibility (same seed → identical output); user-level split containing no leaked `user_id`.

---

## 13. Stage 12 deliverable — the paper kit (recorded 2026-11-30)

The students write all paper and report prose themselves. Stage 12 produces only the following:

1. **Result tables** as LaTeX (`paper/tables/*.tex`), generated by a script from `results/` only.
2. **Figures** (PNG + PDF) generated by `experiments/make_figures.py` from `results/` only.
3. **`paper/references.bib`**, with every entry checked against the source (authors, year, title, venue, pages, DOI).
4. **Per-section fact outlines** (`paper/outline/*.md`): for each IEEE section, bullet points listing the facts, numbers (each with its `results/` file), citations and limitations that belong there. These contain **no ready-made sentences** that could be pasted into the paper.
5. **A draft IEEE acknowledgement** disclosing that AI (Claude) was used to write the code, the simulation and the experiments.

Claude may review student drafts by checking numbers against `results/` and flagging unclear or unsupported sentences, but does not rewrite paragraphs. No text is copied from other papers: sources are summarised and cited. No project text goes anywhere public before the paper is accepted.

---

## 12. Results log

Results are written here only after they exist, and never edit §0 or its addenda.

### Stage 6 — exp2, primary hypothesis H1 (2026-11-29)

**H1: NOT SUPPORTED.** Run: seed 42, 2,000 households, R = 30, K = 5, B = ₹10,000, E = 12, k_floor = 0.3. Source: `results/exp2_summary.json`. Mean realised saving per household (kg CO₂e/yr, 95% CI):

| Strategy | Realised | Theoretical |
|---|---|---|
| random | 124.87 [119.11, 130.63] | 394.66 |
| max_saving | 256.50 [245.27, 267.73] | 822.77 |
| cost_effective | 222.90 [211.26, 234.55] | 715.58 |
| greenloop | 256.94 [245.72, 268.16] | 815.76 |

GreenLoop compared with each baseline:
- **vs max_saving:** +0.44 kg [−0.09, 0.98], Wilcoxon p = 0.337, Cliff's δ = 0.002 (negligible). **Not significant.**
- **vs cost_effective:** +34.04 kg [32.48, 35.60], p ≈ 7e-256, δ = 0.221 (small).
- **vs random:** +132.07 kg, δ = 0.486 (large).

Every strategy realises about 31% of its theoretical saving. The result was reproduced independently by the user, and the code was reviewed with no bug found.

**Mechanism (descriptive, not a test).** At B = ₹10,000 five actions can never be recommended (E3, T4, E4, E6, A3). These include the ones with high paper saving and low adoption: E3 is adopted in 4.1% of cases and T4 in 5.0% (exp1). The **18 affordable CO₂ actions** have population adoption rates of only **0.252 (W1) to 0.413 (T5)**, at most a 1.64× spread (`results/exp1_metrics.json`). Their mean savings, by contrast, range over about two orders of magnitude: from 2.4 kg (A4) to 434 kg (T2) per eligible household, about 180× (stage 4 population table, CHANGELOG).

Multiplying by P_adopt can only reorder two actions whose savings differ by less than about 1.6×. That is too little to change the ranking much, **even with a perfect adoption model**. Within one household, the attitude term and most of the social term are the same for every action. They move all of that household's actions up or down together and so cannot reorder them; only cost, effort, topic knowledge and visibility differ between actions.

As a result, GreenLoop and max_saving choose the identical set for 52.4% of households, and share 4.44 of their 5 actions on average (`results/exp2_per_user.csv`). The secondary hypotheses written after this result are in §0 Addendum B.

### Stage 7 + Addendum B runs (2026-11-30)

Protocol identical to exp2: the same 2,000 households, cross-fitted P_adopt, R = 30 with common random numbers, K = 5, E = 12, per-domain cap, excludes, k_floor = 0.3. No setting, β or noise value was changed. Shared harness: `greenloop/evaluation.py`. Both scripts check that they **reproduce exp2 exactly** at B = ₹10,000, and both pass. Sources: `results/exp3_ablation_summary.json` and `results/exp2b_no_budget_summary.json`.

**Summary of hypotheses**

| Hypothesis | Setting | Comparison | Mean diff kg/yr [95% CI] | Wilcoxon p | Cliff's δ | Verdict |
|---|---|---|---|---|---|---|
| H1 (primary) | B = ₹10,000 | GreenLoop vs max_saving | +0.44 [−0.09, 0.98] | 0.337 | 0.002 negligible | **not supported** |
| | | GreenLoop vs cost_effective | +34.04 [32.48, 35.60] | 7e-256 | 0.221 small | |
| H2 | B = ₹10,000 | full vs saving × P_adopt | **−0.83** [−1.11, −0.55] | 1e-10 | −0.003 negligible | **not supported** (g(k) slightly *lowers* realised saving) |
| H2 (repeat) | no budget | full vs saving × P_adopt | **−1.20** [−1.61, −0.78] | 2e-11 | −0.005 negligible | **not supported** |
| H3 (secondary) | no budget | GreenLoop vs max_saving | +22.53 [20.22, 24.84] | 6e-123 | 0.116 **negligible** | supported by the rule |
| | | GreenLoop vs cost_effective | +45.08 [41.97, 48.18] | 7e-219 | 0.244 small | supported by the rule |
| H3b (secondary) | no budget, E3 removed | GreenLoop vs max_saving | +9.53 [8.62, 10.44] | 5e-92 | 0.067 **negligible** | supported by the rule |
| | | GreenLoop vs cost_effective | +37.40 [35.75, 39.05] | 1e-254 | 0.244 small | supported by the rule |

H3 and H3b meet the pre-registered decision rule (higher mean and p < 0.05), but **against max_saving their effect sizes are negligible** by the pre-registered Romano thresholds. In relative terms the gain is +9.2% (H3) and +3.8% (H3b). Per §0, effect size, not the p-value, decides practical importance. H3 and H3b are **secondary hypotheses registered after H1 failed**.

**Ablation: mean realised kg/yr per household [95% CI]**

| Variant | B = ₹10,000 | No budget |
|---|---|---|
| saving only (= max_saving) | 256.50 [245.27, 267.73] | 245.46 [233.77, 257.16] |
| saving × P_adopt | **257.77** [246.54, 269.00] | **269.18** [257.56, 280.81] |
| saving × g(k) | 256.61 [245.39, 267.82] | 245.42 [233.74, 257.10] |
| full GreenLoop | 256.94 [245.72, 268.16] | 267.99 [256.37, 279.61] |

- **P_adopt term on its own** (saving × P_adopt vs max_saving): +1.27 kg at ₹10,000 (p = 7e-7, δ = 0.005) and **+23.72 kg with no budget** (p = 5e-144, δ = 0.120, negligible).
- **g(k) term on its own** (saving × g(k) vs max_saving): +0.11 kg (p = 0.42) and −0.04 kg (p = 0.38). No effect.
- **Reading:** whatever GreenLoop gains comes from the adoption term. The knowledge term adds nothing on its own and slightly lowers realised saving when added on top of P_adopt. That matches the H2 caveat in §0: knowledge enters through the adoption model, where the quiz score is the second most important feature (exp1).

**No-budget settings: all strategies, mean realised [theoretical] kg/yr**

| Strategy | No budget | No budget, E3 removed |
|---|---|---|
| random | 121.73 [494.53] | 113.01 [395.62] |
| max_saving | 245.46 [1,224.97] | 250.78 [889.29] |
| cost_effective | 222.91 [715.68] | 222.91 [715.68] |
| greenloop | 267.99 [1,093.36] | 260.31 [862.21] |

Without a budget, max_saving's theoretical saving rises by 49% (822.77 → 1,224.97) but its **realised saving falls** (256.50 → 245.46), and only 20% of its paper saving is realised. This is the mechanism the project set out to show, in its weak form: the expensive, rarely adopted actions (E3, E4, ...) start being recommended. GreenLoop avoids some of them.

**EXPLORATORY ONLY (not a hypothesis): GreenLoop using the true behavioural probability**
- At B = ₹10,000: 257.29 kg, which is +0.34 vs GreenLoop with the classifier (p = 0.006, δ = 0.001).
- With no budget: 266.85 kg, which is −1.14 vs GreenLoop with the classifier (p = 0.97).
- A perfect adoption model does **not** improve on the classifier. **The weak classifier (AUC 0.61) is not what limits GreenLoop's gain.** The limit is the small spread of adoption probabilities between actions (see the stage-6 mechanism note).

### Reviewed interpretation of stages 6–7 (user, 2026-11-30)

The user reproduced exp3 and exp2b from scratch, with zero differences in both summary files. This is the agreed framing for the paper:

- **H1 (primary): not supported.** At B = ₹10,000 GreenLoop is indistinguishable from max_saving (+0.44 kg, p = 0.337, δ = 0.002).
- **H2: not supported in either setting.** g(k) slightly *lowers* realised saving (−0.83 kg at ₹10,000, −1.20 kg with no budget; both negligible). As the §0 caveat anticipated, **knowledge enters through P_adopt**, where the quiz score is the second most important feature.
- **H3 and H3b (secondary, registered after H1 failed): supported by the pre-registered rule, but the effect sizes are negligible by Cliff's delta** (0.116 and 0.067 against max_saving). Report them as **+9.2% and +3.8% higher mean realised saving: a small effect.**
- **Key descriptive finding:** with no budget, max_saving's theoretical saving rises from **823 to 1,225 kg** while its realised saving **falls from 256.5 to 245.5 kg**.
- **Exploratory:** using the true adoption probability does not beat the classifier, so **classifier accuracy is not the bottleneck**.
- **Fix (2026-11-30):** the exp2 reproducibility checks in exp3 and exp2b now read the CSV with `float_precision="round_trip"`. They compare numbers with rtol = 1e-9 and action sets exactly (`evaluation.check_matches_exp2`). Results are unchanged (identical sha256).

### Stage 8 — exp4 sensitivity sweep (2026-11-30) — descriptive robustness, not hypothesis tests

**Method.** The exp2 protocol is rerun through the shared harness, changing one setting at a time away from the baseline, at both B = ₹10,000 and no budget. The sweep covers:
- **k_floor:** {0, 0.15, 0.3, 0.5, 0.7, 1.0}
- **K:** {3, 5, 7}
- **Budget:** {₹5k, 10k, 20k, 50k, 100k, none}
- **Noise σ:** {0.3, 0.6, 0.9}
- **β1–β5:** each ×0.5 and ×1.5, with β0 held at −1.51 (the adoption rate then moves to between 0.24 and 0.38)
- **Action assumptions:** commute_share_of_km {0.4, 0.6, 0.8}, fan_replace_share {0.25, 0.5, 0.75}, ac_degrees_raised {2, 4, 6}, public_transport_share {2/7, 3/7, 4/7}, water_heating_max_share {0.10, 0.15, 0.25}

The **"conclusion holds" criteria were fixed in the script before any sweep result existed:**
- At ₹10,000, two things must both hold: **C1** |δ vs max_saving| < 0.147 (no meaningful gain), and **C2** GreenLoop beats cost_effective by the pre-registered rule.
- With no budget, two things must both hold: **C3** GreenLoop beats both baselines by the rule, and **C4** |δ vs max_saving| < 0.33.

Sources: `results/exp4_sensitivity.csv`, `results/exp4_sensitivity_summary.json`, `figures/exp4_sensitivity.png`.

**Result: the conclusions hold at all 77 judged points (77/77).** Three intermediate budgets (₹20k/50k/100k) are reported descriptively and not judged.

| Setting | GreenLoop vs max_saving, relative realised gain | Cliff's δ range | vs cost_effective |
|---|---|---|---|
| B = ₹10,000 (H1 setting) | −0.86% to +0.69% | −0.007 to +0.005 (all negligible) | beaten at every point |
| No budget (H3 setting) | +4.7% to +13.5% | 0.060 to 0.156 (negligible; two points reach "small") | beaten at every point |

**Points worth noting:**
- **The H1 null holds everywhere:** at ₹10,000 the difference from max_saving is negligible at every point. Its *sign* follows k_floor: −0.86% at k_floor = 0 (p = 3e-13), +0.17% at 0.3, +0.50% at 1.0, which is saving × P_adopt. This is consistent with H2: the more weight on g(k), the slightly lower the realised saving. At some points (k_floor ≥ 0.5, K = 7, β2 ×1.5) the tiny gain is "significant" with n = 2,000, but δ ≤ 0.005.
- **H3's effect stays negligible to small:** δ ≥ 0.147 ("small") only at β1 ×1.5 (cost effect stronger: +13.2%, δ = 0.156) and β2 ×1.5 (effort effect stronger: +13.5%, δ = 0.151). The smallest gain is at β1 ×0.5 (+4.7%, δ = 0.060). The stronger cost and effort deter adoption, the more adoption-aware ranking helps, as the mechanism predicts.
- **The gain grows with the budget:** +0.17% at ₹10k, +0.19% at ₹20k, +1.4% at ₹50k, +2.7% at ₹100k, +9.2% with no budget. Over the same budgets max_saving's realised saving goes 256.5 → 256.5 → 256.9 → 253.5 → 245.5 kg.
- **water_heating_max_share has no effect.** E6 costs ₹25,000 (unaffordable at ₹10,000) and is rarely chosen even without a budget. The swept action assumptions change every strategy's absolute savings (for example fan_replace_share 0.25 → 0.75 moves GreenLoop from 235 to 279 kg at ₹10,000), but never the conclusions.
- **Not swept yet:** the Module 4 1.10× threshold. It belongs to stage 9 and will be swept with `exp5`.

### Stage 9 — exp5 community view (2026-11-30)

Sources: `results/exp5_ward_table.csv`, `exp5_recommendation_shares.csv`, `exp5_priorities.json`, `figures/ward_map.svg`.

City per-capita (kg CO₂e/yr): electricity 390.2, transport 180.1, diet 889.0, waste 90.5, water 18.5, total 1,568.3. Ward totals range from 1.33 t (ward 6) to 1.83 t (ward 0). They agree with exp0's ward summary, and the script checks this.

**Main problem at the 1.10× threshold: 6 of 12 wards have a standout domain.**

| Ward priorities (1.10×, GreenLoop at ₹10,000) |
|---|
| Ward 0: electricity 1.5x city average, weakest topic consumption; most-recommended actions: T1, E7, T2 |
| Ward 1: transport 2.1x city average, weakest topic waste; most-recommended actions: T1, W5, T7 |
| Ward 2: no single domain stands out (highest 1.08x), weakest topic consumption; most-recommended actions: W5, E5, C2 |
| Ward 3: no single domain stands out (highest 1.00x), weakest topic consumption; most-recommended actions: E5, C2, W5 |
| Ward 4: transport 1.8x city average, weakest topic consumption; most-recommended actions: W5, T7, E5 |
| Ward 5: electricity 1.4x city average, weakest topic consumption; most-recommended actions: T1, E7, W5 |
| Ward 6: no single domain stands out (highest 1.06x), weakest topic waste; most-recommended actions: W5, C2, E5 |
| Ward 7: no single domain stands out (highest 1.01x), weakest topic consumption; most-recommended actions: E5, C2, W5 |
| Ward 8: electricity 1.5x city average, weakest topic waste; most-recommended actions: E7, T1, E2 |
| Ward 9: no single domain stands out (highest 1.08x), weakest topic consumption; most-recommended actions: W5, E5, C2 |
| Ward 10: no single domain stands out (highest 1.02x), weakest topic consumption; most-recommended actions: E5, C2, W5 |
| Ward 11: transport 1.6x city average, weakest topic consumption; most-recommended actions: W5, T7, E5 |

**Threshold sensitivity (descriptive):**
- **1.05×: 9 wards** flagged. The three dense-market wards (2, 6, 9) are flagged as **waste** at 1.06–1.08×.
- **1.10×: 6 wards** flagged.
- **1.20×: 6 wards** flagged (the same six).
- So the 1.10× threshold correctly picks out the affluent (electricity, 1.4–1.5×) and commuter (transport, 1.6–2.1×) archetypes. It does **not** flag the waste-heavy archetype, whose waste excess is only 6–8% above the city average. The 1.10× choice is a judgement call and should be stated as one.

**Caveat on "weakest topic":** it is "consumption" in 9 of 12 wards and "waste" in 3. That mostly reflects the generator's built-in topic offsets (consumption −0.08, waste −0.05 in `KNOW_TOPIC_OFFSET`), not something the system discovered. It should be presented as an illustration of the feature, not as a finding.

### Limitation: the per-domain cap counts theoretical saving (recorded 2026-11-30, discussion only, no code change)

The per-domain cap (§0 Addendum A item 7) limits each domain by the **theoretical** (paper) saving of the recommended actions. With no budget, a high-saving but low-probability action can therefore fill a domain and block cheaper actions that are more likely to be adopted in that domain.

Example, checked with the app's model and quiz scores of 0.6: an independent house (₹50–100k, 350 kWh/month, AC 6 h/day, petrol car 800 km/month, mixed diet).
- **At ₹10,000** GreenLoop recommends T1, E7, T2, E2, T7: paper saving 1,777 kg, **expected saving 542.9 kg**.
- **With no limit** it recommends E3 rooftop solar (2,982 kg, P_adopt ≈ 0.05), T1, T2, T5. E3 alone fills the whole electricity footprint, so E7 and E2 are blocked, and the effort cap stops the plan at 4 actions. Paper saving 4,000 kg, **expected saving 447.4 kg**, which is *lower* than with a budget.
- (For the stage-2 test household, an apartment, the two plans are identical, with expected saving 285.7 kg, because no expensive action wins there.)

A cap on **expected** saving would avoid this and is **future work**. The theoretical-saving cap was pre-registered and used in every experiment, so it stays unchanged.

### Stage 11 — publication figures and tables (2026-11-30)

**Regenerate** (reads `results/` only; nothing is recomputed):
```
python experiments\make_figures.py     # -> figures/paper/*.pdf + *.png
python experiments\make_tables.py      # -> paper/tables/*.tex  (needs \usepackage{booktabs})
```

**Figures** (`figures/paper/`). Each is a vector PDF with embedded TrueType fonts plus a 300-dpi PNG, saved at IEEE column width (3.5 in) or page width (7.16 in). All text is ≥ 8 pt; the script refuses to save otherwise. They are greyscale-safe (grey levels, hatching and marker/line styles; the ward map uses viridis, whose lightness rises steadily) and were checked by eye as greyscale images.

| File | Content | Source |
|---|---|---|
| `fig_strategy_comparison` | mean realised saving with 95% CI, 4 strategies, ₹10,000 | exp2_summary.json |
| `fig_theoretical_vs_realised` | theoretical vs realised saving, ₹10,000 and no budget, with realised share | exp2_summary.json, exp2b_no_budget_summary.json |
| `fig_gain_vs_budget` | realised saving and GreenLoop gain vs max-saving across budgets ₹5k → no limit | exp4_sensitivity.csv |
| `fig_ablation` | four ranking keys × two budget settings, 95% CI (y-axis from 200; stated on the axis) | exp3_ablation_summary.json |
| `fig_adoption_model` | ROC (test) with both AUC ceilings; calibration curve before and after Platt with ECE | exp1_roc.csv, exp1_calibration.csv, exp1_metrics.json, exp1_ceilings.json |
| `fig_ward_map` | stylised ward map, per-capita footprint | exp5_ward_table.csv |

**Tables** (`paper/tables/`): tab_validation, tab_adoption (AUC, Brier, ECE and ceilings only; no accuracy, precision or recall, per §6), tab_strategies, tab_hypotheses (H1, H2, H3, H3b; H3/H3b marked secondary), tab_ablation, tab_no_budget, tab_sensitivity, tab_wards and tab_quiz. Captions only name the table's content; the students write their own captions and text.

**New results file:** `results/exp1_ceilings.json`, written by `experiments/exp1b_auc_ceilings.py`. Both AUC ceilings on validation are 0.6393 without noise and 0.7144 with noise. The with-noise ceiling quoted in §6 had come from a stage-5 diagnostic that was never saved; this script reproduces it with the exp1 labels (it asserts they are identical). No existing results file was changed.

**Not yet checked:** LaTeX is not installed on the build machine, so the tables were checked structurally (balanced environments, column counts, math delimiters) but **not compiled**.

### Stage 11 review fixes + stage 12 paper kit (2026-11-30)

**Table widths (user's pdflatex check: 7 single-column tables overfull by 38–83 pt):**
- Fixed with `\scriptsize`, `\tabcolsep` 3 pt, shorter headers, and the abbreviations explained in each table note.
- `experiments/table_width.py` estimates printed width. It was calibrated on the user's measurement: tab_validation estimated 84 pt over, measured 83.
- A test requires every table to fit its column (252 pt) or page (516 pt) with 10 pt to spare. Current widths: 149–222 pt for the single-column tables.
- **A final compile check in the IEEEtran template is still needed**, because the width is an estimate.

**fig_gain_vs_budget:** the gain axis now says "(%)", and the upper axis label says "axis does not start at 0".

**Paper kit** (SPEC §13; students write all prose):

| File | Content |
|---|---|
| `paper/main.tex` | IEEEtran skeleton: headings, `\input` for all 9 tables, `\includegraphics` for all 6 figures; sections contain only `% TODO: students write this` |
| `paper/outline.md` | per-section facts, numbers (with numbers.md IDs) and citation keys; bullets only |
| `paper/numbers.md` | 197 numbers, each with its results file and key; generated by `experiments/make_numbers.py` |
| `paper/refs.bib` | 38 entries, each with a comment saying how it was checked (Crossref, official page, partly, or NOT-VERIFIED) |
| `paper/acknowledgement_draft.txt` | IEEE AI-use disclosure draft (Claude, Anthropic; code, simulation, experiments, figures, tables), with the IEEE policy source and a checklist |
| `paper/limitations.md` | all 29 recorded limitations in one list |
| `paper/titles.md` | 4 candidate titles matching the findings |
| `report/outline.md` | college report chapters per the FRE rubric; bullets only |
| `docs/ACADEMIC.md` | Part A corrected where the results contradict it; Part D script, worked example and viva Q&A rewritten from real results; the CLAUDE.md example marked ILLUSTRATIVE |

**New results file:** `results/worked_example.json`, written by `experiments/exp6_worked_example.py`. It runs a real household through the app pipeline and replaces the illustrative example.

**Checks:** `tests/test_paper_kit.py`. Every number in the outline, limitations, titles, report outline and ACADEMIC viva section must appear in numbers.md; the only exceptions are an explicit, commented list of design constants and thresholds. Every `[id]` and citation key must exist. Every bib entry must state how it was checked. main.tex must contain no prose and must include every table and figure.

**Reference problems the students must resolve:**
- 20 entries are NOT-VERIFIED (mainly Indian government sites that refused automated access).
- **The CSE brochure cited for E3's 1,600 kWh/kWp/yr does not contain that figure.**
- Romano et al. (2006), the source of the Cliff's δ thresholds, is confirmed only through secondary citations.

### Stage 12 follow-ups (2026-11-30)

- **green2018diets:** the full author list was confirmed via Crossref by the user.
- **E3 solar yield (descriptive check, `experiments/exp2c_solar_yield_check.py` → `results/exp2c_solar_yield_check.json`):**
  - The CSE citation is withdrawn. The yield is now sourced to the **MNRE consumer FAQ**, Q1.6: "On a clear sunny day, 1 kWp solar power plant can generate 4 to 5.5 units in a day". The text was extracted from the PDF.
  - Because that is a clear-day figure, the 1,600 kWh/kWp/yr used lies inside the clear-day range (about 1,460–2,000/yr) but is probably above the true annual average.
  - Rerun of the no-budget comparison:

| Yield (kWh/kWp/yr) | H3: GreenLoop vs max-saving | H3b (no E3) |
|---|---|---|
| 1,200 | +8.3%, δ 0.110 | +3.8%, δ 0.067 |
| 1,460 | +8.9%, δ 0.115 | +3.8%, δ 0.067 |
| 1,600 (main) | +9.2%, δ 0.116 | +3.8%, δ 0.067 |
| 2,000 | +9.4%, δ 0.117 | +3.8%, δ 0.067 |

  - Both are "supported by the rule" at every yield, with negligible δ throughout, so **the conclusions are unchanged**.
  - E3 appears in 34.2% of max-saving no-budget plans at every yield, because its saving is capped at the household's electricity footprint.
  - The run at 1,600 reproduces exp2b exactly. The main results are unchanged.
- **PM Surya Ghar ₹78,000 for 3 kW:** now confirmed from an official PIB-hosted annexure (text extracted): Rs 30,000/kWp for the first 2 kWp, Rs 18,000 for the third, no additional CFA beyond 3 kWp.
- **paper/outline.md:** explicit novelty bullets: what `dietz2009wedge` and `starke2017rasch` already did, and what this work adds.

---

## 14. App redesign — design plan (recorded 2026-11-30; phase 1 of 2)

Goal: a calm, warm, premium app that households want to come back to, and that students can explain line by line. It uses vanilla JS, inline SVG and CSS only, with no frameworks, and runs fully offline. `greenloop/`, `experiments/`, `config/`, `results/` and `paper/` are not touched.

**Engagement rules:**
- Healthy engagement only: no guilt copy, fake urgency, fake scarcity, countdowns or repeated nagging.
- Rewards are tied to real, self-reported actions.
- Celebration happens once, when the first action is marked done.

### Palette (contrast checked, WCAG 2.1)
| Token | Hex | Use | Contrast |
|---|---|---|---|
| ink | #1F2A52 | text, dial needle, outlines | 12.8:1 on paper, 13.9:1 on white |
| paper | #F3F6F7 | page background | — |
| card | #FFFFFF | cards, tiles | — |
| leaf | #2E7D5B | primary buttons, "good", selected tiles | white on leaf 5.0:1 |
| turmeric | #E3A21A | realised/likely saving fill, celebration | **fill only**; ink on turmeric 6.25:1; turmeric text on white fails (2.2:1) |
| turmeric-deep | #8A5A00 | turmeric-toned text when needed | 5.9:1 on white |
| kumkum | #B83242 | high emissions, errors | 5.9:1 on white |
| sky | #CFE3EA | illustration backgrounds | ink on sky 10.5:1 |
| muted | #5A6585 | secondary text | 5.8:1 on white, 5.3:1 on paper |

### Type
- **Baloo 2** (600/700) for headings and numbers; **Mukta** (400/600) for body.
- Both are SIL OFL, vendored as woff2 in `app/static/fonts/` with their licence files (Fontsource builds, Latin subset). The fallback is system-ui.
- Scale: 16 body / 20 lead / 25 h3 / 32 h2 / 44 h1 (px).
- Sentence case everywhere, no all-caps labels, and text columns at most 70ch.

### Shape, space, motion
- **Radii:** cards 16, buttons 12, chips and pills 999. Spacing scale 4/8/12/16/24/32/48/64.
- **Motion:** only in response to the user. The house changes, the meter needle moves and quiz cards flip. All transitions are 150–400 ms.
- **Reduced motion:** `prefers-reduced-motion: reduce` turns transitions off.
- **Keyboard and layout:** a visible 3 px focus ring (leaf with a white halo). Layouts work from 360 px up.

### Signature element — the living house (`app/templates/_house.html`, inline SVG)
- Two variants: **apartment** (a block with the user's flat highlighted) and **independent house** (a pitched roof).
- One illustration, flat with a consistent 3 px ink stroke. Each layer is a `<g>` that CSS shows or hides from `data-*` attributes on the `<svg>`. JS only sets those attributes from the form, so the logic stays readable.
  - Profile layers: AC unit; window light (warm yellow = incandescent/CFL, cool white = LED); vehicle outside (car, scooter, bus stop or bicycle); kitchen; water tank; bins (mixed vs segregated); people (household size).
  - Action layers (phase 2): solar panels (independent only), compost bin, segregated bins, ceiling fan, bus-stop sign, plants. They appear as actions are committed or done.

### Carbon meter
- An electricity-meter-style SVG dial showing **kg CO2e per person per year**.
- A marker shows the simulated city average (read from `results/exp0_summary.json`).
- Updated live through `POST /api/footprint`, which calls `footprint.compute_footprint` via `logic.validate_profile`, so the formula exists only once. While the wizard is incomplete, unanswered fields use documented neutral defaults.

### Wireframes (phase 1)
```
WELCOME (1280)                                   WELCOME (390)
+------------------------------------------------------+   +--------------------+
| GreenLoop                         How it works        |   | GreenLoop        ≡ |
+------------------------------------------------------+   +--------------------+
|  Your home, a little greener.     +---------------+  |   | [ living house    ]|
|  See what your household emits,   | living house  |  |   |                    |
|  learn a little, and pick 5 steps |  (hero SVG)   |  |   | Your home, a little|
|  you are actually likely to take. |               |  |   | greener.           |
|  (clock) About 5 minutes          +---------------+  |   | promise text       |
|  +-------------------------------+                   |   | About 5 minutes    |
|  | Before you start: anonymous,  |                   |   | [consent card]     |
|  | research only, on this laptop |                   |   | [x] I agree        |
|  | [x] I agree   [ Start  -> ]   |                   |   | [ Start -> ]       |
+------------------------------------------------------+   +--------------------+

PROFILE WIZARD (1280)                                     WIZARD (390)
+------------------------------------------------------+   +--------------------+
| Step 2 of 5: Energy   (o)(o)(●)(o)(o)  progress bar   |   | Step 2 of 5 ▓▓░░░  |
+--------------------------------+---------------------+   | [house, small]     |
| Electricity units per month    |  [ living house ]   |   | [meter, compact]   |
| [====|========] 250 units      |                     |   | Units per month    |
| Air-conditioner?  [ Yes ][ No ]|  [ carbon meter  ]  |   | [====|=====] 250   |
| AC hours a day  [==|=====] 4 h |  1,596 kg / person  |   | AC?  [Yes] [No]    |
| Lighting  [bulb][CFL][mix][LED]|  city avg ▲         |   | ...tiles 2 per row |
| [ <- Back ]       [ Next: travel -> ]                 |   | [Back] [Next ->]   |
+--------------------------------+---------------------+   +--------------------+
```
The wizard is one `<form>` with 5 fieldsets. JS shows one step at a time; without JS every step is visible. It posts the same field names to `/profile`, so server-side validation is unchanged. If the server returns errors, the wizard opens at the first step with an error.

### Phase 2 (after approval)
Quiz flip-cards, results ("carbon bill", plan cards with paper-vs-likely bars, what-if, commit), My actions (levels, badges, return code), community leaderboard, and How it works.

### Phase 2 (built 2026-11-30, awaiting review)

**Pages.**

| Route | What it does |
|---|---|
| `/quiz` | A flip card for each question. |
| `/results` | The carbon bill, knowledge bars, plan cards with the paper-vs-likely bar, the budget switch, the what-if and Commit. |
| `/actions` | My actions. |
| `/resume` | Continue later with the return code. |
| `/community` | The hex map, the ward panel and the leaderboard. |
| `/about` | How it works. |

The CSV export from `/export` also includes the commitments and done-marks, with their dates. All existing routes still work.

**Quiz personalisation (app only).**
- The app picks 1 easy, 1 medium and 1 hard question per topic, as the study did.
- The bank has 2 questions for each topic and level. When only one of the two is linked (`linked_actions`) to an action this household can do, the app uses that one. Otherwise it picks at random. See `app/logic.py: personal_questions`.
- **The simulation picked at random** (`greenloop/quiz.py: select_questions`), and the app does not change that function.
- Scoring depends only on the number of right answers per topic, with one question at each difficulty. So the knowledge score keeps the same meaning in the app as in the paper.

**Carbon bill.**
- Every line is quantity × rate = kg. The domain totals are exactly the numbers from `footprint.py`; a test checks this.
- The waste rate is the effective factor after composting and recycling.

**Engagement rules (healthy engagement only).**
- Progress comes only from actions marked as done, which the participant reports themself. It never comes from visits or clicks.
- Levels depend on the yearly saving of done actions: Seedling 0, Sapling 100, Tree 300 and Grove 700 kg CO₂e a year.
- "Saved so far" is the annual saving × the days since the action was marked done / 365.
- Badges:
  - first step;
  - one for each topic;
  - a 3-day streak. Active days are days with a done-mark, and one missed day between active days is allowed (the grace day).
- Badges stay earned, and nothing is ever lost.
- There are no reminders, timers, warnings or guilt copy.
- There is one celebration: the first time an action is marked done.
- The living house grows trees with the level, and done actions change the drawing.

**Anonymous return code.**
- The code looks like `GL-7KQ2`: 4 characters from a 31-character alphabet with no look-alike characters.
- It is shown in full once on My actions, and after that behind "Show my return code".
- `/resume` accepts any case, spaces and a missing dash.
- The code is never exported.
- There is no rate limit on `/resume`. The app binds to 127.0.0.1 only, so this is acceptable for a local pilot, but it is not acceptable for a public deployment.

**Community leaderboard.**
- Wards are ranked by the share of committed actions marked done. The share is added up over participants, and no individual is ever shown.
- A ward appears only once at least 3 participants there have committed to something, so no one person's progress can be read off the board.

**Data.**
- The new table `commitments` holds: response_id, action_id, budget, saving_kg, p_adopt, committed_date and done_date. Dates only, no times.
- `/export` adds `committed_actions` and `done_actions` columns, e.g. `E1@2026-11-30;T5@2026-12-01`.
- `python -m app --db app/data/demo.db` runs on a separate database for demos, so practice runs never mix with pilot data.

**Ethics note (students must act on this).**
- Done-marks are **self-reported** and are not checked.
- They are stored, with their dates, for the pilot.
- **The students must confirm with the supervisor whether the existing ethics approval covers recording commitments and self-reported done-marks before running the pilot.**
- The consent text on the welcome page now says that these are recorded anonymously.

### Quiz length setting (recorded 2026-12-01; app only)

**Defaults.**
- The app's quiz is a **5-question "Quick knowledge check"** by default: one question per topic.
- Each question can be any difficulty. The topic order is random.
- Questions linked to actions the household can do are preferred, with a random fallback.
- A new participant gets a new random draw. The draw is seeded by the participant's random id, so it is reproducible.
- An intro screen at `/quiz/start` comes before question 1.

**How to switch to the original 15 questions (1 easy, 1 medium and 1 hard per topic, as in the simulation):**
- for one run: `python -m app --quiz-per-topic 3` (add `--db ...` as needed);
- permanently: set `QUIZ_PER_TOPIC = 3` in `app/logic.py`.

Only 1 and 3 are allowed.

**Effect on scores.**
- Scoring is unchanged (`quiz.score_quiz`, Laplace (right + 1) / (questions + 2)).
- With 1 question per topic, the topic score is 33% or 67%. With 3, it is 20, 40, 60 or 80%.
- The results page shows the matching sentence.

**Reliability.**
- Descriptive only: with 1 question per topic, r with true knowledge is 0.472–0.523, against 0.723–0.750 with 3.
- Source: `results/quiz_reliability_1pt.json`, made by `tools/quiz_reliability_1pt.py`. The script reuses quiz.py's answer model and checks that it reproduces the 3-per-topic r exactly.
- This is recorded in `paper/limitations.md` (item 30). **For the pilot, if pilot knowledge scores are to be compared with the simulation, use 3.**

### Background: sky, clouds, birds and wind on every page (recorded 2026-12-02; app only)

This replaces the background photos and the see-through glass panels.

- **One background.** `app/templates/_sky.html` is included once, in `base.html`. It is decoration only: hidden from screen readers, never clickable, and behind everything.
- **Where birds and wind are.** On wide pages they stay in the empty strip under the menu. On log in and sign up they also use the sides of the card. Phones show one flock and two wind lines.
- **Reduced motion.** Nothing moves: birds stand still, and wind lines are drawn at 50%.
- **Header.** It is clear, so it scrolls away with the page instead of sliding over the cards. Side panels still follow the page.
- **Cards.** Headers use rgba(214,240,250,.92) to rgba(255,255,255,.96); content uses rgba(255,255,255,.94). Both sit on a plain light blue, so nothing behind a card shows through its text. There is no blur.
- **Text.** #1B2333 and, for quieter text, #5B6678. Over the red or green quiz wash, small text is #1B2333.
- **Community map.** Wards have a thin grey edge, and the text on the #C9606E wards is near-black, because white was only 3.9:1.
- The original `.jpg` files stay on disk and are git-ignored. The app no longer uses them.

## 15. Authentication and authorization (recorded 2026-12-02; app only)

This replaces the return code in SPEC §14. Where §14 mentions a return code, or calls the pilot "anonymous", this section applies instead.

- **Authentication** = who are you? Sign up, log in, log out.
- **Authorization** = what may you do? Checked on the server for every protected page.

The code is in `app/auth.py` (rules), `app/db.py` (storage) and `app/__init__.py` (pages).

### Roles

| Who | Can open |
|---|---|
| Not logged in | Welcome, Sign up, Log in, Community, How it works |
| Participant | Also their own Profile, Quiz, Results, My actions and Account |
| Researcher | Also Account, `/admin` (totals) and `/export` (CSV). A researcher has no answers of their own |

- Not logged in: a protected page sends you to `/login`, and back again after logging in.
- Wrong role: 403, "You don't have access to this page".
- The menu hides links a role cannot use, but the real check is in the route (`need()`, `role_required`).
- After login, the app only goes back to a page on this site (`auth.safe_next`).
- The session stores the participant's own `response_id`. No page takes a response id from the address bar, so one participant cannot open another's answers.

### Passwords

- At least 8 characters. Usernames are 3 to 20 letters, digits or underscores, and `Ravi` and `ravi` count as the same name.
- Only a **one-way, salted scrypt hash** (werkzeug) is stored. Nobody can read a password back from it.
- The salt means the same password gives a different hash each time.
- A wrong username and a wrong password give the same message, so the login page does not reveal who has an account. The sign-up page must say when a name is taken.
- There is no password reset on the website, because the app has no email address to send one to.
- **Reset on the command line** (recorded 2026-12-03): `python -m app --reset-password USERNAME` (add `--db PATH` for another database). It asks for the new password twice, saves its hash and unlocks the account. Only someone with access to the computer can run it.
- **Change password** (`/account`, recorded 2026-12-03): needs the current password, and the new one typed twice. It follows the same rules as sign-up. Other devices already logged in stay logged in until they log out, time out or the app restarts.

### Lock-out

- 5 wrong passwords in a row lock the account for 15 minutes. Then even the right password is refused.
- A correct password before the 5th mistake sets the counter back to 0.
- A locked account shows its own message, so someone who makes 5 wrong guesses learns that the account exists. This is accepted: the person locked out needs to know why.

### CSRF (forged form posts)

- Every POST form carries a secret token from the session. A POST without the right token gets 400.
- An empty token never matches, and odd characters are refused.
- `POST /api/footprint` is exempt: it only calculates and stores nothing.
- Tests switch the check off (`testing=True`). `tests/test_auth.py` tests it switched on.

### Session cookie

| Setting | Value | Why |
|---|---|---|
| Signed | new `SECRET_KEY` at each start | It cannot be changed by the user. Restarting the app logs everyone out |
| HttpOnly | on | Page scripts cannot read it |
| SameSite | Lax | Other sites' forms do not send it |
| Secure | off | The app runs on `http://127.0.0.1`. **Turn it on, with HTTPS, if the app is ever put online** |

The session is cleared at login and at logout, so an old session cannot be reused (session fixation).

### Withdraw: delete my data (recorded 2026-12-03)

- On `/account`, a participant can delete everything about themself. It needs their password and a ticked box.
- Commitments, response and account are deleted in **one transaction**: all of them, or none if something fails.
- The session is cleared. Other browsers are logged out at their next protected page.
- SQLite's `secure_delete` is on, so deleted data is overwritten in the file.
- Researchers cannot delete themselves here (403).
- **Not covered:** CSV files already downloaded, and backups of the database file. The students must delete the person's row from those by hand. The row's account number is in the CSV, but after deletion the app can no longer say whose it was.

### Idle timeout (recorded 2026-12-03)

- After more than 30 minutes without a request (`IDLE_MINUTES` in `app/auth.py`), a logged-in person is logged out and sent to the login page with a message.
- The time of the last request is kept in the session as a UTC timestamp. Static files do not count as activity.
- It is checked on the next request: the page already open on the screen stays visible until then.
- After logging in again, the person returns to the page they were opening. A form sent too late is not saved.

### Security headers (recorded 2026-12-03)

Sent with every answer, including error pages:

| Header | Value | Why |
|---|---|---|
| X-Content-Type-Options | `nosniff` | The browser does not guess file types |
| X-Frame-Options | `DENY` | No other site can show our pages inside a frame and trick people into clicking |
| Referrer-Policy | `no-referrer` | Other sites are not told which of our pages a link was on |
| Content-Security-Policy | `frame-ancestors 'none'; form-action 'self'; base-uri 'self'` | No frames; forms post only to this app; nobody can change where links point |

The Content-Security-Policy does not limit scripts or styles: the pages use small inline ones.

### Data model

| Table | Columns | Note |
|---|---|---|
| `users` | `user_id`, `username`, `password_hash`, `role`, `created_date`, `failed_logins`, `locked_until` | Username unique, ignoring case. Role must be participant or researcher |
| `responses` | as before, plus `user_id` | One row per participant, made at sign-up. Rows from before accounts have no `user_id` |
| `commitments` | as before | Linked to `responses` by `response_id` |

### What the export contains

- Response id, account number (`user_id`), date, profile, quiz answers, scores, footprint, plans, commitments and done-marks.
- **Never** usernames or password hashes.
- The database can link an account number to a nickname, so the data is **pseudonymous, not anonymous**. Keep `app/data/` private.

### Why researchers are made on the command line only

- `python -m app --create-researcher USERNAME` (add `--db PATH` for another database). It asks for the password twice and exits.
- Only someone with access to the computer can run it, so nobody can become a researcher through the website.
- Sign-up always makes a participant. An extra `role` field in the form is ignored.

### Ethics note (students must act on this)

- The pilot now stores accounts, and its data is pseudonymous. **Confirm with the supervisor that the ethics approval and the consent wording cover this before the pilot.**

### Look of the log-in and sign-up pages (recorded 2026-12-02)

- The sky is shared by every page (SPEC §14).
- `static/js/auth.js` adds the show-password button. Without JavaScript, the field is a normal password field.
- **Contrast:** the requested grey #8A94A6 is only about 3:1 on white, so placeholders, the divider and the bottom note use #5B6678, which passes 4.5:1.

### Short consent and the welcome page (recorded 2026-12-02)

- Sign-up shows one consent line and a tick box, with a link to "What we store and why" on `/about#privacy`. The long lists on the welcome and sign-up pages are gone.
- **Ethics:** participants now see the full points only if they open the link. The students must confirm with the supervisor that this is enough for informed consent.
