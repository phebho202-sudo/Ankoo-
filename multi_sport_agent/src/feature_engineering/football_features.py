"""Pre-match football features (leak-free).

Every feature for a match is computed from the participating teams' state
*after their most recent completed match strictly before kick-off*
(``merge_asof(..., allow_exact_matches=False)``). Matches on the same day
therefore never see each other's results.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WINDOWS = (5, 10, 15)
ROLL_STATS = ["gf", "ga", "pts", "sf", "sa", "sotf", "sota", "xgf", "xga", "poss", "gf_1h", "ga_1h"]


def team_long(matches: pd.DataFrame) -> pd.DataFrame:
    """One row per team appearance in a *completed* match."""
    df = matches[matches["status"] == "final"].dropna(subset=["fthg", "ftag"])
    common = ["match_id", "date", "league", "season"]
    home = pd.DataFrame({
        **{c: df[c] for c in common}, "team": df["home"], "opp": df["away"], "is_home": 1,
        "gf": df["fthg"], "ga": df["ftag"], "sf": df["hs"], "sa": df["as_"], "sotf": df["hst"], "sota": df["ast"],
        "xgf": df["hxg"], "xga": df["axg"], "poss": df["hposs"], "gf_1h": df["hthg"], "ga_1h": df["htag"],
    })
    away = pd.DataFrame({
        **{c: df[c] for c in common}, "team": df["away"], "opp": df["home"], "is_home": 0,
        "gf": df["ftag"], "ga": df["fthg"], "sf": df["as_"], "sa": df["hs"], "sotf": df["ast"], "sota": df["hst"],
        "xgf": df["axg"], "xga": df["hxg"], "poss": df["aposs"], "gf_1h": df["htag"], "ga_1h": df["hthg"],
    })
    long = pd.concat([home, away], ignore_index=True)
    for c in ROLL_STATS:
        if c != "pts":
            long[c] = pd.to_numeric(long[c], errors="coerce")
    long["pts"] = np.select([long["gf"] > long["ga"], long["gf"] == long["ga"]], [3, 1], 0)
    long["win"] = (long["gf"] > long["ga"]).astype(float)
    long["draw"] = (long["gf"] == long["ga"]).astype(float)
    long["cs"] = (long["ga"] == 0).astype(float)
    long["btts"] = ((long["gf"] > 0) & (long["ga"] > 0)).astype(float)
    long["o25"] = ((long["gf"] + long["ga"]) > 2.5).astype(float)
    return long.sort_values(["team", "date"], kind="stable").reset_index(drop=True)


def team_states(long: pd.DataFrame) -> pd.DataFrame:
    """Rolling state of each team *including* the match on that row."""
    g = long.groupby("team", sort=False)
    out = long[["team", "date", "match_id", "league", "season", "is_home"]].copy()
    rolled = {f"{c}_l{w}": g[c].transform(lambda s, w=w: s.rolling(w, min_periods=max(2, w // 3)).mean())
              for w in WINDOWS for c in ROLL_STATS + ["win", "draw", "cs", "btts", "o25"]}
    out = pd.concat([out, pd.DataFrame(rolled, index=out.index)], axis=1)
    out["n_matches"] = g.cumcount() + 1
    out["season_ppg"] = long.groupby(["team", "season"])["pts"].transform(lambda s: s.expanding().mean())
    out["season_gd_pg"] = long.assign(gd=long["gf"] - long["ga"]).groupby(["team", "season"])["gd"].transform(lambda s: s.expanding().mean())
    out["season_played"] = long.groupby(["team", "season"]).cumcount() + 1
    # venue-specific form (last 5 home games for home appearances, etc.)
    for c in ("gf", "ga", "pts"):
        out[f"{c}_venue_l5"] = long.groupby(["team", "is_home"])[c].transform(lambda s: s.rolling(5, min_periods=2).mean())
    out["last_date"] = long["date"]
    out["matches_14d"] = g["date"].transform(lambda s: _count_recent(s, 14))
    return out


def _count_recent(dates: pd.Series, days: int) -> pd.Series:
    vals = dates.to_numpy()
    res = np.zeros(len(vals))
    j = 0
    for i in range(len(vals)):
        while vals[i] - vals[j] > np.timedelta64(days, "D"):
            j += 1
        res[i] = i - j + 1
    return pd.Series(res, index=dates.index)


def _asof(fixtures: pd.DataFrame, states: pd.DataFrame, side: str) -> pd.DataFrame:
    left = fixtures[["match_id", "date", side]].rename(columns={side: "team"}).sort_values("date")
    # tie-break equal timestamps by the running match count so the latest state wins
    right = states.drop(columns=["match_id", "league", "season", "is_home"]).sort_values(["date", "n_matches"], kind="stable")
    merged = pd.merge_asof(left, right, on="date", by="team", allow_exact_matches=False, direction="backward")
    merged["rest_days"] = (merged["date"] - merged["last_date"]).dt.total_seconds() / 86400
    merged = merged.drop(columns=["last_date", "team"])
    return merged.set_index("match_id").drop(columns=["date"]).add_prefix(f"{side}_")


def head_to_head(matches: pd.DataFrame) -> pd.DataFrame:
    """Prior meetings (any venue) up to 5, from the home team's perspective."""
    df = matches.sort_values("date")
    pair = lambda h, a: "|".join(sorted([h, a]))
    hist: dict[str, list[tuple]] = {}
    rows = []
    for r in df.itertuples(index=False):
        key = pair(r.home, r.away)
        prev = [x for x in hist.get(key, []) if x[0] < r.date][-5:]
        if prev:
            gd = [x[3] - x[4] if x[1] == r.home else x[4] - x[3] for x in prev]
            rows.append((r.match_id, len(prev), float(np.mean(gd)), float(np.mean([x[3] + x[4] for x in prev]))))
        else:
            rows.append((r.match_id, 0, np.nan, np.nan))
        if r.status == "final" and not (pd.isna(r.fthg) or pd.isna(r.ftag)):
            hist.setdefault(key, []).append((r.date, r.home, r.away, r.fthg, r.ftag))
    return pd.DataFrame(rows, columns=["match_id", "h2h_n", "h2h_gd", "h2h_goals"]).set_index("match_id")


def build_features(matches: pd.DataFrame, elo_frame: pd.DataFrame | None = None,
                   targets: pd.DataFrame | None = None) -> pd.DataFrame:
    """Feature matrix for every row of ``targets`` (default: all matches)."""
    targets = matches if targets is None else targets
    long = team_long(matches)
    states = team_states(long)
    fh = _asof(targets, states, "home")
    fa = _asof(targets, states, "away")
    feats = fh.join(fa)
    h2h = head_to_head(pd.concat([matches, targets]).drop_duplicates("match_id"))
    feats = feats.join(h2h, how="left")
    # differences (home - away) for the most informative stats
    diffs = {f"diff_{c}_l{w}": feats[f"home_{c}_l{w}"] - feats[f"away_{c}_l{w}"]
             for w in WINDOWS for c in ("gf", "ga", "pts", "sotf", "sota", "xgf", "xga")}
    diffs["diff_rest"] = feats["home_rest_days"] - feats["away_rest_days"]
    diffs["diff_season_ppg"] = feats["home_season_ppg"] - feats["away_season_ppg"]
    feats = pd.concat([feats, pd.DataFrame(diffs, index=feats.index)], axis=1)
    # league scoring environment (trailing, leak-free: uses state before kick-off)
    lg_goals = _league_trailing_goals(matches, targets)
    feats = feats.join(lg_goals)
    if elo_frame is not None:
        feats = feats.join(_elo_asof(targets, elo_frame))
    meta = targets.set_index("match_id")[["date", "league", "home", "away", "neutral"]]
    feats = meta.join(feats)
    feats["neutral"] = feats["neutral"].fillna(False).astype(int)
    return feats


def _league_trailing_goals(matches: pd.DataFrame, targets: pd.DataFrame) -> pd.DataFrame:
    fin = matches[matches["status"] == "final"].dropna(subset=["fthg", "ftag"]).sort_values("date").copy()
    fin["tot"] = fin["fthg"] + fin["ftag"]
    fin["lg_goals_trailing"] = fin.groupby("league")["tot"].transform(lambda s: s.rolling(300, min_periods=30).mean())
    fin["_hw"] = (fin["fthg"] > fin["ftag"]).astype(float)
    fin["lg_home_win_trailing"] = fin.groupby("league")["_hw"].transform(lambda s: s.rolling(300, min_periods=30).mean())
    right = fin[["date", "league", "lg_goals_trailing", "lg_home_win_trailing"]].sort_values("date")
    left = targets[["match_id", "date", "league"]].sort_values("date")
    m = pd.merge_asof(left, right, on="date", by="league", allow_exact_matches=False)
    return m.set_index("match_id")[["lg_goals_trailing", "lg_home_win_trailing"]]


def _elo_asof(targets: pd.DataFrame, elo: pd.DataFrame) -> pd.DataFrame:
    """Latest post-match Elo of each team strictly before the target date."""
    long = pd.concat([
        elo[["date", "home", "elo_home_post"]].rename(columns={"home": "team", "elo_home_post": "elo"}),
        elo[["date", "away", "elo_away_post"]].rename(columns={"away": "team", "elo_away_post": "elo"}),
    ]).sort_values("date")
    out = []
    for side in ("home", "away"):
        left = targets[["match_id", "date", side]].rename(columns={side: "team"}).sort_values("date")
        m = pd.merge_asof(left, long, on="date", by="team", allow_exact_matches=False)
        out.append(m.set_index("match_id")["elo"].rename(f"{side}_elo"))
    res = pd.concat(out, axis=1)
    res["elo_diff"] = res["home_elo"] - res["away_elo"]
    return res


def form_string(long: pd.DataFrame, team: str, before: pd.Timestamp, n: int = 5) -> str:
    g = long[(long["team"] == team) & (long["date"] < before)].tail(n)
    return "".join("W" if r.gf > r.ga else "D" if r.gf == r.ga else "L" for r in g.itertuples())


def standings(matches: pd.DataFrame, league: str, season: str, before: pd.Timestamp) -> pd.DataFrame:
    """League table computed from results (3/1/0 points) before ``before``."""
    df = matches[(matches["league"] == league) & (matches["season"].astype(str) == str(season))
                 & (matches["status"] == "final") & (matches["date"] < before)]
    if df.empty:
        return pd.DataFrame(columns=["team", "P", "W", "D", "L", "GF", "GA", "GD", "Pts"])
    long = team_long(df)
    t = long.groupby("team").agg(P=("gf", "size"), W=("win", "sum"), D=("draw", "sum"), GF=("gf", "sum"),
                                 GA=("ga", "sum"), Pts=("pts", "sum")).reset_index()
    t["L"] = t["P"] - t["W"] - t["D"]
    t["GD"] = t["GF"] - t["GA"]
    t = t.sort_values(["Pts", "GD", "GF"], ascending=False).reset_index(drop=True)
    t.index = t.index + 1
    return t[["team", "P", "W", "D", "L", "GF", "GA", "GD", "Pts"]].astype({c: int for c in ["P", "W", "D", "L", "GF", "GA", "GD", "Pts"]})
