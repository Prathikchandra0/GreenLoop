# GreenLoop — Handoff Pack

Drop this folder into your project directory, open it in **Claude Code**, and say:

> Read CLAUDE.md and docs/SPECIFICATION.md, then start at build stage 1.

## What's here

| File | Purpose |
|---|---|
| `CLAUDE.md` | Project brief. Claude Code loads this automatically. Constraints, build order, the research claim. |
| `docs/SPECIFICATION.md` | Full technical spec — emission factors, data schema, action catalogue, ML protocol, experiments. |
| `docs/ACADEMIC.md` | IEEE paper plan, corrected SDG/PO/WK mapping, report structure, viva script, publication warnings. |

## The project in one line

A system that recommends carbon-reduction actions by **expected realised** savings — CO₂ saved × probability the user adopts it × their knowledge of the topic — instead of theoretical savings, and proves it beats the standard approach.

## Build sequence

Stages 1–12 are listed in `CLAUDE.md` §6. **Stage 6 is a hard checkpoint** — if the method does not beat the baseline, stop and report rather than tuning the simulation until it wins.

## Before you start

1. `python -m venv venv && venv\Scripts\activate`
2. `pip install numpy pandas scikit-learn scipy matplotlib seaborn flask jinja2 pyyaml pytest`
3. Open in Claude Code and point it at `CLAUDE.md`.

## Action items for the students

- [ ] Get supervisor approval for the SDG/PO/WK corrections in `docs/ACADEMIC.md` Part B
- [ ] Decide on the real-world pilot (30–60 students) — highest-value addition to the paper
- [ ] Shortlist conferences, verifying each on IEEE's official conference search
- [ ] Maintain the logbook — it is directly assessed in CIA
