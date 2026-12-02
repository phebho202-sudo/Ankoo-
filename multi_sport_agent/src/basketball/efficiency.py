"""Opponent-adjusted offensive / defensive efficiency model.

For every team-game: points per 100 possessions
    ppp = mu + off[team] + def[opponent] + hca * is_home
fitted by time-weighted ridge regression (sparse one-hot design). Combined
with the pace model this gives pace-adjusted expected points:
    E[pts_home] = (mu + off_h + def_a + hca) * pace / 100
The margin / total standard deviations are estimated from the training
residuals (inflated for degrees of freedom), never assumed.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import Ridge

from src.basketball.markets import PeriodParams, line_kwargs, markets
from src.basketball.pace_model import PaceModel
from src.common.types import ModelOutput


@dataclass
class EfficiencyModel:
    name: str = "efficiency"
    family: str = "efficiency"
    half_life_days: float = 120.0
    alpha: float = 6.0
    max_days: int = 400
    min_games: int = 5
    mu: float = 100.0
    hca: float = 0.0
    off: dict = field(default_factory=dict)
    de: dict = field(default_factory=dict)
    n_games_team: dict = field(default_factory=dict)
    pace: PaceModel = field(default_factory=PaceModel)
    sd_margin: float = 12.0
    sd_total: float = 18.0
    period: PeriodParams = field(default_factory=PeriodParams)

    def fit(self, games: pd.DataFrame, as_of: pd.Timestamp, period: PeriodParams | None = None) -> "EfficiencyModel":
        g = games[(games["status"] == "final") & (games["date"] < as_of)
                  & (games["date"] >= as_of - pd.Timedelta(days=self.max_days))].dropna(subset=["home_poss", "away_poss", "home_pts"])
        if len(g) < 100:
            raise ValueError("too few games with box-score data")
        self.pace.fit(games, as_of)
        teams = sorted(set(g["home"]).union(g["away"]))
        ti = {t: i for i, t in enumerate(teams)}
        T, n = len(teams), len(g)
        # two rows per game: home offence vs away defence, away offence vs home defence
        off_idx = np.concatenate([g["home"].map(ti), g["away"].map(ti)])
        def_idx = np.concatenate([g["away"].map(ti), g["home"].map(ti)]) + T
        home_flag = np.concatenate([(~g["neutral"].fillna(False).astype(bool)).astype(float), np.zeros(n)])
        rows = np.arange(2 * n)
        X = sparse.hstack([
            sparse.csr_matrix((np.ones(2 * n), (rows, off_idx)), shape=(2 * n, 2 * T)) +
            sparse.csr_matrix((np.ones(2 * n), (rows, def_idx)), shape=(2 * n, 2 * T)),
            sparse.csr_matrix(home_flag.reshape(-1, 1)),
        ]).tocsr()
        poss = np.concatenate([g["home_poss"], g["away_poss"]]).astype(float)
        pts = np.concatenate([g["home_pts"], g["away_pts"]]).astype(float)
        y = 100 * pts / poss
        age = (as_of - g["date"]).dt.total_seconds().to_numpy() / 86400
        w = np.tile(np.exp(-np.log(2) * age / self.half_life_days), 2)
        m = Ridge(alpha=self.alpha).fit(X, y, sample_weight=w)
        coef = m.coef_
        self.mu = float(m.intercept_)
        self.off = {t: float(coef[i]) for t, i in ti.items()}
        self.de = {t: float(coef[T + i]) for t, i in ti.items()}
        self.hca = float(coef[-1])
        cnt = pd.concat([g["home"], g["away"]]).value_counts()
        self.n_games_team = cnt.to_dict()
        # residual sd of margin / total on (weighted) training games
        ph = np.array([self._exp_pts(h, a, not nu)[0] for h, a, nu in zip(g["home"], g["away"], g["neutral"].fillna(False))])
        pa = np.array([self._exp_pts(h, a, not nu)[1] for h, a, nu in zip(g["home"], g["away"], g["neutral"].fillna(False))])
        wg = np.exp(-np.log(2) * age / self.half_life_days)
        mres = (g["home_pts"] - g["away_pts"]).to_numpy() - (ph - pa)
        tres = (g["home_pts"] + g["away_pts"]).to_numpy() - (ph + pa)
        dof = np.sqrt(n / max(n - 2 * T - 1, 1))
        self.sd_margin = float(np.sqrt(np.average(mres ** 2, weights=wg)) * dof)
        self.sd_total = float(np.sqrt(np.average(tres ** 2, weights=wg)) * dof)
        if period is not None:
            self.period = period
        return self

    def _exp_pts(self, home: str, away: str, home_court: bool = True) -> tuple[float, float]:
        pace = self.pace.predict(home, away)
        if pace is None:
            raise KeyError("pace unknown")
        h = (self.mu + self.off[home] + self.de[away] + (self.hca if home_court else 0)) * pace / 100
        a = (self.mu + self.off[away] + self.de[home]) * pace / 100
        return h, a

    def ratings_table(self) -> pd.DataFrame:
        rows = [(t, self.mu + self.off[t], self.mu + self.de[t], self.off[t] - self.de[t],
                 self.pace.mu / 2 + self.pace.team_pace.get(t, np.nan), self.n_games_team.get(t, 0)) for t in self.off]
        return pd.DataFrame(rows, columns=["team", "adj_ortg", "adj_drtg", "adj_net", "pace_contrib", "games"]).sort_values("adj_net", ascending=False)

    def predict(self, home: str, away: str, neutral: bool = False, lines: dict | None = None) -> ModelOutput:
        missing = [t for t in (home, away) if t not in self.off]
        if missing:
            return ModelOutput(self.name, self.family, available=False, notes=[f"no efficiency data for {', '.join(missing)}"])
        try:
            h, a = self._exp_pts(home, away, not neutral)
        except KeyError as exc:
            return ModelOutput(self.name, self.family, available=False, notes=[str(exc)])
        notes = [f"{t}: only {self.n_games_team.get(t, 0)} games in window" for t in (home, away)
                 if self.n_games_team.get(t, 0) < self.min_games]
        mk = markets(h, a, self.sd_margin, self.sd_total, self.period, **line_kwargs(lines))
        return ModelOutput(self.name, self.family, mk, {
            "exp_home_pts": h, "exp_away_pts": a, "exp_margin": h - a, "exp_total": h + a,
            "sd_margin": self.sd_margin, "sd_total": self.sd_total, "exp_pace": self.pace.predict(home, away),
            "adj_ortg_home": self.mu + self.off[home], "adj_drtg_home": self.mu + self.de[home],
            "adj_ortg_away": self.mu + self.off[away], "adj_drtg_away": self.mu + self.de[away],
        }, notes)
