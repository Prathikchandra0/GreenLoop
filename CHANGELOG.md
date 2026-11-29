# GreenLoop — Changelog

## Stage 1 revision — per-domain validation + cited diet factors (2026-11-29)

**Requested by the user after the first stage-1 report.**

**Changes**
- **Gate replaced.** `exp0` now checks 5 domains separately, each against its own published statistic. Anchors, ranges and sources are in `factors.yaml → validation`. The national 1.9 t figure is now context only (it covers all sectors and counts CO₂ only).
- **Headline per-capita** = population-weighted (total emissions ÷ total people).
- **Diet factors corrected to cited values** from Green et al. 2018, *Sci. Total Environ.* 643:1411–1418, Table 1: vegetarian 839.5, mixed 883.3, non_veg_frequent 1208.2 kg CO₂e/person/yr. Eggetarian (861.4) has no source: it is an interpolation and stays `verify: true`. The mapping from Green's staple-based patterns to our categories is an assumption.
- **Waste** is now generated per person (0.20–0.65 kg/person/day, mean ≈0.45) × household size. New column `waste_kg_person_day`; `waste_kg_day` is now the household total.
- **Waste blend** uses MSW composition: organic 0.51, recyclable 0.17, inert remainder (NIUA / CPHEEO 2016, `verify: true`).
- **Household size** = 1 + Poisson(2.2). Single-person households dropped from ~18% to 11.0%.
- `secondary_km_month` documented in SPEC §2. The Module 4 "main problem" rule (furthest above city average) is written into SPEC §8. The CLAUDE.md §2 example is marked illustrative.
- The stage-1 and stage-2 gate rows in CLAUDE.md §6 and SPEC §1/§3 were updated to match.

**Results (seed 42, 2,000 households, 6,312 people): ALL 5 DOMAINS PASS**

| Domain | Observed | Accept |
|---|---|---|
| Electricity, kWh/household/month | 144.5 | 100–200 |
| Waste, kg/person/day | 0.445 | 0.34–0.56 |
| Water, lpcd | 146.5 | 115–155 |
| Diet, kg CO₂e/person/yr | 889.0 | 750.8–1015.8 |
| Transport, mean trip km | 9.34 | 6–10 |

- Headline per-capita: **1.568 t CO₂e/yr** (previously 1.983 t). Context: national 1.9 t, different scope.
- Domain shares: diet 56.7% (was 69.4%), electricity 24.9% (19.3%), transport 11.5% (8.5%), waste 5.8% (1.9%), water 1.2% (0.9%).
- Seeds 1, 2, 3, 7, 123, 2025: every domain passes on every seed. Per-capita 1.558–1.567 t.
- The ward "most above city average" rule picks out archetypes as intended: affluent → electricity (×1.44–1.50), commuter → transport (×1.60–2.14), dense market → waste (×1.06–1.08). Peri-urban wards have no domain clearly above average (≈×1.0).

**Notes**
- No emission factor was changed to pass a gate. Diet was corrected to a cited source because the user instructed it.
- Water (146.5 vs ≤155) and trip length (9.34 vs ≤10) sit in the upper part of their ranges.

## Stage 1 — emission factors + synthetic population (2026-11-29)

**Built**
- `requirements.txt` — pinned versions (Python 3.12.10 venv in `venv/`).
- `config/factors.yaml` — every SPEC §1 factor with `value / unit / source / verify`. All `verify: true` except `walk_cycle` (zero by definition) and the ±15% tolerance (a project rule).
- `greenloop/datagen.py` — `generate_population(n=2000, seed=42)`. 12 wards, 4 archetypes × 3 wards. All parameters in one constants block with rationale.
- `experiments/exp0_validate_population.py` — gate check. Uses a temporary copy of the SPEC §3 footprint formulas until `footprint.py` exists (stage 2).
- `tests/test_datagen.py` — reproducibility, value ranges, preconditions (4 tests pass).

**Results (seed 42, n=2000 households, 6,390 people)**
- Mean per-capita: **2.151 t CO2e/yr**, accept range [1.615, 2.185] → **PASS**
- Population-weighted per-capita (total ÷ people): 1.983 t
- Seeds 1, 2, 3, 7, 123, 2025: 2.106–2.172 t, all pass.
- Domain shares: diet 69.4%, electricity 19.3%, transport 8.5%, waste 1.9%, water 0.9%.

**Generator tuning (disclosed for the paper)**
- First run passed (2.139 t), but the commuter_belt and dense_market wards didn't stand out enough from the others. Changed: `ARCH_KM_MULT` commuter 1.5→2.0, affluent 1.0→0.9, peri_urban 1.1→1.0; `ARCH_WASTE_SHIFT` dense_market 0.12→0.22. No emission factors were changed.

**Open issues found at this stage**
- Diet is ~69% of the total, driven by the SPEC per-person diet factors (`verify: true`).
- The anchor's scope doesn't match what we measure (see the stage report).
- Added the `secondary_km_month` column. SPEC lists a secondary mode but no distance for it.
- Waste blend fractions (50% wet / 50% dry) are a placeholder. To be settled at stage 2.
