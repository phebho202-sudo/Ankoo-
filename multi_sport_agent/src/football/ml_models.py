"""Football machine-learning models (logistic regression, random forest,
XGBoost, LightGBM) on leak-free pre-match features.

Targets: match result (H/D/A), over 2.5 goals, both teams to score. Only
those markets (and markets derived exactly from them: double chance, draw
no bet, under 2.5, BTTS no) are produced – the ML models do not pretend to
price correct scores or half-time markets.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.common.ml_models import MLSuite, TargetSpec, available_algorithms
from src.common.types import ModelOutput

FEATURES = (
    ["elo_diff", "home_elo", "away_elo", "neutral", "lg_goals_trailing", "lg_home_win_trailing",
     "home_rest_days", "away_rest_days", "home_matches_14d", "away_matches_14d", "h2h_n", "h2h_gd", "h2h_goals",
     "home_season_ppg", "away_season_ppg", "home_season_gd_pg", "away_season_gd_pg",
     "home_gf_venue_l5", "home_ga_venue_l5", "away_gf_venue_l5", "away_ga_venue_l5"]
    + [f"{s}_{c}_l{w}" for s in ("home", "away") for c in ("gf", "ga", "pts", "sotf", "sota", "xgf", "xga", "btts", "o25")
       for w in (5, 10, 15)]
    + [f"diff_{c}_l{w}" for c in ("gf", "ga", "pts", "sotf", "sota") for w in (5, 10, 15)]
)
TARGETS = [TargetSpec("result", "multiclass"), TargetSpec("over25", "binary"), TargetSpec("btts", "binary")]


def make_targets(matches: pd.DataFrame) -> pd.DataFrame:
    m = matches.set_index("match_id")
    hg, ag = m["fthg"], m["ftag"]
    out = pd.DataFrame(index=m.index)
    out["result"] = np.where(hg.isna(), np.nan, np.sign(hg - ag))  # 1 home, 0 draw, -1 away
    out["over25"] = np.where(hg.isna(), np.nan, ((hg + ag) > 2.5).astype(float))
    out["btts"] = np.where(hg.isna(), np.nan, ((hg > 0) & (ag > 0)).astype(float))
    return out


class FootballMLModel:
    family = "machine-learning"

    def __init__(self, algo: str):
        self.algo = algo
        self.name = algo
        self.suite: MLSuite | None = None
        self.note = ""

    def fit(self, features: pd.DataFrame, targets: pd.DataFrame, as_of: pd.Timestamp,
            train_leagues: list[str] | None = None) -> "FootballMLModel":
        train = features[(features["date"] < as_of)]
        if train_leagues:
            train = train[train["league"].isin(train_leagues)]
        y = targets.reindex(train.index)
        ok = y["result"].notna() & train["elo_diff"].notna()
        train, y = train[ok], y[ok]
        # skip the first rows of each team's history (rolling windows empty)
        train = train[train["home_n_matches"].fillna(0).ge(3) & train["away_n_matches"].fillna(0).ge(3)]
        y = y.reindex(train.index)
        cols = [c for c in FEATURES if c in train.columns]
        self.suite = MLSuite(self.algo, cols, TARGETS).fit(train, y)
        self.note = f"trained on {len(train)} matches before {as_of.date()}"
        self._cache = None
        return self

    def prime(self, X: pd.DataFrame) -> None:
        """Batch-predict many rows at once (used by backtests for speed)."""
        X = X[X["elo_diff"].notna()]
        self._cache = self.predict_frame(X) if len(X) else None

    def predict_frame(self, X: pd.DataFrame) -> pd.DataFrame:
        """Vectorised predictions -> DataFrame of market probabilities."""
        p = self.suite.predict(X)
        cls = self.suite.classes["result"]
        res = pd.DataFrame(p["result"], index=X.index, columns=[int(c) for c in cls])
        out = pd.DataFrame(index=X.index)
        out["1X2:home"], out["1X2:draw"], out["1X2:away"] = res.get(1, 0.0), res.get(0, 0.0), res.get(-1, 0.0)
        out["DC:1X"] = out["1X2:home"] + out["1X2:draw"]
        out["DC:12"] = out["1X2:home"] + out["1X2:away"]
        out["DC:X2"] = out["1X2:draw"] + out["1X2:away"]
        out["DNB:home"] = out["1X2:home"] / (out["1X2:home"] + out["1X2:away"])
        out["DNB:away"] = 1 - out["DNB:home"]
        out["OU:over_2.5"] = p["over25"][:, 1]
        out["OU:under_2.5"] = 1 - out["OU:over_2.5"]
        out["BTTS:yes"] = p["btts"][:, 1]
        out["BTTS:no"] = 1 - out["BTTS:yes"]
        return out

    def predict_row(self, X: pd.DataFrame) -> ModelOutput:
        if self.suite is None:
            return ModelOutput(self.name, self.family, available=False, notes=["not trained"])
        if X[["elo_diff"]].isna().any().any():
            return ModelOutput(self.name, self.family, available=False, notes=["missing pre-match features"])
        cache = getattr(self, "_cache", None)
        if cache is not None and X.index[0] in cache.index:
            markets = cache.loc[X.index[0]].to_dict()
        else:
            markets = self.predict_frame(X).iloc[0].to_dict()
        return ModelOutput(self.name, self.family, {k: float(v) for k, v in markets.items()}, {}, [self.note])


def all_ml_models() -> list[FootballMLModel]:
    return [FootballMLModel(a) for a in available_algorithms()]
