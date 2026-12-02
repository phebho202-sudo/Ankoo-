"""Independent-Poisson team-strength model (Maher 1982) with time decay.

log(lambda_home) = mu_league + home_league + attack[home] - defence[away]
log(lambda_away) = mu_league + attack[away] - defence[home]

Fitted by penalised weighted maximum likelihood (analytic gradient,
L-BFGS). The ridge penalty shrinks teams with little data towards average.
Several divisions can be fitted together (each with its own intercept and
home advantage) so that promoted teams carry their lower-division history.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize

import config
from src.common.types import ModelOutput
from src.football.markets import markets_from_lambdas


def time_weights(dates: pd.Series, as_of: pd.Timestamp, xi: float) -> np.ndarray:
    days = (as_of - dates).dt.total_seconds().to_numpy() / 86400.0
    return np.exp(-xi * np.clip(days, 0, None))


@dataclass
class PoissonModel:
    name: str = "poisson"
    family: str = "goal-rate"
    xi: float = config.FOOTBALL_TIME_DECAY_XI
    l2: float = 2.0
    max_history_days: int = 1100
    min_team_matches: int = 6
    teams: list[str] = field(default_factory=list)
    leagues: list[str] = field(default_factory=list)
    params: np.ndarray | None = None
    team_counts: dict[str, int] = field(default_factory=dict)
    ht_share: tuple[float, float] = (0.445, 0.445)
    fitted_as_of: pd.Timestamp | None = None

    # ------------------------------------------------------------------ fit
    def _prepare(self, matches: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
        df = matches[(matches["status"] == "final") & (matches["date"] < as_of)
                     & (matches["date"] >= as_of - pd.Timedelta(days=self.max_history_days))]
        return df.dropna(subset=["fthg", "ftag"])

    def fit(self, matches: pd.DataFrame, as_of: pd.Timestamp | None = None) -> "PoissonModel":
        as_of = as_of if as_of is not None else matches["date"].max() + pd.Timedelta(seconds=1)
        df = self._prepare(matches, as_of)
        if len(df) < 50:
            raise ValueError(f"too few matches to fit ({len(df)})")
        self.fitted_as_of = as_of
        self.teams = sorted(set(df["home"]).union(df["away"]))
        self.leagues = sorted(df["league"].astype(str).unique())
        counts = pd.concat([df["home"], df["away"]]).value_counts()
        self.team_counts = counts.to_dict()
        ti = {t: i for i, t in enumerate(self.teams)}
        li = {l: i for i, l in enumerate(self.leagues)}
        h = df["home"].map(ti).to_numpy()
        a = df["away"].map(ti).to_numpy()
        lg = df["league"].astype(str).map(li).to_numpy()
        neutral = df["neutral"].fillna(False).astype(bool).to_numpy()
        yh = df["fthg"].to_numpy(float)
        ya = df["ftag"].to_numpy(float)
        w = time_weights(df["date"], as_of, self.xi)
        self._fit_ht_share(df, w)
        n, L = len(self.teams), len(self.leagues)
        hmask = (~neutral).astype(float)

        def unpack(p):
            return p[:L], p[L:2 * L], p[2 * L:2 * L + n], p[2 * L + n:]

        def nll(p):
            mu, home, att, de = unpack(p)
            eh = mu[lg] + home[lg] * hmask + att[h] - de[a]
            ea = mu[lg] + att[a] - de[h]
            lh, la = np.exp(eh), np.exp(ea)
            ll = w * (yh * eh - lh + ya * ea - la)
            f = -ll.sum() + 0.5 * self.l2 * (att @ att + de @ de)
            rh, ra = -w * (yh - lh), -w * (ya - la)
            g_mu = np.bincount(lg, rh + ra, L)
            g_home = np.bincount(lg, rh * hmask, L)
            g_att = np.bincount(h, rh, n) + np.bincount(a, ra, n) + self.l2 * att
            g_def = -np.bincount(a, rh, n) - np.bincount(h, ra, n) + self.l2 * de
            return f, np.concatenate([g_mu, g_home, g_att, g_def])

        p0 = np.zeros(2 * L + 2 * n)
        p0[:L] = np.log(max((yh.mean() + ya.mean()) / 2, 0.1))
        p0[L:2 * L] = 0.2
        res = minimize(nll, p0, jac=True, method="L-BFGS-B", options={"maxiter": 500})
        self.params = res.x
        self._post_fit(df, w, as_of)
        return self

    def _fit_ht_share(self, df: pd.DataFrame, w: np.ndarray) -> None:
        ht = df.dropna(subset=["hthg", "htag"])
        if len(ht) >= 100 and ht["fthg"].sum() > 0 and ht["ftag"].sum() > 0:
            self.ht_share = (float(np.clip(ht["hthg"].sum() / ht["fthg"].sum(), 0.3, 0.6)),
                             float(np.clip(ht["htag"].sum() / ht["ftag"].sum(), 0.3, 0.6)))

    def _post_fit(self, df, w, as_of) -> None:  # hook for subclasses
        pass

    # ------------------------------------------------------------- predict
    def _unpack(self):
        L, n = len(self.leagues), len(self.teams)
        p = self.params
        return p[:L], p[L:2 * L], p[2 * L:2 * L + n], p[2 * L + n:]

    def lambdas(self, home: str, away: str, league: str, neutral: bool = False) -> tuple[float, float, list[str]]:
        if self.params is None:
            raise RuntimeError("model not fitted")
        notes = []
        ti = {t: i for i, t in enumerate(self.teams)}
        mu, hadv, att, de = self._unpack()
        li = self.leagues.index(league) if league in self.leagues else None
        if li is None:
            notes.append(f"league '{league}' not in training data; using pooled average intercept")
            m_, ha_ = float(mu.mean()), float(hadv.mean())
        else:
            m_, ha_ = float(mu[li]), float(hadv[li])
        for t in (home, away):
            if t not in ti:
                raise KeyError(f"no history for team '{t}'")
            if self.team_counts.get(t, 0) < self.min_team_matches:
                notes.append(f"{t}: only {self.team_counts.get(t, 0)} matches in training window")
        hi, ai = ti[home], ti[away]
        lh = np.exp(m_ + (0 if neutral else ha_) + att[hi] - de[ai])
        la = np.exp(m_ + att[ai] - de[hi])
        return float(lh), float(la), notes

    def predict(self, home: str, away: str, league: str, neutral: bool = False) -> ModelOutput:
        try:
            lh, la, notes = self.lambdas(home, away, league, neutral)
        except KeyError as exc:
            return ModelOutput(self.name, self.family, available=False, notes=[str(exc)])
        return ModelOutput(self.name, self.family, markets_from_lambdas(lh, la, 0.0, self.ht_share),
                           {"lambda_home": lh, "lambda_away": la}, notes)

    def team_table(self) -> pd.DataFrame:
        _, _, att, de = self._unpack()
        return pd.DataFrame({"team": self.teams, "attack": att, "defence": de,
                             "matches": [self.team_counts.get(t, 0) for t in self.teams]}).sort_values("attack", ascending=False)
