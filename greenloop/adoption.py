"""
GreenLoop — adoption model: P(household adopts action)  (SPEC §6)
=================================================================

TWO DIFFERENT THINGS LIVE HERE — keep them apart:

1. THE BEHAVIOURAL MODEL (ground truth of the simulation)
   Decides whether a synthetic household "really" adopts an action, using
   its HIDDEN traits (true knowledge, environmental attitude, social
   connectivity) plus noise:

       cost_barrier = cost_inr / (monthly_income x 3)
       logit = b0 - b1*cost_barrier - b2*(effort/5) + b3*true_knowledge[topic]
               + b4*env_attitude + b5*social_connectivity*(visibility/5) + noise
       noise ~ Normal(0, 0.6);   adopted ~ Bernoulli(sigmoid(logit))

   The classifier NEVER sees these hidden traits.

2. THE CLASSIFIER (the system's belief)
   A machine-learning model trained on OBSERVED features only — the things a
   real app would know: income band, household size, dwelling, footprints,
   the noisy quiz score for the action's topic, ward archetype, and the
   action's topic, cost, effort, visibility, saving and cost-to-income ratio.
   It estimates P_adopt, which the recommender multiplies into its score.

WHY THIS IS NOT CIRCULAR (state in the paper's Limitations): the classifier
is not the contribution. All four recommendation strategies are judged by the
SAME behavioural model, like benchmarking schedulers on one simulated workload.

PROTOCOL (SPEC §6)
   * Only CO2 actions (awareness-only excluded), only eligible pairs.
   * Split by USER (70/15/15) so no household appears in two splits.
   * Models: majority class, logistic regression, HistGradientBoosting.
   * Model chosen on validation AUC; calibration method (none / Platt /
     isotonic) chosen by cross-fitting inside validation; test used once.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from greenloop.actions import co2_actions, household_savings
from greenloop.datagen import ARCHETYPES, DWELLINGS
from greenloop.footprint import DOMAINS, compute_footprints
from greenloop.quiz import TOPICS

# ---------------------------------------------------------------------------
# Behavioural model coefficients (SPEC §6).
# b1..b5 and the noise are exactly the SPEC starting values and are NOT tuned.
# b0 (intercept) is the only coefficient adjusted, to bring the overall adoption
# rate into the SPEC target of 25-35%. With the SPEC value -0.5 the rate was
# 50.7% (seed 42). solve_beta0(target=0.30) gave -1.5066, rounded to -1.51.
# Reported in results/exp1_metrics.json under "beta0_adjustment".
# ---------------------------------------------------------------------------
SPEC_BETA0 = -0.5
BETAS = {"b0": -1.51, "b1": 2.5, "b2": 1.8, "b3": 1.5, "b4": 1.2, "b5": 0.8}
NOISE_SD = 0.6
TARGET_RATE = (0.25, 0.35)

INCOME_BANDS = [0, 25_000, 50_000, 100_000, np.inf]
INCOME_BAND_LABELS = ["<25k", "25-50k", "50-100k", ">100k"]

# Columns the classifier is allowed to see. Anything starting with "latent_"
# is ground truth for the behavioural model only.
NUMERIC_FEATURES = (["household_size"] + [f"fp_{d}" for d in DOMAINS]
                    + ["quiz_score", "cost_inr", "effort", "visibility",
                       "saving_kg", "cost_to_income"])
CATEGORICAL_FEATURES = {
    "income_band": INCOME_BAND_LABELS,
    "dwelling_type": DWELLINGS,
    "ward_archetype": ARCHETYPES,
    "topic": TOPICS,
}


# ---------------------------------------------------------------------------
# Building the household x action table
# ---------------------------------------------------------------------------

def build_pairs(pop: pd.DataFrame, quiz_scores: pd.DataFrame, actions: list,
                factors: dict, params: dict) -> pd.DataFrame:
    """
    One row per (household, action) where the household is ELIGIBLE for a CO2
    action. Holds observed features, the action's attributes, and (prefixed
    latent_) the hidden traits needed only by the behavioural model.
    """
    acts = {a["id"]: a for a in co2_actions(actions)}     # awareness-only dropped here
    fp = compute_footprints(pop, factors)
    quiz = quiz_scores.set_index("user_id")
    rows = []
    for i, user in pop.iterrows():
        u = user.to_dict()
        # Reuse the footprint already computed for the whole table (much faster).
        for aid, saving in household_savings(u, list(acts.values()), factors, params,
                                             footprint=fp.loc[i].to_dict()).items():
            a = acts[aid]
            t = a["topic"]
            rows.append({
                "user_id": u["user_id"], "action_id": aid, "topic": t,
                # --- observed household features ---
                "monthly_income": u["monthly_income"],
                "household_size": u["household_size"],
                "dwelling_type": u["dwelling_type"],
                "ward_archetype": u["ward_archetype"],
                **{f"fp_{d}": fp.loc[i, d] for d in DOMAINS},
                "quiz_score": quiz.loc[u["user_id"], f"quiz_{t}"],
                # --- action features ---
                "cost_inr": a["cost_inr"], "effort": a["effort"],
                "visibility": a["visibility"], "saving_kg": saving,
                "cost_to_income": a["cost_inr"] / u["monthly_income"],
                # --- hidden traits: behavioural model ONLY. A real app user has
                # none, so they become NaN (never used by the classifier). ---
                "latent_true_knowledge": u.get(f"true_knowledge_{t}", np.nan),
                "latent_env_attitude": u.get("env_attitude", np.nan),
                "latent_social_connectivity": u.get("social_connectivity", np.nan),
            })
    df = pd.DataFrame(rows)
    df["income_band"] = pd.cut(df["monthly_income"], INCOME_BANDS,
                               labels=INCOME_BAND_LABELS, right=False).astype(str)
    return df


# ---------------------------------------------------------------------------
# Behavioural model (ground truth)
# ---------------------------------------------------------------------------

def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def behavioural_logit(pairs: pd.DataFrame, betas: dict = BETAS) -> np.ndarray:
    """The SPEC §6 logit WITHOUT the noise term."""
    cost_barrier = pairs["cost_inr"] / (pairs["monthly_income"] * 3)
    return (betas["b0"]
            - betas["b1"] * cost_barrier
            - betas["b2"] * (pairs["effort"] / 5)
            + betas["b3"] * pairs["latent_true_knowledge"]
            + betas["b4"] * pairs["latent_env_attitude"]
            + betas["b5"] * pairs["latent_social_connectivity"] * (pairs["visibility"] / 5)).to_numpy()


def draw_adoption(pairs: pd.DataFrame, rng: np.random.Generator,
                  betas: dict = BETAS, noise_sd: float = NOISE_SD):
    """
    One simulated round of real-world behaviour.
    Returns (p_true, adopted): the true probability for each pair (after its
    noise draw) and the 0/1 outcome.
    """
    noise = rng.normal(0, noise_sd, size=len(pairs))
    u = rng.random(len(pairs))
    p_true = _sigmoid(behavioural_logit(pairs, betas) + noise)
    return p_true, (u < p_true).astype(int)


def solve_beta0(pairs: pd.DataFrame, target: float, seed: int,
                betas: dict = BETAS, noise_sd: float = NOISE_SD) -> float:
    """
    Find the intercept b0 that gives an overall adoption rate of `target`,
    holding b1..b5 and the noise fixed. Uses bisection on the expected rate
    (mean probability over one fixed set of noise draws). Used once, to pick
    BETAS["b0"]; the result is hard-coded above and reported.
    """
    noise = np.random.default_rng([seed, 99]).normal(0, noise_sd, size=len(pairs))
    base = behavioural_logit(pairs, {**betas, "b0": 0.0})
    lo, hi = -10.0, 10.0
    for _ in range(60):                               # 60 halvings -> far below 0.01 precision
        mid = (lo + hi) / 2
        if _sigmoid(base + mid + noise).mean() > target:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------------------
# Splitting and features
# ---------------------------------------------------------------------------

def user_split(user_ids, seed: int, fractions=(0.70, 0.15, 0.15)) -> dict:
    """
    Assign every USER (not every row) to train / val / test, so that all of a
    household's action rows sit in the same split — otherwise the model could
    memorise a household from its other rows and the AUC would be inflated.
    """
    ids = np.array(sorted(set(user_ids)))
    rng = np.random.default_rng([seed, 7])
    ids = rng.permutation(ids)
    n_train = int(round(fractions[0] * len(ids)))
    n_val = int(round(fractions[1] * len(ids)))
    return {"train": set(ids[:n_train].tolist()),
            "val": set(ids[n_train:n_train + n_val].tolist()),
            "test": set(ids[n_train + n_val:].tolist())}


def feature_matrix(pairs: pd.DataFrame) -> pd.DataFrame:
    """
    Observed features only, with one-hot columns for categories. Categories are
    fixed in advance so every split gets identical columns.
    """
    X = pairs[NUMERIC_FEATURES].astype(float).copy()
    for col, cats in CATEGORICAL_FEATURES.items():
        for c in cats:
            X[f"{col}={c}"] = (pairs[col] == c).astype(float)
    assert not any(c.startswith("latent_") for c in X.columns)   # never leak hidden traits
    return X


# ---------------------------------------------------------------------------
# Models and calibration
# ---------------------------------------------------------------------------

def make_models(seed: int) -> dict:
    """The three models compared in SPEC §6 (default settings — no tuning)."""
    return {
        "majority": DummyClassifier(strategy="prior"),         # always predicts the base rate
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "hist_gb": HistGradientBoostingClassifier(random_state=seed),
    }


class Calibrator:
    """
    Maps a model's raw probability to a calibrated one.
      none     : unchanged
      platt    : logistic regression on the logit of the raw probability
      isotonic : a non-decreasing step function fitted to the outcomes
    """

    def __init__(self, method: str):
        self.method = method

    @staticmethod
    def _logit(p):
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return np.log(p / (1 - p)).reshape(-1, 1)

    def fit(self, p_raw, y):
        if self.method == "platt":
            self.lr = LogisticRegression().fit(self._logit(p_raw), y)
        elif self.method == "isotonic":
            self.iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(p_raw, y)
        return self

    def transform(self, p_raw):
        if self.method == "platt":
            return self.lr.predict_proba(self._logit(p_raw))[:, 1]
        if self.method == "isotonic":
            return self.iso.predict(p_raw)
        return np.asarray(p_raw)


def crossfit_p_adopt(pairs: pd.DataFrame, labels: np.ndarray, seed: int,
                     n_folds: int = 5, cal_share: float = 0.15) -> np.ndarray:
    """
    Out-of-sample P_adopt for EVERY pair (pre-registration Addendum A, item 5).

    Households are split into `n_folds` groups. For each group, a logistic
    regression + Platt calibrator (the exp1 choice) is trained on the OTHER
    groups — Platt on a 15% user-level slice of them — and predicts this group.
    So no household's P_adopt comes from a model that has seen that household.
    """
    users = np.array(sorted(pairs["user_id"].unique()))
    rng = np.random.default_rng([seed, 11])
    fold_of = dict(zip(rng.permutation(users), np.arange(len(users)) % n_folds))
    fold = pairs["user_id"].map(fold_of).to_numpy()
    X = feature_matrix(pairs)
    p = np.zeros(len(pairs))
    for f in range(n_folds):
        train_users = np.array([u for u in users if fold_of[u] != f])
        cal_users = set(rng.choice(train_users, size=int(round(cal_share * len(train_users))),
                                   replace=False).tolist())
        is_cal = pairs["user_id"].isin(cal_users).to_numpy()
        fit_rows = (fold != f) & ~is_cal
        cal_rows = (fold != f) & is_cal
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
        model.fit(X[fit_rows], labels[fit_rows])
        cal = Calibrator("platt").fit(model.predict_proba(X[cal_rows])[:, 1], labels[cal_rows])
        p[fold == f] = cal.transform(model.predict_proba(X[fold == f])[:, 1])
    return p


def train_full_model(seed: int = 42, n: int = 2000, cal_share: float = 0.15) -> "AdoptionModel":
    """
    The model the Flask app uses for REAL users: logistic regression + Platt
    calibration (the exp1 choice), trained once on the FULL simulated
    population. Platt is fitted on a 15% user-level slice, the model on the
    rest. Adoption estimates for real users therefore come from a model
    trained on SIMULATED data — the app says so on the results page.
    """
    from greenloop.actions import load_actions
    from greenloop.datagen import generate_population
    from greenloop.footprint import load_factors
    from greenloop.quiz import load_bank, simulate_quiz_scores

    pop = generate_population(n, seed)
    quiz = simulate_quiz_scores(pop, load_bank(), seed=seed)
    params, actions = load_actions()
    pairs = build_pairs(pop, quiz, actions, load_factors(), params)
    _, labels = draw_adoption(pairs, np.random.default_rng([seed, 5]))   # the exp1 label draw
    users = np.array(sorted(pairs["user_id"].unique()))
    rng = np.random.default_rng([seed, 13])
    cal_users = set(rng.choice(users, size=int(round(cal_share * len(users))), replace=False).tolist())
    is_cal = pairs["user_id"].isin(cal_users).to_numpy()
    X = feature_matrix(pairs)
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    model.fit(X[~is_cal], labels[~is_cal])
    cal = Calibrator("platt").fit(model.predict_proba(X[is_cal])[:, 1], labels[is_cal])
    return AdoptionModel(model, cal, "logistic+platt (trained on full simulated data)")


class AdoptionModel:
    """The final system component: a fitted classifier + its calibrator."""

    def __init__(self, model, calibrator: Calibrator, name: str):
        self.model, self.calibrator, self.name = model, calibrator, name

    def predict_proba(self, pairs: pd.DataFrame) -> np.ndarray:
        raw = self.model.predict_proba(feature_matrix(pairs))[:, 1]
        return self.calibrator.transform(raw)
