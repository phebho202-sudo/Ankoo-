"""Dixon & Coles (1997) model.

Extends the Poisson team-strength model with (1) the low-score dependence
parameter rho, which corrects the under/over-estimation of 0-0, 1-0, 0-1 and
1-1 results by independent Poissons, and (2) exponential time decay
(xi = 0.0019/day, i.e. a half-life of about one year, as in the paper).

Estimation is two-stage: team strengths by weighted Poisson MLE, then rho
by weighted MLE of the tau-corrected likelihood given those strengths
(a standard, numerically stable approximation of the joint MLE).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from src.common.types import ModelOutput
from src.football.markets import markets_from_lambdas
from src.football.poisson import PoissonModel


@dataclass
class DixonColesModel(PoissonModel):
    name: str = "dixon_coles"
    family: str = "goal-rate"
    l2: float = 1.0
    rho: float = 0.0

    def _post_fit(self, df: pd.DataFrame, w: np.ndarray, as_of) -> None:
        ti = {t: i for i, t in enumerate(self.teams)}
        li = {l: i for i, l in enumerate(self.leagues)}
        mu, hadv, att, de = self._unpack()
        h = df["home"].map(ti).to_numpy()
        a = df["away"].map(ti).to_numpy()
        lg = df["league"].astype(str).map(li).to_numpy()
        hm = (~df["neutral"].fillna(False).astype(bool).to_numpy()).astype(float)
        lh = np.exp(mu[lg] + hadv[lg] * hm + att[h] - de[a])
        la = np.exp(mu[lg] + att[a] - de[h])
        x = df["fthg"].to_numpy(int)
        y = df["ftag"].to_numpy(int)
        m00, m01, m10, m11 = (x == 0) & (y == 0), (x == 0) & (y == 1), (x == 1) & (y == 0), (x == 1) & (y == 1)

        def nll(rho):
            tau = np.ones_like(lh)
            tau[m00] = 1 - lh[m00] * la[m00] * rho
            tau[m01] = 1 + lh[m01] * rho
            tau[m10] = 1 + la[m10] * rho
            tau[m11] = 1 - rho
            if np.any(tau <= 0):
                return 1e12
            return -(w * np.log(tau)).sum()

        # rho must keep all tau factors positive for typical lambdas
        res = minimize_scalar(nll, bounds=(-0.25, 0.25), method="bounded")
        self.rho = float(res.x)

    def predict(self, home: str, away: str, league: str, neutral: bool = False) -> ModelOutput:
        try:
            lh, la, notes = self.lambdas(home, away, league, neutral)
        except KeyError as exc:
            return ModelOutput(self.name, self.family, available=False, notes=[str(exc)])
        return ModelOutput(self.name, self.family, markets_from_lambdas(lh, la, self.rho, self.ht_share),
                           {"lambda_home": lh, "lambda_away": la, "rho": self.rho}, notes)
