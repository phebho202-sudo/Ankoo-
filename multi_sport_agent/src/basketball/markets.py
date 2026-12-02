"""Basketball market maths (normal approximations) and settlement.

Final margin and total are modelled as normal variables with standard
deviations estimated from data. Half / quarter markets use the league's
measured share of scoring in that period and the measured ratio of period
to full-game margin variability. Ties in a half/quarter are possible and
are priced with a continuity correction (|X| < 0.5).

Market keys:
  ML:home|away, SPREAD:home_-5.5, SPREAD:away_+5.5, TOTAL:over_221.5,
  TOTAL:under_221.5, TEAM_TOTAL:home_over_112.5, TEAM_TOTAL:away_under_108.5,
  1H_ML:home|draw|away, Q1_ML:home|draw|away, 1H_TOTAL:over_110.5,
  Q1_TOTAL:over_55.5 ... Q4_TOTAL
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.stats import norm

MARKET_GROUP_NAMES = {
    "ML": "Match winner", "SPREAD": "Point spread", "TOTAL": "Total points", "TEAM_TOTAL": "Team total",
    "1H_ML": "First-half winner", "Q1_ML": "First-quarter winner", "1H_TOTAL": "First-half total",
    "Q1_TOTAL": "Q1 total", "Q2_TOTAL": "Q2 total", "Q3_TOTAL": "Q3 total", "Q4_TOTAL": "Q4 total",
}


@dataclass
class PeriodParams:
    """League scoring structure, estimated from historical line scores."""
    share_h1: float = 0.50
    share_q: tuple = (0.25, 0.25, 0.25, 0.25)
    ratio_sd_h1: float = 0.68      # sd(1H margin) / sd(full margin)
    ratio_sd_q1: float = 0.48
    ratio_sd_total_h1: float = 0.62
    ratio_sd_total_q: float = 0.45
    has_quarters: bool = True
    n_games: int = 0
    note: str = "defaults (no line-score data)"

    @classmethod
    def estimate(cls, games, league: str) -> "PeriodParams":
        import pandas as pd
        g = games[(games["status"] == "final")].dropna(subset=["home_pts", "away_pts", "home_h1", "away_h1"])
        reg = pd.to_numeric(g["periods"], errors="coerce") <= (2 if league == "NCAAM" else 4)
        g = g[reg]
        if len(g) < 100:
            return cls()
        tot = g["home_pts"] + g["away_pts"]
        mar = g["home_pts"] - g["away_pts"]
        h1t = g["home_h1"] + g["away_h1"]
        h1m = g["home_h1"] - g["away_h1"]
        p = cls(share_h1=float(h1t.sum() / tot.sum()), ratio_sd_h1=float(h1m.std() / mar.std()),
                ratio_sd_total_h1=float(h1t.std() / tot.std()), n_games=len(g),
                note=f"estimated from {len(g)} regulation games")
        if league != "NCAAM" and g[["home_q1", "away_q1", "home_q4", "away_q4"]].notna().all(axis=1).sum() >= 100:
            qs = [(g[f"home_q{i}"] + g[f"away_q{i}"]) for i in range(1, 5)]
            p.share_q = tuple(float(q.sum() / tot.sum()) for q in qs)
            q1m = g["home_q1"] - g["away_q1"]
            p.ratio_sd_q1 = float(q1m.std() / mar.std())
            p.ratio_sd_total_q = float(np.mean([q.std() for q in qs]) / tot.std())
        else:
            p.has_quarters = False
        return p


def half_lines(center: float, offsets) -> list[float]:
    base = np.floor(center) + 0.5
    return sorted({float(base + o) for o in offsets})


def _three_way(mu: float, sd: float) -> tuple[float, float, float]:
    p_home = 1 - norm.cdf(0.5, mu, sd)
    p_away = norm.cdf(-0.5, mu, sd)
    return p_home, 1 - p_home - p_away, p_away


def markets(mu_home: float, mu_away: float, sd_margin: float, sd_total: float, period: PeriodParams,
            spread_lines: list[float] | None = None, total_lines: list[float] | None = None,
            team_lines: dict | None = None, include_periods: bool = True,
            h1_total_lines: list[float] | None = None) -> dict[str, float]:
    """``spread_lines`` are *home* handicaps (e.g. -5.5 = home gives 5.5)."""
    mu_m, mu_t = mu_home - mu_away, mu_home + mu_away
    out = {"ML:home": float(1 - norm.cdf(0, mu_m, sd_margin))}
    out["ML:away"] = 1 - out["ML:home"]
    if spread_lines is None:
        spread_lines = [-l for l in half_lines(mu_m, (-6, -3, 0, 3, 6))]
    for L in spread_lines:
        # home covers if margin + L > 0
        p = 1 - norm.cdf(-L, mu_m, sd_margin)
        if float(L).is_integer():
            push = norm.cdf(-L + 0.5, mu_m, sd_margin) - norm.cdf(-L - 0.5, mu_m, sd_margin)
            p = 1 - norm.cdf(-L + 0.5, mu_m, sd_margin)
            out[f"SPREAD_PUSH:home_{L:+.1f}"] = float(push)
        out[f"SPREAD:home_{L:+.1f}"] = float(p)
        out[f"SPREAD:away_{-L:+.1f}"] = float(1 - p - out.get(f"SPREAD_PUSH:home_{L:+.1f}", 0.0))
    if total_lines is None:
        total_lines = half_lines(mu_t, (-10, -5, 0, 5, 10))
    for L in total_lines:
        out[f"TOTAL:over_{L}"] = float(1 - norm.cdf(L, mu_t, sd_total))
        out[f"TOTAL:under_{L}"] = float(norm.cdf(L, mu_t, sd_total))
    sd_team = float(np.sqrt(sd_total ** 2 + sd_margin ** 2) / 2)
    for side, mu in (("home", mu_home), ("away", mu_away)):
        lines = (team_lines or {}).get(side) or half_lines(mu, (-5, 0, 5))
        for L in lines:
            out[f"TEAM_TOTAL:{side}_over_{L}"] = float(1 - norm.cdf(L, mu, sd_team))
            out[f"TEAM_TOTAL:{side}_under_{L}"] = float(norm.cdf(L, mu, sd_team))
    if include_periods:
        h, d, a = _three_way(mu_m * period.share_h1, sd_margin * period.ratio_sd_h1)
        out.update({"1H_ML:home": h, "1H_ML:draw": d, "1H_ML:away": a})
        mu_h1t = mu_t * period.share_h1
        for L in (h1_total_lines or half_lines(mu_h1t, (-5, 0, 5))):
            out[f"1H_TOTAL:over_{L}"] = float(1 - norm.cdf(L, mu_h1t, sd_total * period.ratio_sd_total_h1))
        if period.has_quarters:
            h, d, a = _three_way(mu_m * period.share_q[0], sd_margin * period.ratio_sd_q1)
            out.update({"Q1_ML:home": h, "Q1_ML:draw": d, "Q1_ML:away": a})
            for i, sh in enumerate(period.share_q, start=1):
                mu_q = mu_t * sh
                for L in half_lines(mu_q, (0,)):
                    out[f"Q{i}_TOTAL:over_{L}"] = float(1 - norm.cdf(L, mu_q, sd_total * period.ratio_sd_total_q))
    return {k: float(np.clip(v, 0, 1)) for k, v in out.items()}


def line_kwargs(lines: dict | None) -> dict:
    lines = lines or {}
    return {"spread_lines": lines.get("spread"), "total_lines": lines.get("total"),
            "team_lines": lines.get("team"), "h1_total_lines": lines.get("h1_total")}


def settle(market: str, row: dict):
    """1 won, 0 lost, 0.5 push, None if unsettleable. ``row`` holds home_pts,
    away_pts, home_h1, away_h1, home_q1..q4, away_q1..q4."""
    group, sel = market.split(":", 1)
    hp, ap = row.get("home_pts"), row.get("away_pts")
    if hp is None or ap is None or np.isnan(hp) or np.isnan(ap):
        return None
    margin, total = hp - ap, hp + ap
    if group == "ML":
        return int(margin > 0) if sel == "home" else int(margin < 0)
    if group == "SPREAD":
        side, line = sel.split("_")
        adj = (margin if side == "home" else -margin) + float(line)
        return 0.5 if adj == 0 else int(adj > 0)
    if group == "TOTAL":
        side, line = sel.split("_")
        if total == float(line):
            return 0.5
        return int(total > float(line)) if side == "over" else int(total < float(line))
    if group == "TEAM_TOTAL":
        team, side, line = sel.split("_")
        pts = hp if team == "home" else ap
        if pts == float(line):
            return 0.5
        return int(pts > float(line)) if side == "over" else int(pts < float(line))
    if group in ("1H_ML", "1H_TOTAL"):
        h1, a1 = row.get("home_h1"), row.get("away_h1")
        if h1 is None or a1 is None or np.isnan(h1) or np.isnan(a1):
            return None
        if group == "1H_ML":
            d = h1 - a1
            return int({"home": d > 0, "draw": d == 0, "away": d < 0}[sel])
        return int((h1 + a1) > float(sel.split("_")[1]))
    if group == "Q1_ML" or group.endswith("_TOTAL") and group.startswith("Q"):
        q = int(group[1]) if group.startswith("Q") else 1
        hq, aq = row.get(f"home_q{q}"), row.get(f"away_q{q}")
        if hq is None or aq is None or np.isnan(hq) or np.isnan(aq):
            return None
        if group == "Q1_ML":
            d = hq - aq
            return int({"home": d > 0, "draw": d == 0, "away": d < 0}[sel])
        return int((hq + aq) > float(sel.split("_")[1]))
    return None


def describe(market: str, home: str = "Home", away: str = "Away") -> str:
    group, sel = market.split(":", 1)
    name = MARKET_GROUP_NAMES.get(group, group)
    s = sel.replace("home", home).replace("away", away).replace("_", " ")
    return f"{name}: {s}"
