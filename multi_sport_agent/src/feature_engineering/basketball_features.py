"""Pre-match basketball features (leak-free, as-of tip-off).

Possessions are estimated with the standard formula
    POSS = FGA - OREB + TOV + 0.44 * FTA
When turnovers / offensive rebounds are missing (ESPN scoreboards omit
them; summaries include them) the term (TOV - OREB) is replaced by its
league average measured on games that do have it, or – if no such game is
available – by a documented default, and the row is flagged.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

WINDOWS = (5, 10, 15)
DEFAULT_TOV_MINUS_OREB = {"NBA": 3.5, "WNBA": 5.0, "NCAAM": 3.0, "NCAAW": 6.0, "EUROLEAGUE": 2.5}

# Approximate city-centre coordinates of NBA team home cities (for travel distance)
NBA_COORDS = {
    "Atlanta Hawks": (33.75, -84.39), "Boston Celtics": (42.36, -71.06), "Brooklyn Nets": (40.68, -73.98),
    "Charlotte Hornets": (35.23, -80.84), "Chicago Bulls": (41.88, -87.63), "Cleveland Cavaliers": (41.50, -81.69),
    "Dallas Mavericks": (32.78, -96.80), "Denver Nuggets": (39.74, -104.99), "Detroit Pistons": (42.33, -83.05),
    "Golden State Warriors": (37.77, -122.42), "Houston Rockets": (29.76, -95.37), "Indiana Pacers": (39.77, -86.16),
    "LA Clippers": (34.04, -118.27), "Los Angeles Lakers": (34.04, -118.27), "Memphis Grizzlies": (35.15, -90.05),
    "Miami Heat": (25.76, -80.19), "Milwaukee Bucks": (43.04, -87.91), "Minnesota Timberwolves": (44.98, -93.27),
    "New Orleans Pelicans": (29.95, -90.07), "New York Knicks": (40.75, -73.99), "Oklahoma City Thunder": (35.47, -97.52),
    "Orlando Magic": (28.54, -81.38), "Philadelphia 76ers": (39.95, -75.17), "Phoenix Suns": (33.45, -112.07),
    "Portland Trail Blazers": (45.52, -122.68), "Sacramento Kings": (38.58, -121.49), "San Antonio Spurs": (29.42, -98.49),
    "Toronto Raptors": (43.65, -79.38), "Utah Jazz": (40.76, -111.89), "Washington Wizards": (38.90, -77.04),
}


def haversine_km(a, b) -> float:
    if a is None or b is None:
        return np.nan
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def add_possessions(games: pd.DataFrame, league: str, regulation_minutes: int = 48) -> tuple[pd.DataFrame, str]:
    g = games.copy()
    have = g[["home_tov", "home_oreb", "away_tov", "away_oreb"]].notna().all(axis=1)
    if have.sum() >= 30:
        adj = float(pd.concat([g.loc[have, "home_tov"] - g.loc[have, "home_oreb"],
                               g.loc[have, "away_tov"] - g.loc[have, "away_oreb"]]).mean())
        note = f"TOV-OREB measured on {int(have.sum())} games with full box scores (avg {adj:.2f})"
    else:
        adj = DEFAULT_TOV_MINUS_OREB.get(league, 3.5)
        note = f"turnovers/off. rebounds unavailable for most games: TOV-OREB approximated by {adj} (league default)"
    for s in ("home", "away"):
        exact = g[f"{s}_fga"] - g[f"{s}_oreb"] + g[f"{s}_tov"] + 0.44 * g[f"{s}_fta"]
        approx = g[f"{s}_fga"] + 0.44 * g[f"{s}_fta"] + adj
        g[f"{s}_poss"] = exact.where(exact.notna(), approx)
    periods = pd.to_numeric(g["periods"], errors="coerce")
    n_reg = 2 if league == "NCAAM" else 4
    ot = (periods - n_reg).clip(lower=0).fillna(0)
    # pace per regulation game; each OT period is 5 minutes
    g["minutes"] = regulation_minutes + 5 * ot
    g["poss"] = (g["home_poss"] + g["away_poss"]) / 2
    g["pace"] = g["poss"] * regulation_minutes / g["minutes"]
    g["poss_exact"] = have
    return g, note


def team_long(games: pd.DataFrame) -> pd.DataFrame:
    df = games[games["status"] == "final"].dropna(subset=["home_pts", "away_pts"])
    out = []
    for s, o in (("home", "away"), ("away", "home")):
        d = pd.DataFrame({
            "game_id": df["game_id"], "date": df["date"], "league": df["league"], "season": df["season"],
            "team": df[s], "opp": df[o], "is_home": int(s == "home"), "venue_team": df["home"],
            "pf": df[f"{s}_pts"], "pa": df[f"{o}_pts"], "poss": df.get("poss"), "pace": df.get("pace"),
            "minutes": df.get("minutes"),
            "fgm": df[f"{s}_fgm"], "fga": df[f"{s}_fga"], "tpm": df[f"{s}_3pm"], "tpa": df[f"{s}_3pa"],
            "ftm": df[f"{s}_ftm"], "fta": df[f"{s}_fta"], "reb": df[f"{s}_reb"], "ast": df[f"{s}_ast"],
            "tov": df[f"{s}_tov"], "stl": df[f"{s}_stl"], "blk": df[f"{s}_blk"],
            "h1_pf": df[f"{s}_h1"], "h1_pa": df[f"{o}_h1"],
        })
        out.append(d)
    long = pd.concat(out, ignore_index=True)
    num = [c for c in long.columns if c not in ("game_id", "date", "league", "season", "team", "opp", "venue_team")]
    long[num] = long[num].apply(pd.to_numeric, errors="coerce")
    long["margin"] = long["pf"] - long["pa"]
    long["win"] = (long["margin"] > 0).astype(float)
    long["ortg"] = 100 * long["pf"] / long["poss"]
    long["drtg"] = 100 * long["pa"] / long["poss"]
    long["net"] = long["ortg"] - long["drtg"]
    long["fg_pct"] = long["fgm"] / long["fga"]
    long["tp_pct"] = long["tpm"] / long["tpa"]
    long["ft_pct"] = long["ftm"] / long["fta"]
    return long.sort_values(["team", "date"], kind="stable").reset_index(drop=True)


ROLL = ["pf", "pa", "margin", "win", "ortg", "drtg", "net", "pace", "fg_pct", "tp_pct", "ft_pct", "reb", "ast", "tov",
        "stl", "blk", "h1_pf", "h1_pa"]


def team_states(long: pd.DataFrame, league: str) -> pd.DataFrame:
    g = long.groupby("team", sort=False)
    base = long[["team", "date"]].copy()
    rolled = {f"{c}_l{w}": g[c].transform(lambda s, w=w: s.rolling(w, min_periods=max(2, w // 3)).mean())
              for w in WINDOWS for c in ROLL}
    st = pd.concat([base, pd.DataFrame(rolled, index=base.index)], axis=1)
    st["n_games"] = g.cumcount() + 1
    st["season_win_pct"] = long.groupby(["team", "season"])["win"].transform(lambda s: s.expanding().mean())
    st["season_net"] = long.groupby(["team", "season"])["net"].transform(lambda s: s.expanding().mean())
    for c in ("margin", "win"):
        st[f"{c}_venue_l10"] = long.groupby(["team", "is_home"])[c].transform(lambda s: s.rolling(10, min_periods=3).mean())
    st["last_date"] = long["date"]
    st["last_venue"] = long["venue_team"]
    return st


def _asof(targets: pd.DataFrame, states: pd.DataFrame, side: str, league: str) -> pd.DataFrame:
    left = pd.DataFrame({"game_id": targets["game_id"], "date": targets["date"], "team": targets[side],
                         "game_venue": targets["home"]}).sort_values("date")
    right = states.sort_values(["date", "n_games"], kind="stable")
    m = pd.merge_asof(left, right, on="date", by="team", allow_exact_matches=False, direction="backward")
    m["rest_days"] = (m["date"] - m["last_date"]).dt.total_seconds() / 86400
    m["b2b"] = (m["rest_days"] < 1.6).astype(float).where(m["rest_days"].notna())
    if league == "NBA":
        m["travel_km"] = [haversine_km(NBA_COORDS.get(a), NBA_COORDS.get(b)) if isinstance(a, str) else np.nan
                          for a, b in zip(m["last_venue"], m["game_venue"])]
    else:
        m["travel_km"] = np.nan
    # games played in the previous 7 days (schedule density)
    by_team = {t: np.sort(g["date"].dt.tz_convert(None).to_numpy()) for t, g in states.groupby("team")}
    week = np.timedelta64(7, "D")
    empty = np.array([], dtype="datetime64[ns]")
    m["games_7d"] = [int(np.searchsorted(by_team.get(t, empty), d64, "left") - np.searchsorted(by_team.get(t, empty), d64 - week, "left"))
                     for t, d64 in zip(m["team"], m["date"].dt.tz_convert(None).to_numpy())]
    m = m.drop(columns=["last_date", "last_venue", "team", "game_venue", "date"])
    return m.set_index("game_id").add_prefix(f"{side}_")


def build_features(games: pd.DataFrame, league: str, elo_frame: pd.DataFrame | None = None,
                   targets: pd.DataFrame | None = None) -> pd.DataFrame:
    targets = games if targets is None else targets
    long = team_long(games)
    st = team_states(long, league)
    fh, fa = _asof(targets, st, "home", league), _asof(targets, st, "away", league)
    feats = fh.join(fa)
    diffs = {f"diff_{c}_l{w}": feats[f"home_{c}_l{w}"] - feats[f"away_{c}_l{w}"]
             for w in WINDOWS for c in ("net", "ortg", "drtg", "pace", "margin", "win")}
    diffs["diff_rest"] = feats["home_rest_days"] - feats["away_rest_days"]
    diffs["sum_pace_l10"] = feats["home_pace_l10"] + feats["away_pace_l10"]
    diffs["sum_pf_l10"] = feats["home_pf_l10"] + feats["away_pf_l10"]
    diffs["sum_pa_l10"] = feats["home_pa_l10"] + feats["away_pa_l10"]
    feats = pd.concat([feats, pd.DataFrame(diffs, index=feats.index)], axis=1)
    feats = feats.join(_h2h(games, targets))
    feats = feats.join(_league_trailing(games, targets))
    if elo_frame is not None:
        feats = feats.join(_elo_asof(targets, elo_frame))
    meta = targets.set_index("game_id")[["date", "league", "home", "away", "neutral"]]
    feats = meta.join(feats)
    feats["neutral"] = feats["neutral"].fillna(False).astype(int)
    return feats


def _h2h(games: pd.DataFrame, targets: pd.DataFrame) -> pd.DataFrame:
    fin = games[games["status"] == "final"].dropna(subset=["home_pts"]).sort_values("date")
    hist: dict[str, list] = {}
    for r in fin.itertuples(index=False):
        hist.setdefault("|".join(sorted([r.home, r.away])), []).append((r.date, r.home, r.home_pts - r.away_pts))
    rows = []
    for r in targets.itertuples(index=False):
        prev = [x for x in hist.get("|".join(sorted([r.home, r.away])), []) if x[0] < r.date and (r.date - x[0]).days < 400][-4:]
        if prev:
            rows.append((r.game_id, len(prev), float(np.mean([m if h == r.home else -m for _, h, m in prev]))))
        else:
            rows.append((r.game_id, 0, np.nan))
    return pd.DataFrame(rows, columns=["game_id", "h2h_n", "h2h_margin"]).set_index("game_id")


def _league_trailing(games: pd.DataFrame, targets: pd.DataFrame) -> pd.DataFrame:
    fin = games[games["status"] == "final"].dropna(subset=["home_pts", "away_pts"]).sort_values("date").copy()
    fin["tot"] = fin["home_pts"] + fin["away_pts"]
    fin["mar"] = fin["home_pts"] - fin["away_pts"]
    fin["lg_total_trailing"] = fin["tot"].rolling(300, min_periods=30).mean()
    fin["lg_home_margin_trailing"] = fin["mar"].rolling(300, min_periods=30).mean()
    fin["lg_h1_total_trailing"] = (fin["home_h1"] + fin["away_h1"]).rolling(300, min_periods=30).mean()
    r = fin[["date", "lg_total_trailing", "lg_home_margin_trailing", "lg_h1_total_trailing"]]
    l = targets[["game_id", "date"]].sort_values("date")
    return pd.merge_asof(l, r, on="date", allow_exact_matches=False).set_index("game_id").drop(columns="date")


def _elo_asof(targets: pd.DataFrame, elo: pd.DataFrame) -> pd.DataFrame:
    long = pd.concat([
        elo[["date", "home", "elo_home_post"]].rename(columns={"home": "team", "elo_home_post": "elo"}),
        elo[["date", "away", "elo_away_post"]].rename(columns={"away": "team", "elo_away_post": "elo"}),
    ]).sort_values("date")
    out = []
    for side in ("home", "away"):
        l = targets[["game_id", "date", side]].rename(columns={side: "team"}).sort_values("date")
        m = pd.merge_asof(l, long, on="date", by="team", allow_exact_matches=False)
        out.append(m.set_index("game_id")["elo"].rename(f"{side}_elo"))
    res = pd.concat(out, axis=1)
    res["elo_diff"] = res["home_elo"] - res["away_elo"]
    return res
