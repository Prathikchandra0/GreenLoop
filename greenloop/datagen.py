"""
GreenLoop — synthetic population generator  (SPEC §2)
=====================================================

WHY SYNTHETIC DATA?
    The project may not download datasets (CLAUDE.md §3.4), and no public
    dataset links household activity + environmental knowledge + action
    adoption for the same people. So we *simulate* a city of households from
    documented assumptions. The paper must say this plainly: it is a
    simulation study.

WHAT IT PRODUCES
    generate_population(n, seed) -> pandas DataFrame, one row per household.

    There are two kinds of columns:
      * OBSERVED  — things a real user could tell us in a questionnaire
                    (income, electricity use, travel, diet, ...).
      * LATENT    — hidden traits we need to *simulate behaviour*
                    (env_attitude, social_connectivity, true_knowledge_*).
                    These are NEVER given to any model as features. Models only
                    see the noisy quiz score that comes from true knowledge.

HOW THE CITY IS STRUCTURED
    12 wards, built from 4 "archetypes" (3 wards each) so that wards differ
    systematically and the community map (Module 4) shows real patterns
    rather than random noise:
        affluent_ac   — high income, lots of air-conditioning, more cars
        commuter_belt — long daily travel distances (transport-heavy)
        dense_market  — dense, lower income, more waste, little segregation
        peri_urban    — independent houses, more composting, moderate use

REPRODUCIBILITY
    Every random number comes from ONE numpy Generator seeded by `seed`.
    Same seed -> byte-identical DataFrame (tested in tests/test_datagen.py).

PARAMETERS
    Every tunable number is in the CONSTANTS block below with a short
    rationale. Values marked VERIFY are plausible scaffolding values and need
    a citation before the paper is written (CLAUDE.md §7).
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

# =============================================================================
# CONSTANTS — every generator parameter lives here so it can be cited/tabled.
# =============================================================================

N_WARDS = 12

# Relative population of each ward (non-uniform, SPEC §2). Normalised to sum 1.
# Rationale: real wards differ in size; exact values are illustrative.
WARD_WEIGHTS = np.array([1.4, 0.8, 1.0, 1.2, 0.9, 1.1, 1.6, 0.7, 1.0, 1.3, 0.6, 1.0])

ARCHETYPES = ["affluent_ac", "commuter_belt", "dense_market", "peri_urban"]

# Ward -> archetype. 3 wards per archetype, interleaved so neighbouring wards
# on the (stylised) map are not all the same type.
WARD_ARCHETYPE = {
    0: "affluent_ac", 1: "commuter_belt", 2: "dense_market", 3: "peri_urban",
    4: "commuter_belt", 5: "affluent_ac", 6: "dense_market", 7: "peri_urban",
    8: "affluent_ac", 9: "dense_market", 10: "peri_urban", 11: "commuter_belt",
}

# --- Household size ----------------------------------------------------------
# household_size = 1 + Poisson(λ − 1), clipped to [1, 8]. Mean stays λ = 3.2,
# but single-person homes drop from ~18% (plain Poisson(3.2) clipped at 1)
# to ~11% (= e^-2.2), closer to urban India. The "+1" also guarantees nobody
# lives in a 0-person household. VERIFY: NFHS-5 urban household-size table.
HH_LAMBDA = 3.2
HH_MIN, HH_MAX = 1, 8

# --- Income -------------------------------------------------------------------
# Lognormal with city-wide median ₹45,000/month (SPEC). sigma=0.6 gives a
# realistic right-skew. Each archetype multiplies the median. VERIFY: PLFS /
# CMIE urban household income distribution.
INCOME_MEDIAN = 45_000
INCOME_SIGMA = 0.6
INCOME_MIN, INCOME_MAX = 12_000, 400_000
ARCH_INCOME_MULT = {"affluent_ac": 1.8, "commuter_belt": 1.0,
                    "dense_market": 0.65, "peri_urban": 0.85}

# --- Dwelling type --------------------------------------------------------------
# City-wide target ≈ apartment 0.55 / independent 0.35 / shared 0.10 (SPEC).
# Archetype-specific shares are chosen so the population-weighted average lands
# near that target (checked in exp0).
DWELLINGS = ["apartment", "independent", "shared"]
ARCH_DWELLING_P = {
    "affluent_ac":   [0.65, 0.33, 0.02],
    "commuter_belt": [0.60, 0.30, 0.10],
    "dense_market":  [0.55, 0.22, 0.23],
    "peri_urban":    [0.35, 0.60, 0.05],
}

# --- Air-conditioning -------------------------------------------------------------
# P(has_ac) = sigmoid(AC_INTERCEPT + AC_INCOME_SLOPE * log(income/median) + shift)
# i.e. ownership rises with income. VERIFY: NFHS-5 / BEE AC penetration.
AC_INTERCEPT = -1.0
AC_INCOME_SLOPE = 2.0
ARCH_AC_SHIFT = {"affluent_ac": 0.8, "commuter_belt": 0.0,
                 "dense_market": -0.3, "peri_urban": -0.2}
# Hours per day during the cooling season: Gamma(shape=2, scale=2.5) -> mean 5h.
AC_HOURS_SHAPE, AC_HOURS_SCALE, AC_HOURS_MAX = 2.0, 2.5, 16.0
AC_POWER_KW = 1.2           # typical 1.5-ton inverter split AC draw. VERIFY: BEE.
AC_SEASON_FRACTION = 0.5    # ~6 of 12 months need cooling in Hyderabad. VERIFY: IMD.

# --- Lighting ---------------------------------------------------------------------
# Multinomial-logit style: P(all_led) rises with income. India has high LED
# penetration after the UJALA scheme, so all_led is the most common category.
LIGHTING = ["incandescent", "cfl", "mixed", "all_led"]
LIGHT_BASE_LOGIT = np.array([-1.6, -0.6, 0.3, 0.6])    # VERIFY: UJALA / BEE surveys
LIGHT_INCOME_SLOPE = np.array([-0.8, -0.4, 0.0, 0.8])
# Extra kWh/month a household burns vs. an all-LED home (lighting load).
LIGHT_EXTRA_KWH = {"incandescent": 25.0, "cfl": 10.0, "mixed": 12.0, "all_led": 0.0}

# --- Electricity (non-AC part) ------------------------------------------------------
# kWh/month = (ELEC_BASE + ELEC_PER_PERSON*hh) * dwelling_mult * (income/median)^ELEC_INCOME_ELAST
#             + lighting extra + AC load, then * ward multiplier * lognormal noise.
# VERIFY: CEA / Prayas "Residential Electricity Consumption in India" surveys.
ELEC_BASE = 30.0
ELEC_PER_PERSON = 20.0
ELEC_DWELLING_MULT = {"apartment": 1.0, "independent": 1.2, "shared": 0.8}
ELEC_INCOME_ELAST = 0.35
ARCH_ELEC_MULT = {"affluent_ac": 1.10, "commuter_belt": 1.0,
                  "dense_market": 0.95, "peri_urban": 1.0}
ELEC_NOISE_SIGMA = 0.15

# --- Transport ----------------------------------------------------------------------
MODES = ["car_petrol", "car_diesel", "car_cng", "car_electric",
         "two_wheeler_petrol", "two_wheeler_electric", "auto_rickshaw_cng",
         "bus", "metro_rail", "walk_cycle"]
CAR_MODES = {"car_petrol", "car_diesel", "car_cng", "car_electric"}
PUBLIC_MODES = {"bus", "metro_rail", "walk_cycle", "auto_rickshaw_cng"}
# Baseline preference weight for each mode as PRIMARY commute mode, per archetype.
# Then tilted by income: cars x (income/median)^1.2, public x (median/income)^0.5.
# VERIFY: Census 2011 "mode of travel to work" tables / city CMP surveys.
ARCH_MODE_WEIGHTS = {
    #               cP    cD    cC    cE   2wP   2wE  auto   bus  metro  walk
    "affluent_ac":   [0.30, 0.08, 0.04, 0.03, 0.25, 0.04, 0.04, 0.06, 0.10, 0.06],
    "commuter_belt": [0.12, 0.05, 0.03, 0.01, 0.42, 0.04, 0.06, 0.14, 0.08, 0.05],
    "dense_market":  [0.04, 0.02, 0.02, 0.00, 0.30, 0.03, 0.12, 0.25, 0.07, 0.15],
    "peri_urban":    [0.10, 0.05, 0.03, 0.01, 0.40, 0.04, 0.08, 0.17, 0.02, 0.10],
}
CAR_INCOME_ELAST = 1.2
PUBLIC_INCOME_ELAST = 0.5
# Mean km travelled per month on the primary mode (Gamma, shape 3). VERIFY.
MODE_KM_MEAN = {"car_petrol": 700, "car_diesel": 800, "car_cng": 700,
                "car_electric": 600, "two_wheeler_petrol": 500,
                "two_wheeler_electric": 450, "auto_rickshaw_cng": 250,
                "bus": 450, "metro_rail": 450, "walk_cycle": 60}
KM_SHAPE = 3.0
ARCH_KM_MULT = {"affluent_ac": 0.9, "commuter_belt": 2.0,
                "dense_market": 0.75, "peri_urban": 1.0}
# Optional secondary mode (for occasional trips). It is drawn only from cheaper
# shared modes and travels a fraction of the primary distance.
P_SECONDARY = 0.40
SECONDARY_MODES = ["auto_rickshaw_cng", "bus", "metro_rail", "walk_cycle", "two_wheeler_petrol"]
SECONDARY_P = [0.30, 0.25, 0.15, 0.20, 0.10]
SECONDARY_KM_FRACTION = 0.25

# --- Diet ---------------------------------------------------------------------------
# Shares of household diet types. Small income tilt toward non-veg.
# VERIFY: NFHS-5 food consumption frequency tables.
DIETS = ["vegetarian", "eggetarian", "mixed", "non_veg_frequent"]
DIET_BASE_LOGIT = np.array([0.30, -0.40, 0.25, -1.30])
DIET_INCOME_SLOPE = np.array([0.0, 0.0, 0.15, 0.35])

# --- Waste --------------------------------------------------------------------------
# Generated PER PERSON, then multiplied by household size:
#   kg/person/day = WASTE_PP_BASE + WASTE_PP_INCOME_SLOPE * income percentile
#                   + archetype shift + noise, clipped to [WASTE_PP_MIN, WASTE_PP_MAX]
# Range follows CPHEEO MSW Manual 2016 (≈0.1 rural … ≈0.65 kg/cap/day metro);
# the city mean lands near NIUA's 0.45 kg/cap/day. VERIFY both.
WASTE_PP_MIN, WASTE_PP_MAX = 0.20, 0.65
WASTE_PP_BASE = 0.30
WASTE_PP_INCOME_SLOPE = 0.25        # richest household ≈ +0.25 kg/person/day vs poorest
ARCH_WASTE_SHIFT = {"affluent_ac": 0.0, "commuter_belt": 0.0,
                    "dense_market": 0.08, "peri_urban": -0.02}
WASTE_NOISE_SD = 0.05
# P(segregates) ≈ 0.25 overall; dense_market lower, peri_urban higher.
ARCH_SEGREGATE_P = {"affluent_ac": 0.30, "commuter_belt": 0.25,
                    "dense_market": 0.15, "peri_urban": 0.32}
# P(composts | independent dwelling). Overall target ≈ 0.08 (SPEC).
ARCH_COMPOST_P_IF_INDEP = {"affluent_ac": 0.15, "commuter_belt": 0.15,
                           "dense_market": 0.10, "peri_urban": 0.33}

# --- Water ---------------------------------------------------------------------------
# kL/month = 0.135 kL/person/day * 30 * hh * income tilt. 0.135 is the CPHEEO norm for
# non-metro cities with sewerage, used as the base; the income tilt and the
# independent-house uplift lift the city mean to ~146 lpcd. exp0 checks it against the
# metro norm (150 lpcd, Table 2.1). Generator left unchanged when the anchor moved.
WATER_LPCD_KL = 0.135
WATER_INCOME_ELAST = 0.2
WATER_INDEP_MULT = 1.15
WATER_NOISE_SIGMA = 0.20

# --- Latent behavioural traits --------------------------------------------------------
ENV_ATTITUDE_AB = (2.0, 2.0)          # Beta(2,2), SPEC
SOCIAL_CONNECT_AB = (2.0, 3.0)        # Beta(2,3), SPEC

# --- Latent knowledge -------------------------------------------------------------------
TOPICS = ["energy", "transport", "waste", "water", "consumption"]
# Mean knowledge = KNOW_BASE + topic offset + KNOW_EDU_SLOPE * education_proxy,
# drawn from a Beta with concentration KNOW_CONC (higher = less spread).
# education_proxy ∈ [0,1] = income percentile blurred with noise, because
# education and income are correlated but not identical.
KNOW_BASE = 0.30
KNOW_EDU_SLOPE = 0.35
KNOW_TOPIC_OFFSET = {"energy": 0.05, "transport": 0.0, "waste": -0.05,
                     "water": 0.0, "consumption": -0.08}
KNOW_CONC = 8.0
EDU_NOISE_SD = 0.20


# =============================================================================
# Helper functions
# =============================================================================

def _sigmoid(x):
    """Squash any real number into (0, 1) — used to turn a score into a probability."""
    return 1.0 / (1.0 + np.exp(-x))


def _softmax_rows(logits):
    """Turn each row of scores into probabilities that sum to 1 (multinomial logit)."""
    z = logits - logits.max(axis=1, keepdims=True)   # subtract max for numerical stability
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def _choose_rows(rng, probs, labels):
    """
    Pick one label per row, where row i uses its own probability vector probs[i].
    Done by drawing one uniform number per row and seeing which cumulative
    probability bucket it falls into (vectorised "inverse CDF" sampling).
    """
    cum = probs.cumsum(axis=1)
    u = rng.random(len(probs))[:, None]
    idx = (u > cum).sum(axis=1)                      # how many buckets we passed
    idx = np.minimum(idx, len(labels) - 1)           # guard against rounding at 1.0
    return np.asarray(labels, dtype=object)[idx]


def _beta_from_mean(rng, mean, conc):
    """Draw Beta samples parameterised by mean and concentration (a + b = conc)."""
    mean = np.clip(mean, 0.02, 0.98)                 # Beta needs a, b > 0
    return rng.beta(mean * conc, (1 - mean) * conc)


# =============================================================================
# Main generator
# =============================================================================

def generate_population(n: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Build a synthetic population of `n` households.

    The order of random draws is fixed, so the same (n, seed) always gives
    exactly the same table.
    """
    rng = np.random.default_rng(seed)

    # ---------------- Ward and archetype ----------------
    w = WARD_WEIGHTS / WARD_WEIGHTS.sum()
    ward_id = rng.choice(N_WARDS, size=n, p=w)
    archetype = np.array([WARD_ARCHETYPE[k] for k in ward_id], dtype=object)

    def per_arch(table):
        """Look up an archetype-specific number for every household."""
        return np.array([table[a] for a in archetype], dtype=float)

    # ---------------- Household size ----------------
    household_size = np.clip(1 + rng.poisson(HH_LAMBDA - 1, size=n), HH_MIN, HH_MAX)

    # ---------------- Income ----------------
    # log(income) ~ Normal(log(median * archetype multiplier), sigma)
    log_median = np.log(INCOME_MEDIAN * per_arch(ARCH_INCOME_MULT))
    monthly_income = np.exp(rng.normal(log_median, INCOME_SIGMA))
    monthly_income = np.clip(monthly_income, INCOME_MIN, INCOME_MAX).round(-2)
    # log income relative to the city median: 0 = median, +0.69 = double, -0.69 = half.
    rel_income = np.log(monthly_income / INCOME_MEDIAN)
    # Income percentile (0..1) — used for the education proxy and waste.
    income_pct = pd.Series(monthly_income).rank(pct=True).to_numpy()

    # ---------------- Dwelling ----------------
    dwell_p = np.array([ARCH_DWELLING_P[a] for a in archetype])
    dwelling_type = _choose_rows(rng, dwell_p, DWELLINGS)

    # ---------------- Air-conditioning ----------------
    p_ac = _sigmoid(AC_INTERCEPT + AC_INCOME_SLOPE * rel_income + per_arch(ARCH_AC_SHIFT))
    has_ac = rng.random(n) < p_ac
    ac_hours = rng.gamma(AC_HOURS_SHAPE, AC_HOURS_SCALE, size=n)
    ac_hours_day = np.where(has_ac, np.clip(ac_hours, 0.5, AC_HOURS_MAX), 0.0).round(1)

    # ---------------- Lighting ----------------
    light_logits = LIGHT_BASE_LOGIT[None, :] + rel_income[:, None] * LIGHT_INCOME_SLOPE[None, :]
    lighting_type = _choose_rows(rng, _softmax_rows(light_logits), LIGHTING)

    # ---------------- Electricity ----------------
    dwell_mult = np.array([ELEC_DWELLING_MULT[d] for d in dwelling_type])
    base_kwh = (ELEC_BASE + ELEC_PER_PERSON * household_size) * dwell_mult \
        * np.exp(ELEC_INCOME_ELAST * rel_income)            # = (income/median)^elasticity
    light_kwh = np.array([LIGHT_EXTRA_KWH[l] for l in lighting_type])
    # AC kWh per month averaged over the year: power x hours x 30 days x season share.
    ac_kwh = AC_POWER_KW * ac_hours_day * 30 * AC_SEASON_FRACTION
    noise = np.exp(rng.normal(0, ELEC_NOISE_SIGMA, size=n))  # multiplicative, median 1
    electricity_kwh_month = ((base_kwh + light_kwh + ac_kwh)
                             * per_arch(ARCH_ELEC_MULT) * noise).round(1)

    # ---------------- Primary transport mode ----------------
    mode_w = np.array([ARCH_MODE_WEIGHTS[a] for a in archetype], dtype=float)
    is_car = np.array([m in CAR_MODES for m in MODES])
    is_pub = np.array([m in PUBLIC_MODES for m in MODES])
    # Richer households lean to cars, poorer ones to public/shared modes.
    mode_w[:, is_car] *= np.exp(CAR_INCOME_ELAST * rel_income)[:, None]
    mode_w[:, is_pub] *= np.exp(-PUBLIC_INCOME_ELAST * rel_income)[:, None]
    mode_p = mode_w / mode_w.sum(axis=1, keepdims=True)
    primary_mode = _choose_rows(rng, mode_p, MODES)

    km_mean = np.array([MODE_KM_MEAN[m] for m in primary_mode]) * per_arch(ARCH_KM_MULT)
    # Gamma with shape k and scale mean/k has the requested mean.
    km_month = rng.gamma(KM_SHAPE, km_mean / KM_SHAPE).round(1)

    # ---------------- Secondary mode (optional) ----------------
    has_secondary = rng.random(n) < P_SECONDARY
    sec_choice = rng.choice(len(SECONDARY_MODES), size=n, p=SECONDARY_P)
    secondary_mode = np.where(has_secondary,
                              np.asarray(SECONDARY_MODES, dtype=object)[sec_choice],
                              "none")
    # A household cannot have the same mode twice — treat that as "no secondary".
    secondary_mode = np.where(secondary_mode == primary_mode, "none", secondary_mode)
    sec_km_mean = np.array([MODE_KM_MEAN.get(m, 0.0) for m in secondary_mode]) * SECONDARY_KM_FRACTION
    secondary_km_month = np.where(secondary_mode == "none", 0.0,
                                  rng.gamma(KM_SHAPE, np.maximum(sec_km_mean, 1e-9) / KM_SHAPE)).round(1)

    # ---------------- Diet ----------------
    diet_logits = DIET_BASE_LOGIT[None, :] + rel_income[:, None] * DIET_INCOME_SLOPE[None, :]
    diet_type = _choose_rows(rng, _softmax_rows(diet_logits), DIETS)

    # ---------------- Waste ----------------
    waste_pp = (WASTE_PP_BASE + WASTE_PP_INCOME_SLOPE * income_pct    # rises with income
                + per_arch(ARCH_WASTE_SHIFT)
                + rng.normal(0, WASTE_NOISE_SD, size=n))
    waste_kg_person_day = np.clip(waste_pp, WASTE_PP_MIN, WASTE_PP_MAX).round(3)
    # Household total = per-person amount x number of people.
    waste_kg_day = (waste_kg_person_day * household_size).round(3)
    segregates_waste = rng.random(n) < per_arch(ARCH_SEGREGATE_P)
    # Composting needs a yard/terrace, so only independent dwellings can compost.
    is_indep = dwelling_type == "independent"
    composts = is_indep & (rng.random(n) < per_arch(ARCH_COMPOST_P_IF_INDEP))

    # ---------------- Water ----------------
    water = (WATER_LPCD_KL * 30 * household_size
             * np.exp(WATER_INCOME_ELAST * rel_income)
             * np.where(is_indep, WATER_INDEP_MULT, 1.0)
             * np.exp(rng.normal(0, WATER_NOISE_SIGMA, size=n)))
    water_kl_month = water.round(2)

    # ---------------- Latent traits (never shown to models) ----------------
    env_attitude = rng.beta(*ENV_ATTITUDE_AB, size=n)
    social_connectivity = rng.beta(*SOCIAL_CONNECT_AB, size=n)

    # Education proxy: income percentile + noise, kept in [0, 1].
    edu = np.clip(income_pct + rng.normal(0, EDU_NOISE_SD, size=n), 0, 1)
    knowledge = {}
    for t in TOPICS:   # fixed order -> reproducible draws
        mean_k = KNOW_BASE + KNOW_TOPIC_OFFSET[t] + KNOW_EDU_SLOPE * edu
        knowledge[f"true_knowledge_{t}"] = _beta_from_mean(rng, mean_k, KNOW_CONC)

    df = pd.DataFrame({
        "user_id": np.arange(n),
        "ward_id": ward_id,
        "ward_archetype": archetype,
        "household_size": household_size,
        "monthly_income": monthly_income,
        "dwelling_type": dwelling_type,
        "electricity_kwh_month": electricity_kwh_month,
        "has_ac": has_ac,
        "ac_hours_day": ac_hours_day,
        "lighting_type": lighting_type,
        "primary_mode": primary_mode,
        "km_month": km_month,
        "secondary_mode": secondary_mode,
        "secondary_km_month": secondary_km_month,
        "diet_type": diet_type,
        "waste_kg_person_day": waste_kg_person_day,
        "waste_kg_day": waste_kg_day,            # HOUSEHOLD total (per person x size)
        "segregates_waste": segregates_waste,
        "composts": composts,
        "water_kl_month": water_kl_month,
        "env_attitude": env_attitude,
        "social_connectivity": social_connectivity,
        **knowledge,
    })
    # Store categorical columns as plain strings (not numpy objects) for clean CSVs.
    for c in ["ward_archetype", "dwelling_type", "lighting_type", "primary_mode",
              "secondary_mode", "diet_type"]:
        df[c] = df[c].astype(str)
    return df


# Columns a model is NOT allowed to see (SPEC §2). Exported so later modules
# can drop them explicitly and tests can check nothing leaks.
LATENT_COLUMNS = ["env_attitude", "social_connectivity"] + [f"true_knowledge_{t}" for t in TOPICS]


def main():
    ap = argparse.ArgumentParser(description="Generate the GreenLoop synthetic population.")
    ap.add_argument("--n", type=int, default=2000, help="number of households")
    ap.add_argument("--seed", type=int, default=42, help="random seed (reproducibility)")
    ap.add_argument("--out", type=str, default=None, help="optional CSV path to save")
    args = ap.parse_args()
    df = generate_population(args.n, args.seed)
    if args.out:
        df.to_csv(args.out, index=False)
        print(f"wrote {len(df)} rows to {args.out}")
    print(df.describe(include="all").T.to_string())


if __name__ == "__main__":
    main()
