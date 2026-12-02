"""Expected-goals (shot quality) model.

Team attack/defence are exponentially-weighted averages of *chance
creation* rather than goals, which are noisier:

* real xG is used where the source provides it (football-data.co.uk HxG/AxG);
* otherwise a shots-based proxy xG = a*shots_on_target + b*off_target_shots,
  with (a, b) *fitted on the training data* by non-negative least squares –
  never assumed. The output states which kind of xG was used.

Each value is normalised by the league's home/away average (removing home
advantage), shrunk towards 1.0 with pseudo-matches, and combined
multiplicatively: lambda_home = league_home_goals * att_home * def_away.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import nnls

from src.common.types import ModelOutput
from src.football.markets import markets_from_lambdas


@dataclass
class XGModel:
    name: str = "xg"
    family: str = "shot-quality"
    half_life_days: float = 120.0
    shrink_matches: float = 4.0
    max_history_days: int = 500
    min_team_matches: int = 5
    proxy_coef: tuple[float, float] | None = None
    team_att: dict = field(default_factory=dict)
    team_def: dict = field(default_factory=dict)
    team_n: dict = field(default_factory=dict)
    team_real_share: dict = field(default_factory=dict)
    league_avgs: dict = field(default_factory=dict)
    ht_share: tuple[float, float] = (0.445, 0.445)
    available: bool = False
    note: str = ""

    def _proxy(self, df: pd.DataFrame) -> None:
        rows = []
        for g, s, st in (("fthg", "hs", "hst"), ("ftag", "as_", "ast")):
            d = df.dropna(subset=[g, s, st])
            rows.append(np.column_stack([d[st].to_numpy(float), (d[s] - d[st]).clip(lower=0).to_numpy(float),
                                         d[g].to_numpy(float)]))
        data = np.vstack(rows) if rows else np.empty((0, 3))
        if len(data) >= 200:
            coef, _ = nnls(data[:, :2], data[:, 2])
            self.proxy_coef = (float(coef[0]), float(coef[1]))
        else:
            self.proxy_coef = None

    def fit(self, matches: pd.DataFrame, as_of: pd.Timestamp | None = None) -> "XGModel":
        as_of = as_of if as_of is not None else matches["date"].max() + pd.Timedelta(seconds=1)
        df = matches[(matches["status"] == "final") & (matches["date"] < as_of)
                     & (matches["date"] >= as_of - pd.Timedelta(days=self.max_history_days))].dropna(subset=["fthg", "ftag"]).copy()
        self._proxy(df)
        hx, ax = df["hxg"].astype(float), df["axg"].astype(float)
        real = hx.notna() & ax.notna()
        if self.proxy_coef:
            a, b = self.proxy_coef
            phx = a * df["hst"] + b * (df["hs"] - df["hst"]).clip(lower=0)
            pax = a * df["ast"] + b * (df["as_"] - df["ast"]).clip(lower=0)
            hx, ax = hx.where(real, phx), ax.where(real, pax)
        df["xh"], df["xa"], df["xreal"] = hx, ax, real
        df = df.dropna(subset=["xh", "xa"])
        if len(df) < 100:
            self.available = False
            self.note = "no xG and no shot data available for this competition"
            return self
        self.available = True
        n_real = int(df["xreal"].sum())
        self.note = (f"real xG for {n_real}/{len(df)} training matches" +
                     (f"; shots-based proxy for the rest (xG = {self.proxy_coef[0]:.3f}*SOT + {self.proxy_coef[1]:.3f}*other shots, fitted)"
                      if self.proxy_coef and n_real < len(df) else ""))
        recent = df[df["date"] >= as_of - pd.Timedelta(days=365)]
        for lg, g in (recent if len(recent) > 50 else df).groupby("league"):
            self.league_avgs[str(lg)] = {
                "home_goals": g["fthg"].mean(), "away_goals": g["ftag"].mean(),
                "home_x": g["xh"].mean(), "away_x": g["xa"].mean(),
            }
        allg = df
        self.league_avgs["__all__"] = {"home_goals": allg["fthg"].mean(), "away_goals": allg["ftag"].mean(),
                                       "home_x": allg["xh"].mean(), "away_x": allg["xa"].mean()}
        ht = df.dropna(subset=["hthg", "htag"])
        if len(ht) >= 100:
            self.ht_share = (float(ht["hthg"].sum() / max(ht["fthg"].sum(), 1)), float(ht["htag"].sum() / max(ht["ftag"].sum(), 1)))
        w = np.exp(-np.log(2) * (as_of - df["date"]).dt.total_seconds() / 86400 / self.half_life_days)
        la = df["league"].astype(str).map(lambda l: self.league_avgs.get(l, self.league_avgs["__all__"]))
        hxn = df["xh"] / la.map(lambda d: d["home_x"])
        axn = df["xa"] / la.map(lambda d: d["away_x"])
        long = pd.concat([
            pd.DataFrame({"team": df["home"], "att": hxn, "def": axn, "w": w, "real": df["xreal"]}),
            pd.DataFrame({"team": df["away"], "att": axn, "def": hxn, "w": w, "real": df["xreal"]}),
        ])
        k = self.shrink_matches
        for team, g in long.groupby("team"):
            sw = g["w"].sum()
            self.team_att[team] = float(((g["att"] * g["w"]).sum() + k) / (sw + k))
            self.team_def[team] = float(((g["def"] * g["w"]).sum() + k) / (sw + k))
            self.team_n[team] = int(len(g))
            self.team_real_share[team] = float(g["real"].mean())
        return self

    def predict(self, home: str, away: str, league: str, neutral: bool = False) -> ModelOutput:
        if not self.available:
            return ModelOutput(self.name, self.family, available=False, notes=[self.note])
        missing = [t for t in (home, away) if t not in self.team_att]
        if missing:
            return ModelOutput(self.name, self.family, available=False, notes=[f"no xG/shot history for {', '.join(missing)}"])
        avg = self.league_avgs.get(league, self.league_avgs["__all__"])
        hg, ag = avg["home_goals"], avg["away_goals"]
        if neutral:
            hg = ag = (hg + ag) / 2
        lh = hg * self.team_att[home] * self.team_def[away]
        la = ag * self.team_att[away] * self.team_def[home]
        notes = [self.note]
        for t in (home, away):
            if self.team_n[t] < self.min_team_matches:
                notes.append(f"{t}: only {self.team_n[t]} matches with shot data")
        return ModelOutput(self.name, self.family, markets_from_lambdas(lh, la, 0.0, self.ht_share),
                           {"lambda_home": float(lh), "lambda_away": float(la),
                            "xg_att_home": self.team_att[home], "xg_def_home": self.team_def[home],
                            "xg_att_away": self.team_att[away], "xg_def_away": self.team_def[away],
                            "real_xg_share_home": self.team_real_share[home],
                            "real_xg_share_away": self.team_real_share[away]}, notes)
