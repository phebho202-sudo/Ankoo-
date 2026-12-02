"""Player-level statistical models (points, rebounds, assists, P+R+A).

A projection is ONLY produced when all of the following are verified:
  * availability: the player is not listed Out/Doubtful in the injury report
    retrieved for this run (Questionable / Day-To-Day -> produced with a warning);
  * expected minutes: >= 5 of the team's last 15 games with >= 10 minutes,
    expected minutes estimated from recent games actually played;
  * historical statistics: per-minute production from those games.
Anything else is reported as "not produced" with the reason.

Model: exponentially-weighted per-minute rates x expected minutes; the
distribution is negative binomial with the player's own measured
over-dispersion (variance/mean, floored at 1.05).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import nbinom, poisson

STATS = {"pts": "Points", "reb": "Rebounds", "ast": "Assists", "pra": "Pts+Reb+Ast"}
LINE_STEP = {"pts": 2.0, "reb": 1.0, "ast": 1.0, "pra": 3.0}
EXCLUDE_STATUSES = {"out", "doubtful", "suspension", "suspended", "inactive", "out for season"}
WARN_STATUSES = {"questionable", "day-to-day", "probable", "game time decision", "gtd"}


@dataclass
class PlayerProjection:
    player: str
    player_id: str
    team: str
    status: str                     # "projected" | "not produced"
    reason: str = ""
    availability: str = "not listed on injury report"
    injury_checked_at: str | None = None
    games_used: int = 0
    exp_minutes: float | None = None
    minutes_cv: float | None = None
    projections: dict = field(default_factory=dict)  # stat -> {mean, p10, p50, p90, lines:{line: p_over}}
    warnings: list = field(default_factory=list)
    source: str = "ESPN box scores"

    def to_dict(self) -> dict:
        return asdict(self)


def _nb_params(mean: float, disp: float):
    """Negative binomial (n, p) with variance = disp * mean."""
    disp = max(disp, 1.05)
    var = disp * mean
    p = mean / var
    n = mean * p / (1 - p)
    return n, p


def _dist(mean: float, disp: float):
    if mean <= 0:
        return poisson(1e-6)
    n, p = _nb_params(mean, disp)
    return nbinom(n, p)


def project_player(logs: pd.DataFrame, injury_status: str | None, injury_checked_at: str | None,
                   half_life_games: float = 6.0, min_games: int = 5, min_minutes: float = 10.0,
                   lines: dict | None = None) -> PlayerProjection:
    """``logs``: the player's rows from the team's recent games (most recent
    last), including DNP rows (min = 0)."""
    last = logs.iloc[-1]
    proj = PlayerProjection(str(last["player"]), str(last["player_id"]), str(last["team"]), "not produced",
                            injury_checked_at=injury_checked_at)
    if injury_checked_at is None:
        proj.reason = "injury report could not be retrieved – availability unverified"
        return proj
    st = (injury_status or "").strip().lower()
    if st:
        proj.availability = injury_status
        if st in EXCLUDE_STATUSES or st.startswith("out"):
            proj.reason = f"listed as {injury_status}"
            return proj
        if st in WARN_STATUSES:
            proj.warnings.append(f"availability uncertain: listed as {injury_status}")
    recent = logs.tail(15)
    played = recent[recent["min"].fillna(0) >= min_minutes]
    proj.games_used = len(played)
    if len(played) < min_games:
        proj.reason = f"only {len(played)} of last {len(recent)} team games with >= {min_minutes:.0f} minutes"
        return proj
    if recent["min"].fillna(0).tail(3).eq(0).all():
        proj.reason = "did not play in any of the team's last 3 games"
        return proj
    w = 0.5 ** (np.arange(len(played))[::-1] / half_life_games)
    mins = played["min"].to_numpy(float)
    exp_min = float(np.average(mins, weights=w))
    proj.exp_minutes = round(exp_min, 1)
    proj.minutes_cv = float(np.std(mins) / max(np.mean(mins), 1))
    if proj.minutes_cv > 0.35:
        proj.warnings.append(f"volatile minutes (CV {proj.minutes_cv:.2f})")
    if recent["min"].fillna(0).iloc[-1] == 0:
        proj.warnings.append("did not play in the team's most recent game")
    played = played.assign(pra=played["pts"] + played["reb"] + played["ast"])
    for stat in STATS:
        vals = played[stat].to_numpy(float)
        rate = float(np.average(vals / mins, weights=w))
        mean = rate * exp_min
        disp = float(np.var(vals, ddof=1) / max(np.mean(vals), 0.5)) if len(vals) > 2 else 1.5
        d = _dist(mean, disp)
        step = LINE_STEP[stat]
        med = float(d.median())
        cand = (lines or {}).get(stat) or sorted({max(0.5, np.floor(med) + 0.5 + k * step) for k in (-2, -1, 0, 1, 2)})
        proj.projections[stat] = {
            "label": STATS[stat], "mean": round(mean, 2), "p10": float(d.ppf(0.1)), "p50": med, "p90": float(d.ppf(0.9)),
            "dispersion": round(max(disp, 1.05), 2), "season_avg_used_games": round(float(vals.mean()), 2),
            "lines": {float(L): float(1 - d.cdf(np.floor(L))) for L in cand},
        }
    proj.status = "projected"
    return proj


def project_team(team_logs: pd.DataFrame, injuries: pd.DataFrame | None, injury_checked_at: str | None,
                 market_lines: dict | None = None) -> list[PlayerProjection]:
    """Project every player who appeared for the team in the window."""
    out = []
    inj = {}
    if injuries is not None and not injuries.empty:
        for r in injuries.itertuples(index=False):
            if r.player_id:
                inj[str(r.player_id)] = r.status
            inj[str(r.player).lower()] = r.status
    events = team_logs.drop_duplicates("event_id")["event_id"].tolist()
    for pid, g in team_logs.groupby("player_id"):
        # align on the team's games so DNPs/absences count as 0 minutes
        g = g.set_index("event_id").reindex(events)
        g["min"] = g["min"].fillna(0)
        g["player"] = g["player"].ffill().bfill()
        g["player_id"], g["team"] = pid, team_logs["team"].iloc[0]
        status = inj.get(str(pid)) or inj.get(str(g["player"].iloc[-1]).lower())
        out.append(project_player(g.reset_index(), status, injury_checked_at,
                                  lines=(market_lines or {}).get(str(g["player"].iloc[-1]))))
    return sorted(out, key=lambda p: -(p.exp_minutes or 0))


def evaluate_player_model(logs: pd.DataFrame, min_history: int = 8) -> pd.DataFrame:
    """Walk-forward check of the points/rebounds/assists projections: each
    game is predicted from the player's previous games only. Returns rows of
    (stat, line, p_over, outcome) at the projection's median line."""
    rows = []
    for pid, g in logs.sort_values("date").groupby("player_id"):
        g = g.reset_index(drop=True)
        for i in range(min_history, len(g)):
            hist = g.iloc[max(0, i - 15):i]
            target = g.iloc[i]
            if target["min"] < 10:
                continue
            p = project_player(hist, None, "backtest")
            if p.status != "projected":
                continue
            for stat in ("pts", "reb", "ast"):
                pr = p.projections[stat]
                L = pr["p50"] - 0.5 if pr["p50"] >= 1 else 0.5
                d = _dist(pr["mean"], pr["dispersion"])
                actual = target[stat]
                rows.append({"player_id": pid, "date": target["date"], "stat": stat, "line": L,
                             "p_over": float(1 - d.cdf(np.floor(L))), "outcome": float(actual > L), "mean": pr["mean"],
                             "actual": actual})
    return pd.DataFrame(rows)
