"""Basketball Elo (FiveThirtyEight-style).

* K = 20, home-court advantage in rating points, margin-of-victory
  multiplier ((MOV+3)^0.8 / (7.5 + 0.006*elo_diff_of_winner)) which damps
  autocorrelation for favourites;
* between seasons ratings revert 25% towards the mean.
Win probability and expected margin are mapped from the rating difference
with a logistic / linear fit on past games (not assumed), and the margin's
spread (sd) is the residual standard deviation of that fit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression

from src.common.types import ModelOutput


@dataclass
class BasketballElo:
    name: str = "elo"
    family: str = "rating"
    k: float = 20.0
    home_adv: float = 100.0
    revert: float = 0.25
    base: float = 1500.0
    computed: pd.DataFrame | None = None
    _lr: LogisticRegression | None = None
    _lin: LinearRegression | None = None
    sd_margin: float = 12.0
    _ratings: dict = field(default_factory=dict)

    def compute(self, games: pd.DataFrame) -> pd.DataFrame:
        df = games[games["status"] == "final"].dropna(subset=["home_pts", "away_pts"]).sort_values("date").copy()
        r: dict[str, float] = {}
        season_of: dict[str, str] = {}
        ph, pa, qh, qa = [], [], [], []
        for row in df.itertuples(index=False):
            for t in (row.home, row.away):
                if t not in r:
                    r[t] = self.base
                elif season_of.get(t) != row.season:
                    r[t] = r[t] + self.revert * (self.base - r[t])
                season_of[t] = row.season
            rh, ra = r[row.home], r[row.away]
            hadv = 0.0 if bool(row.neutral) else self.home_adv
            diff = rh + hadv - ra
            exp_h = 1 / (1 + 10 ** (-diff / 400))
            mov = row.home_pts - row.away_pts
            win = 1.0 if mov > 0 else 0.0
            w_diff = diff if mov > 0 else -diff
            mult = ((abs(mov) + 3) ** 0.8) / (7.5 + 0.006 * w_diff)
            delta = self.k * mult * (win - exp_h)
            ph.append(rh)
            pa.append(ra)
            r[row.home], r[row.away] = rh + delta, ra - delta
            qh.append(r[row.home])
            qa.append(r[row.away])
        df["elo_home_pre"], df["elo_away_pre"], df["elo_home_post"], df["elo_away_post"] = ph, pa, qh, qa
        df["elo_diff"] = df["elo_home_pre"] - df["elo_away_pre"] + np.where(df["neutral"].fillna(False).astype(bool), 0, self.home_adv)
        self.computed = df
        return df

    def fit(self, games: pd.DataFrame, as_of: pd.Timestamp | None = None) -> "BasketballElo":
        if self.computed is None:
            self.compute(games)
        as_of = as_of if as_of is not None else self.computed["date"].max() + pd.Timedelta(seconds=1)
        past = self.computed[self.computed["date"] < as_of]
        if len(past) < 200:
            raise ValueError("too few games for Elo mapping")
        train = past.iloc[len(past) // 6:]  # burn-in
        train = train[train["date"] >= as_of - pd.Timedelta(days=800)]
        X = train[["elo_diff"]].to_numpy() / 100
        margin = (train["home_pts"] - train["away_pts"]).to_numpy()
        self._lr = LogisticRegression(C=10).fit(X, (margin > 0).astype(int))
        self._lin = LinearRegression().fit(X, margin)
        self.sd_margin = float(np.std(margin - self._lin.predict(X)))
        self._ratings = {}
        for side in ("home", "away"):
            for t, g in past.groupby(side):
                last = g.iloc[-1]
                if t not in self._ratings or last["date"] > self._ratings[t][1]:
                    self._ratings[t] = (float(last[f"elo_{side}_post"]), last["date"], str(last["season"]))
        return self

    def rating(self, team: str, season: str | None = None) -> float | None:
        v = self._ratings.get(team)
        if v is None:
            return None
        r = v[0]
        if season and v[2] != season:  # first game of a new season
            r = r + self.revert * (self.base - r)
        return r

    def ratings_table(self) -> pd.DataFrame:
        return pd.DataFrame([(t, v[0], v[1]) for t, v in self._ratings.items()],
                            columns=["team", "elo", "last_game"]).sort_values("elo", ascending=False)

    def predict(self, home: str, away: str, neutral: bool = False, season: str | None = None) -> ModelOutput:
        rh, ra = self.rating(home, season), self.rating(away, season)
        if rh is None or ra is None:
            return ModelOutput(self.name, self.family, available=False,
                               notes=[f"no Elo rating for {home if rh is None else away}"])
        diff = rh - ra + (0 if neutral else self.home_adv)
        X = np.array([[diff / 100]])
        p = float(self._lr.predict_proba(X)[0, 1])
        margin = float(self._lin.predict(X)[0])
        return ModelOutput(self.name, self.family, {"ML:home": p, "ML:away": 1 - p},
                           {"exp_margin": margin, "sd_margin": self.sd_margin, "elo_home": rh, "elo_away": ra,
                            "elo_diff": diff}, ["Elo prices winner/spread only (no totals)"])
