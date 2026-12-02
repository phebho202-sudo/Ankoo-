"""Monte Carlo simulation with parameter uncertainty.

The simulation is *derived* from the ensemble's expected scores, so it is
not an independent model (it is excluded from ensemble averaging). Its
purpose is to (a) give a simulation-based estimate for every market and
(b) propagate uncertainty in the expected scores into 90% intervals for each
probability.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

import config
from src.common.types import ModelOutput
from src.football.markets import markets_from_lambdas


def football_monte_carlo(lh: float, la: float, log_sd: float = 0.12, rho: float = 0.0,
                         ht_share=(0.445, 0.445), n_sims: int | None = None, n_param: int = 150,
                         seed: int = config.RANDOM_SEED) -> tuple[ModelOutput, dict[str, tuple[float, float]]]:
    """``log_sd``: uncertainty (sd) of log expected goals, e.g. from the spread
    between models plus estimation error."""
    n_sims = n_sims or config.MONTE_CARLO_SIMULATIONS
    rng = np.random.default_rng(seed)
    # parameter draws -> analytic market probabilities -> intervals
    lhs = np.exp(np.log(lh) + rng.normal(0, log_sd, n_param))
    las = np.exp(np.log(la) + rng.normal(0, log_sd, n_param))
    draws = [markets_from_lambdas(a, b, rho, ht_share) for a, b in zip(lhs, las)]
    keys = set(draws[0]).intersection(*draws[1:])  # top-N correct scores can differ between draws
    intervals = {k: (float(np.quantile([d[k] for d in draws], 0.05)), float(np.quantile([d[k] for d in draws], 0.95)))
                 for k in keys}
    # match simulation (goal by half) with lambda uncertainty
    sl = np.exp(np.log(lh) + rng.normal(0, log_sd, n_sims))
    sa = np.exp(np.log(la) + rng.normal(0, log_sd, n_sims))
    h1, a1 = rng.poisson(sl * ht_share[0]), rng.poisson(sa * ht_share[1])
    h2, a2 = rng.poisson(sl * (1 - ht_share[0])), rng.poisson(sa * (1 - ht_share[1]))
    hg, ag = h1 + h2, a1 + a2
    tot = hg + ag
    m = {
        "1X2:home": (hg > ag).mean(), "1X2:draw": (hg == ag).mean(), "1X2:away": (hg < ag).mean(),
        "BTTS:yes": ((hg > 0) & (ag > 0)).mean(), "HT:home": (h1 > a1).mean(), "HT:draw": (h1 == a1).mean(),
        "HT:away": (h1 < a1).mean(), "TEAM_OU:home_over_0.5": (hg > 0).mean(), "TEAM_OU:away_over_0.5": (ag > 0).mean(),
        "CLEAN_SHEET:home": (ag == 0).mean(), "CLEAN_SHEET:away": (hg == 0).mean(),
    }
    m["BTTS:no"] = 1 - m["BTTS:yes"]
    m["DC:1X"], m["DC:12"], m["DC:X2"] = m["1X2:home"] + m["1X2:draw"], 1 - m["1X2:draw"], m["1X2:draw"] + m["1X2:away"]
    for line in (0.5, 1.5, 2.5, 3.5, 4.5):
        m[f"OU:over_{line}"] = (tot > line).mean()
    for line in (1.5, 2.5, 3.5):
        m[f"OU:under_{line}"] = (tot < line).mean()
    for line in (0.5, 1.5):
        m[f"1H_OU:over_{line}"] = ((h1 + a1) > line).mean()
        m[f"2H_OU:over_{line}"] = ((h2 + a2) > line).mean()
    out = ModelOutput("monte_carlo", "simulation", {k: float(v) for k, v in m.items()},
                      {"lambda_home": lh, "lambda_away": la, "n_sims": n_sims, "log_sd": log_sd},
                      ["derived from ensemble expected goals; not an independent model"])
    return out, intervals


def basketball_monte_carlo(mu_home: float, mu_away: float, sd_margin: float, sd_total: float,
                           mean_sd: float = 2.0, n_sims: int | None = None, seed: int = config.RANDOM_SEED,
                           shares: dict | None = None) -> tuple[ModelOutput, dict]:
    """Simulate final scores from a bivariate normal on (margin, total).
    ``mean_sd`` is the uncertainty of the expected margin itself (model spread)."""
    n_sims = n_sims or config.MONTE_CARLO_SIMULATIONS
    rng = np.random.default_rng(seed)
    mu_m, mu_t = mu_home - mu_away, mu_home + mu_away
    m_mean = rng.normal(mu_m, mean_sd, n_sims)
    t_mean = rng.normal(mu_t, mean_sd * 1.5, n_sims)
    margin = m_mean + rng.normal(0, sd_margin, n_sims)
    total = t_mean + rng.normal(0, sd_total, n_sims)
    # overtime: a tie after regulation is decided ~50/50 tilted by strength
    tie = np.abs(margin) < 0.5
    p_ot_home = norm.cdf(mu_m / max(sd_margin, 1) * 0.5)
    margin = np.where(tie, np.where(rng.random(n_sims) < p_ot_home, 1.0, -1.0), margin)
    out = {"ML:home": float((margin > 0).mean()), "ML:away": float((margin < 0).mean())}
    out_exp = {"exp_margin": mu_m, "exp_total": mu_t, "n_sims": n_sims}
    intervals = {}
    # interval for win probability from mean uncertainty
    pm = norm.cdf(rng.normal(mu_m, mean_sd, 400) / np.sqrt(sd_margin ** 2))
    intervals["ML:home"] = (float(np.quantile(pm, .05)), float(np.quantile(pm, .95)))
    intervals["ML:away"] = (1 - intervals["ML:home"][1], 1 - intervals["ML:home"][0])
    return ModelOutput("monte_carlo", "simulation", out, out_exp,
                       ["derived from ensemble expected scores; not an independent model"]), intervals
