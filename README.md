<p align="center">
  <img src="docs/readme/hero.svg" alt="GreenLoop: a house turns greener as carbon-saving actions are taken" width="100%">
</p>

<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-1F2A52">
  <img alt="Flask" src="https://img.shields.io/badge/web-Flask-1F2A52">
  <img alt="scikit-learn" src="https://img.shields.io/badge/ML-scikit--learn-2E7D5B">
  <img alt="Runs offline" src="https://img.shields.io/badge/runs-offline-2E7D5B">
  <img alt="Pre-registered" src="https://img.shields.io/badge/hypotheses-pre--registered-E3A21A">
</p>

**GreenLoop** works out a household's yearly carbon footprint, teaches the household about it with a short quiz, and recommends a few actions to cut it. Its twist: it ranks actions by the saving a household is **likely to actually make**, not by the saving on paper.

B.Tech capstone project, Department of CSE, Institute of Aeronautical Engineering (IARE), Hyderabad.
Registered title: *Environmental Education and Awareness for Sustainable Communities.*

---

## Why this exists

Most carbon apps recommend whatever saves the most CO₂ on paper. Rooftop solar wins that contest every time, and almost nobody installs it. Meanwhile the cheap, easy actions people really would take get pushed down the list.

So the question behind GreenLoop is simple: **if you rank advice by what people will actually do, do you save more carbon in real life?**

## How it works

<p align="center">
  <img src="docs/readme/pipeline.svg" alt="Four steps: footprint, quiz, adoption model, your plan" width="100%">
</p>

| Step | What happens | Code |
|---|---|---|
| Footprint | Electricity, travel, food, waste and water are multiplied by published Indian emission factors | `greenloop/footprint.py` |
| Quiz | 5 questions in the app, one per topic (15 with `--quiz-per-topic 3`; the simulation used 15). Each answer comes with an explanation, so the quiz teaches as it measures | `greenloop/quiz.py` |
| Adoption model | A calibrated logistic-regression model estimates the chance a household will really do each action | `greenloop/adoption.py` |
| Your plan | Up to 5 actions ranked by **saving × chance of doing it × topic knowledge**, within a budget and effort limit | `greenloop/recommender.py` |
| Community view | Households are grouped by ward to show where each area should focus first | `greenloop/community.py` |

<details>
<summary><b>Module diagram</b></summary>

```mermaid
flowchart LR
    P[Household profile] --> F[footprint.py<br/>CO₂e per domain]
    Q[Quiz answers] --> K[Knowledge per topic]
    A[actions.yaml<br/>23 CO₂ actions] --> S[actions.py<br/>savings for this home]
    F --> S
    K --> M[adoption.py<br/>chance of doing it]
    S --> R[recommender.py]
    M --> R
    K --> R
    R --> PLAN[5-action plan]
    F --> W[community.py<br/>ward map]
```

</details>

## What we found

We tested four ways of choosing a household's 5 actions on **2,000 simulated Indian households**, and measured how much CO₂ each choice actually saved once people's real follow-through was taken into account.

<p align="center">
  <img src="docs/readme/paper-vs-real.svg" alt="Saving on paper versus realised saving for four strategies, with and without a budget" width="100%">
</p>

The hypotheses were written down **before** the experiments were run, and every result is reported, including the ones that did not hold:

| Hypothesis | Result |
|---|---|
| **H1** (main). Within a Rs 10,000 budget, GreenLoop saves more real CO₂ than "biggest saving on paper" and "best value" | **Not supported.** It ties with biggest-saving (+0.4 kg a year) and beats best-value by 15% |
| **H2.** The quiz-knowledge term adds saving on top of the adoption model | **Not supported.** Knowledge already reaches the ranking through the adoption model |
| **H3** (secondary). With no budget, GreenLoop wins | **Supported:** +9.2% real saving vs biggest-saving (small effect) |
| **H3b** (secondary). H3 still holds with rooftop solar removed | **Supported:** +3.8% (small effect) |

<p align="center">
  <img src="docs/readme/budget-gain.svg" alt="GreenLoop's advantage grows with the budget, from +0.2% to +9.2%" width="100%">
</p>

**In short:**

- **Every strategy delivers only about 20–32% of its saving on paper.** Getting people to act matters more than clever ranking, which is where environmental education comes in.
- **Adoption-aware ranking pays off only when expensive, rarely adopted options are on the menu.** Under a tight budget, all sensible strategies pick nearly the same actions.
- **The findings are robust:** they held at all 77 points of a sensitivity sweep over the model's settings, behaviour coefficients and action assumptions.
- **The adoption model is honest about its limits:** AUC 0.61, close to the best any model could reach on this data (0.64, or 0.71 counting pure chance), and well calibrated (ECE 0.0095).

## The app

A local web app takes a person through the whole loop in about five minutes. It runs **fully offline** and collects **no real names, phone numbers or emails**: people sign up with a nickname and a password.

- **Accounts:** sign up with a nickname (consent is part of the form), and log in again to continue on another day
- **Profile:** household, energy, travel, food, waste and water
- **Quiz:** 5 questions, one per topic, with an explanation after each answer (15 with `python -m app --quiz-per-topic 3`)
- **Results:** footprint by category, knowledge by topic, and a 5-action plan where every action shows its saving, the chance you'll do it, and why it was chosen
- **Budget switch:** Rs 10,000 or no limit, with a side-by-side "biggest saving on paper" comparison
- **Community:** a ward map with each ward's main problem and priorities
- **Export:** CSV of responses for a student pilot study, for researcher accounts only. It has account numbers, never usernames

<!-- TODO: add screenshots here once the UI redesign is finished, e.g.
<img src="docs/readme/screen-results.png" alt="Results page" width="100%"> -->

## Run it

You need **Python 3.12**.

**Windows**
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m app
```

**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m app
```

Then open **http://127.0.0.1:5000**. The first start trains the adoption model once, which takes about a minute.

Participants sign up on the website. A researcher account, which can download the responses, is made once from the command line. It asks for a password:

```bash
python -m app --create-researcher <username>
```

If someone forgets their password, set a new one. This also unlocks the account:

```bash
python -m app --reset-password <username>
```

## Reproduce the results

Every number above comes from files in `results/`, and every script takes `--seed` (default 42).

```bash
python experiments/exp0_validate_population.py   # check the simulated households against published data
python experiments/exp1_adoption_model.py        # train and test the adoption model
python experiments/exp2_strategy_comparison.py   # H1: the main comparison
python experiments/exp3_ablation.py              # H2: which parts of the score matter
python experiments/exp2b_no_budget.py            # H3 and H3b: no-budget runs
python experiments/exp4_sensitivity.py           # 77-point robustness sweep
python experiments/exp5_community.py             # ward map and priorities
python experiments/make_figures.py               # figures, read from results/ only
python experiments/make_tables.py                # LaTeX tables, read from results/ only
python -m pytest                                 # the full test suite
```

## Repository map

```
config/        emission factors, quiz bank and action catalogue, each value with its source
greenloop/     the core: data generator, footprint, quiz, actions, adoption model, recommender, community
experiments/   one script per experiment, plus figure and table builders
results/       every result the paper quotes (CSV / JSON)
figures/       generated figures
app/           the offline Flask app
tests/         automated tests for every module
docs/          the full technical specification and design notes
```

## Honest limitations

- **The households are simulated.** They are built from published Indian statistics and checked domain by domain against them, but they are not real people. A real pilot is the next step.
- **People's follow-through is modelled, not observed.** All strategies are judged against the same behaviour model, so the comparison is fair, but the absolute numbers are estimates.
- **The ward map is stylised.** It shows 12 example wards, not real municipal boundaries.
- **Several input values still await manual verification** against their original sources. Each one is marked in `config/`.

## Future work

- **IoT smart meters and water sensors** to replace self-reported data with measured data, and to check whether recommended actions were really carried out
- A **real pilot** with households in Hyderabad
- **Real ward boundaries** for the community map
- A per-domain limit based on **expected** rather than paper saving

## Sustainable Development Goals

SDG 4 (quality education) · SDG 7 (clean energy) · SDG 11 (sustainable communities) · SDG 12 (responsible consumption) · SDG 13 (climate action)


## Licence

No licence has been chosen yet, so all rights are reserved until the associated paper is published.
