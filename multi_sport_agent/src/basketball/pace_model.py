"""Pace model: expected possessions for a game.

Each game's (regulation-adjusted) possessions are modelled additively,
    pace_game = mu + p_home + p_away,
fitted by time-weighted ridge regression so that a team's pace is measured
net of the opponents it has faced.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import Ridge


@dataclass
class PaceModel:
    half_life_days: float = 120.0
    alpha: float = 8.0
    max_days: int = 400
    mu: float = 0.0
    team_pace: dict = field(default_factory=dict)
    resid_sd: float = 0.0
    n_games: int = 0

    def fit(self, games: pd.DataFrame, as_of: pd.Timestamp) -> "PaceModel":
        g = games[(games["status"] == "final") & (games["date"] < as_of)
                  & (games["date"] >= as_of - pd.Timedelta(days=self.max_days))].dropna(subset=["pace"])
        if len(g) < 100:
            raise ValueError("too few games with pace data")
        teams = sorted(set(g["home"]).union(g["away"]))
        ti = {t: i for i, t in enumerate(teams)}
        n = len(g)
        rows = np.repeat(np.arange(n), 2)
        cols = np.concatenate([[ti[h], ti[a]] for h, a in zip(g["home"], g["away"])])
        X = sparse.csr_matrix((np.ones(2 * n), (rows, cols)), shape=(n, len(teams)))
        w = np.exp(-np.log(2) * (as_of - g["date"]).dt.total_seconds().to_numpy() / 86400 / self.half_life_days)
        y = g["pace"].to_numpy(float)
        m = Ridge(alpha=self.alpha).fit(X, y, sample_weight=w)
        self.mu = float(m.intercept_)
        self.team_pace = {t: float(m.coef_[i]) for t, i in ti.items()}
        self.resid_sd = float(np.sqrt(np.average((y - m.predict(X)) ** 2, weights=w)))
        self.n_games = n
        return self

    def predict(self, home: str, away: str) -> float | None:
        if home not in self.team_pace or away not in self.team_pace:
            return None
        return self.mu + self.team_pace[home] + self.team_pace[away]
