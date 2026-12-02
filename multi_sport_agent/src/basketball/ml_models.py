"""Basketball ML models: win classifier + margin and total regressors.

Spread / total probabilities come from the regressors' predicted mean and
their residual spread (normal approximation)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.basketball.markets import PeriodParams, line_kwargs, markets
from src.common.ml_models import MLSuite, TargetSpec, available_algorithms
from src.common.types import ModelOutput

FEATURES = (
    ["elo_diff", "home_elo", "away_elo", "neutral", "lg_total_trailing", "lg_home_margin_trailing",
     "home_rest_days", "away_rest_days", "home_b2b", "away_b2b", "home_games_7d", "away_games_7d",
     "home_travel_km", "away_travel_km", "diff_rest", "h2h_n", "h2h_margin", "sum_pace_l10", "sum_pf_l10", "sum_pa_l10",
     "home_season_win_pct", "away_season_win_pct", "home_season_net", "away_season_net",
     "home_margin_venue_l10", "away_margin_venue_l10"]
    + [f"{s}_{c}_l{w}" for s in ("home", "away") for c in ("net", "ortg", "drtg", "pace", "pf", "pa", "fg_pct", "tp_pct",
                                                              "ft_pct", "reb", "ast", "tov") for w in (5, 10, 15)]
    + [f"diff_{c}_l{w}" for c in ("net", "ortg", "drtg", "margin") for w in (5, 10, 15)]
)
TARGETS = [TargetSpec("win", "binary"), TargetSpec("margin", "regression"), TargetSpec("total", "regression")]

# basketball suite: logistic regression, random forest, XGBoost
ALGOS_BASKETBALL = [a for a in available_algorithms() if a != "lightgbm"]


def make_targets(games: pd.DataFrame) -> pd.DataFrame:
    g = games.set_index("game_id")
    m = g["home_pts"] - g["away_pts"]
    return pd.DataFrame({"win": np.where(m.isna(), np.nan, (m > 0).astype(float)), "margin": m,
                         "total": g["home_pts"] + g["away_pts"]}, index=g.index)


class BasketballMLModel:
    family = "machine-learning"

    def __init__(self, algo: str):
        self.algo = algo
        self.name = algo
        self.suite: MLSuite | None = None
        self.note = ""

    def fit(self, feats: pd.DataFrame, targets: pd.DataFrame, as_of: pd.Timestamp) -> "BasketballMLModel":
        tr = feats[feats["date"] < as_of]
        y = targets.reindex(tr.index)
        ok = y["win"].notna() & tr["elo_diff"].notna() & tr["home_n_games"].fillna(0).ge(5) & tr["away_n_games"].fillna(0).ge(5)
        tr, y = tr[ok], y[ok]
        cols = [c for c in FEATURES if c in tr.columns]
        self.suite = MLSuite(self.algo, cols, TARGETS, min_train=300).fit(tr, y)
        self.note = f"trained on {len(tr)} games before {as_of.date()}"
        self._cache = {}
        return self

    def prime(self, X: pd.DataFrame) -> None:
        """Batch-predict many rows at once (used by backtests for speed)."""
        X = X[X["elo_diff"].notna()]
        if not len(X):
            self._cache = {}
            return
        p = self.suite.predict(X)
        self._cache = {i: (float(p["win"][k, 1]), float(p["margin"][k]), float(p["total"][k])) for k, i in enumerate(X.index)}

    def predict_row(self, X: pd.DataFrame, period: PeriodParams, lines: dict | None = None) -> ModelOutput:
        if self.suite is None or X["elo_diff"].isna().any():
            return ModelOutput(self.name, self.family, available=False, notes=["missing features or not trained"])
        cached = getattr(self, "_cache", {}).get(X.index[0])
        if cached is not None:
            win, mu_m, mu_t = cached
        else:
            p = self.suite.predict(X)
            win = float(p["win"][0, 1])
            mu_m, mu_t = float(p["margin"][0]), float(p["total"][0])
        sd_m, sd_t = self.suite.resid_sd["margin"], self.suite.resid_sd["total"]
        mk = markets((mu_t + mu_m) / 2, (mu_t - mu_m) / 2, sd_m, sd_t, period, **line_kwargs(lines))
        mk["ML:home"], mk["ML:away"] = win, 1 - win  # classifier, not regressor, prices the winner
        return ModelOutput(self.name, self.family, mk, {"exp_margin": mu_m, "exp_total": mu_t, "sd_margin": sd_m,
                                                        "sd_total": sd_t}, [self.note])


def all_ml_models() -> list[BasketballMLModel]:
    return [BasketballMLModel(a) for a in ALGOS_BASKETBALL]
