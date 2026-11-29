# GreenLoop — Changelog

## Student to-do list (before paper submission)

- [ ] Open Green et al. 2018, *Sci. Total Environ.* 643:1411–1418 (doi:10.1016/j.scitotenv.2018.06.258), **Table 1**. Personally confirm **2.30** (Wheat & pulses), **2.42** (All) and **3.31** (Rice & meat) kg CO₂e per person per day. Record the page number here.
- [ ] Open Green et al. 2018 Appendix A, Table A4. Confirm the "Cooking" column, e.g. wheat 0.044, rice 0.042 and pulses 0.242 kg CO₂e/kg, and find which source each column cites. Claude's text extraction lost the source markers.
- [ ] Replace every remaining `verify: true` entry in `config/factors.yaml` with a checked primary source, or say in the paper that it is unverified.

## Stage 2 — Module 1 footprint (2026-11-29) — gate PASSED

**Built**
- `greenloop/footprint.py`:
  - `load_factors()` and `load_validation()`.
  - `compute_footprints(df, f)` for whole tables and `compute_footprint(row, f)` for one household. The single-household version wraps the table version, so the formula exists only once.
  - `effective_waste_factor()`.
  - A loud error for unknown mode or diet names. They would otherwise silently become NaN.
- `tests/test_footprint_equivalence.py` keeps a frozen copy of exp0's stage-1 formula. footprint.py matches it **bit-for-bit** (`check_exact=True`) on seed 42 (n=2000) and on seeds 1, 7 and 2025 (n=500). A single household gives the same result as the whole-table function, and an unknown mode raises an error.
- `exp0` now uses footprint.py. Its temporary formula was removed. `results/exp0_summary.json` is identical to the stage-1 output.
- Tests: 10 pass.

**Hand-calculated gate test** (`tests/test_footprint_hand_calc.py`): the expected values were worked out by hand and approved by the user before the test was written. The household has 4 people, 250 kWh/month, a petrol two-wheeler at 400 km/month, a mixed diet, 0.5 kg waste per person per day (2.0 kg/day for the household) and 16.2 kL of water per month.

| Case | Expected | footprint.py | Diff |
|---|---|---|---|
| A: apartment, no segregation or composting | 6,385.24 | 6,385.24 | 0.00 |
| B: independent house, segregates + composts | 6,130.835 | 6,130.835 | 0.00 |

Every domain is checked separately with a 1 kg tolerance. footprint.py has no precondition checks; case B is an independent house anyway, so its composting is realistic.

**LPG: decided, deliberately excluded to avoid double counting.** Green et al. 2018 Appendix A, **Table A4** was read: the supplementary zip was fetched from Europe PMC and its text extracted. It gives a separate **Cooking** stage, in kg CO₂e/kg food, for each of the 36 food groups. Its footnote says the totals include cooking. Cooking energy is therefore already inside our diet factors. Documented in SPEC §1/§3, `factors.yaml` and `footprint.py`. Caveat: no cooking fuel is named, and the column sources were not legible in the extraction, so we have not checked whether these values match real Indian LPG use.

**Final run:** 13 tests pass. exp0 is unchanged: all 5 domains pass, headline 1.568 t.

**Recorded for Module 4 (stage 9, no code yet):** a ward's main problem needs a ratio of at least 1.10× the city average. Below that, the label is "no single domain stands out". This is written into SPEC §8.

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
