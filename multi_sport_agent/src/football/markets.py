"""Football market maths: score matrices -> market probabilities, and
settlement of every market against a final result.

Market key convention ("GROUP:selection"):
  1X2:home|draw|away, DC:1X|12|X2, DNB:home|away, OU:over_2.5 / OU:under_2.5,
  BTTS:yes|no, TEAM_OU:home_over_0.5, 1H_OU:over_0.5, 2H_OU:over_1.5,
  HT:home|draw|away, CS:2-1, CLEAN_SHEET:home|away, AH:home_-1.5 / AH:away_+0.5
"""
from __future__ import annotations

import numpy as np
from scipy.stats import poisson

MAX_GOALS = 10
TOTAL_LINES = [0.5, 1.5, 2.5, 3.5, 4.5]
UNDER_LINES = [1.5, 2.5, 3.5]
HALF_LINES = [0.5, 1.5]
AH_LINES = [-2.5, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.5]

MARKET_GROUP_NAMES = {
    "1X2": "Match result", "DC": "Double chance", "DNB": "Draw no bet", "OU": "Total goals",
    "BTTS": "Both teams to score", "TEAM_OU": "Team goals", "1H_OU": "First-half goals",
    "2H_OU": "Second-half goals", "HT": "Half-time result", "CS": "Correct score",
    "CLEAN_SHEET": "Clean sheet", "AH": "Asian handicap",
}


def poisson_matrix(lh: float, la: float, max_goals: int = MAX_GOALS) -> np.ndarray:
    g = np.arange(max_goals + 1)
    m = np.outer(poisson.pmf(g, lh), poisson.pmf(g, la))
    return m / m.sum()


def dixon_coles_tau(lh: float, la: float, rho: float) -> np.ndarray:
    """Dixon & Coles (1997) low-score dependence correction factors."""
    tau = np.ones((2, 2))
    tau[0, 0] = 1 - lh * la * rho
    tau[0, 1] = 1 + lh * rho
    tau[1, 0] = 1 + la * rho
    tau[1, 1] = 1 - rho
    return tau


def dixon_coles_matrix(lh: float, la: float, rho: float, max_goals: int = MAX_GOALS) -> np.ndarray:
    m = poisson_matrix(lh, la, max_goals)
    m[:2, :2] *= np.clip(dixon_coles_tau(lh, la, rho), 1e-6, None)
    return m / m.sum()


def markets_from_matrix(m: np.ndarray, lh: float | None = None, la: float | None = None,
                        ht_share: tuple[float, float] = (0.445, 0.445), include_cs: int = 10) -> dict[str, float]:
    n = m.shape[0]
    hg, ag = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    total = hg + ag
    diff = hg - ag
    p_home, p_draw, p_away = m[diff > 0].sum(), m[diff == 0].sum(), m[diff < 0].sum()
    out: dict[str, float] = {
        "1X2:home": p_home, "1X2:draw": p_draw, "1X2:away": p_away,
        "DC:1X": p_home + p_draw, "DC:12": p_home + p_away, "DC:X2": p_draw + p_away,
        "DNB:home": p_home / max(p_home + p_away, 1e-12), "DNB:away": p_away / max(p_home + p_away, 1e-12),
        "BTTS:yes": m[(hg > 0) & (ag > 0)].sum(),
        "TEAM_OU:home_over_0.5": m[hg > 0].sum(), "TEAM_OU:away_over_0.5": m[ag > 0].sum(),
        "TEAM_OU:home_over_1.5": m[hg > 1].sum(), "TEAM_OU:away_over_1.5": m[ag > 1].sum(),
        "CLEAN_SHEET:home": m[ag == 0].sum(), "CLEAN_SHEET:away": m[hg == 0].sum(),
    }
    out["BTTS:no"] = 1 - out["BTTS:yes"]
    for line in TOTAL_LINES:
        out[f"OU:over_{line}"] = m[total > line].sum()
    for line in UNDER_LINES:
        out[f"OU:under_{line}"] = m[total < line].sum()
    # Asian handicap from the home side's perspective; away = mirrored line.
    # Whole lines can push (stake returned): like a bookmaker price and like
    # draw-no-bet, the probability is CONDITIONAL on the bet not being voided;
    # the push probability is reported separately.
    for line in AH_LINES:
        adj = diff + line
        win, push = m[adj > 0].sum(), m[adj == 0].sum()
        win_a = m[-diff - line > 0].sum()
        denom = max(1 - push, 1e-12)
        out[f"AH:home_{line:+.1f}"] = win / denom
        out[f"AH:away_{-line:+.1f}"] = win_a / denom
        if push > 1e-9:
            out[f"AH_PUSH:home_{line:+.1f}"] = push
            out[f"AH_PUSH:away_{-line:+.1f}"] = push
    # correct scores (top N)
    flat = [(m[i, j], i, j) for i in range(min(n, 7)) for j in range(min(n, 7))]
    for p, i, j in sorted(flat, reverse=True)[:include_cs]:
        out[f"CS:{i}-{j}"] = p
    # half markets via goal-share split of the expected goals
    if lh is None or la is None:
        lh = float((m * hg).sum())
        la = float((m * ag).sum())
    sh, sa = ht_share
    l1h, l1a = lh * sh, la * sa
    l2h, l2a = lh * (1 - sh), la * (1 - sa)
    m1 = poisson_matrix(l1h, l1a, 8)
    d1 = np.subtract.outer(np.arange(9), np.arange(9))
    out["HT:home"], out["HT:draw"], out["HT:away"] = m1[d1 > 0].sum(), m1[d1 == 0].sum(), m1[d1 < 0].sum()
    for line in HALF_LINES:
        out[f"1H_OU:over_{line}"] = 1 - poisson.cdf(int(line), l1h + l1a)
        out[f"2H_OU:over_{line}"] = 1 - poisson.cdf(int(line), l2h + l2a)
    return {k: float(np.clip(v, 0.0, 1.0)) for k, v in out.items()}


def markets_from_lambdas(lh: float, la: float, rho: float = 0.0, ht_share=(0.445, 0.445)) -> dict[str, float]:
    m = dixon_coles_matrix(lh, la, rho) if rho else poisson_matrix(lh, la)
    return markets_from_matrix(m, lh, la, ht_share)


# ----------------------------------------------------------------------------
# Settlement
# ----------------------------------------------------------------------------
def settle(market: str, fthg: float, ftag: float, hthg: float | None = None, htag: float | None = None):
    """Return 1 (won), 0 (lost), 0.5 (push / void) or None (cannot settle,
    e.g. half-time score unknown)."""
    group, sel = market.split(":", 1)
    if fthg is None or ftag is None or np.isnan(fthg) or np.isnan(ftag):
        return None
    hg, ag = int(fthg), int(ftag)
    tot, d = hg + ag, hg - ag
    if group == "1X2":
        return int({"home": d > 0, "draw": d == 0, "away": d < 0}[sel])
    if group == "DC":
        return int({"1X": d >= 0, "12": d != 0, "X2": d <= 0}[sel])
    if group == "DNB":
        if d == 0:
            return 0.5
        return int((d > 0) if sel == "home" else (d < 0))
    if group == "OU":
        side, line = sel.split("_")
        return int(tot > float(line)) if side == "over" else int(tot < float(line))
    if group == "BTTS":
        y = hg > 0 and ag > 0
        return int(y if sel == "yes" else not y)
    if group == "TEAM_OU":
        team, _, line = sel.split("_")
        g = hg if team == "home" else ag
        return int(g > float(line))
    if group == "CLEAN_SHEET":
        return int((ag == 0) if sel == "home" else (hg == 0))
    if group == "CS":
        h, a = sel.split("-")
        return int(hg == int(h) and ag == int(a))
    if group == "AH":
        team, line = sel.split("_")
        line = float(line)
        adj = (d if team == "home" else -d) + line
        return 0.5 if adj == 0 else int(adj > 0)
    if group in ("HT", "1H_OU", "2H_OU"):
        if hthg is None or htag is None or np.isnan(hthg) or np.isnan(htag):
            return None
        h1, a1 = int(hthg), int(htag)
        if group == "HT":
            dd = h1 - a1
            return int({"home": dd > 0, "draw": dd == 0, "away": dd < 0}[sel])
        line = float(sel.split("_")[1])
        g = (h1 + a1) if group == "1H_OU" else (tot - h1 - a1)
        return int(g > line)
    return None


def describe(market: str, home: str = "Home", away: str = "Away") -> str:
    group, sel = market.split(":", 1)
    name = MARKET_GROUP_NAMES.get(group, group)
    sel_h = sel.replace("home", home).replace("away", away).replace("_", " ")
    if group == "1X2":
        sel_h = {"home": f"{home} win", "draw": "Draw", "away": f"{away} win"}[sel]
    if group == "DC":
        sel_h = {"1X": f"{home} or draw", "12": f"{home} or {away}", "X2": f"{away} or draw"}[sel]
    return f"{name}: {sel_h}"
