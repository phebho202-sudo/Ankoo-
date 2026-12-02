"""Per-match research dossiers with provenance.

Every statistic is stored as {value, source, retrieved_at, url} so the
report can show where each number came from and how fresh it is. Data that
cannot be obtained is listed under ``limitations`` – it is never filled in.
"""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src.feature_engineering import basketball_features as BF
from src.feature_engineering import football_features as FF


def _prov(df: pd.DataFrame) -> dict:
    """Provenance of a slice of a dataset: its sources, most recent retrieval and URLs."""
    if df is None or df.empty:
        return {"source": None, "retrieved_at": None, "urls": []}
    src = sorted(set(df["source"].dropna().astype(str)))
    ret = pd.to_datetime(df["retrieved_at"], utc=True, errors="coerce").max()
    urls = sorted(set(df["source_url"].dropna().astype(str)))[:3]
    return {"source": ", ".join(src), "retrieved_at": ret.isoformat() if pd.notna(ret) else None, "urls": urls}


def _stat(value, prov: dict, note: str | None = None) -> dict:
    if isinstance(value, (np.floating, float)):
        value = None if np.isnan(value) else round(float(value), 3)
    elif isinstance(value, np.integer):
        value = int(value)
    return {"value": value, **{k: prov.get(k) for k in ("source", "retrieved_at")}, "url": (prov.get("urls") or [None])[0],
            **({"note": note} if note else {})}


def freshness_hours(retrieved_at: str | None) -> float | None:
    if not retrieved_at:
        return None
    return (datetime.now(timezone.utc) - pd.Timestamp(retrieved_at)).total_seconds() / 3600


# ----------------------------------------------------------------------------
# football
# ----------------------------------------------------------------------------
def football_dossier(history: pd.DataFrame, fixture: pd.Series, extra: dict | None = None) -> dict:
    extra = extra or {}
    kick = pd.Timestamp(fixture["date"])
    hist = history[history["date"] < kick]
    long = FF.team_long(hist)
    doss: dict = {"teams": {}, "head_to_head": [], "standings": {}, "limitations": [], "provenance_note":
                  "values derived from the listed source datasets; retrieved_at is the newest download used"}
    for side in ("home", "away"):
        team = fixture[side]
        tl = long[long["team"] == team]
        rows_used = hist[(hist["home"] == team) | (hist["away"] == team)]
        prov = _prov(rows_used.tail(15))
        t: dict = {"name": team, "matches_in_data": int(len(tl))}
        for w in (5, 10, 15):
            g = tl.tail(w)
            if g.empty:
                continue
            t[f"last_{w}"] = {
                "record": _stat(f"{int(g['win'].sum())}W-{int(g['draw'].sum())}D-{int(len(g) - g['win'].sum() - g['draw'].sum())}L", prov),
                "goals_for_pg": _stat(g["gf"].mean(), prov), "goals_against_pg": _stat(g["ga"].mean(), prov),
                "xg_for_pg": _stat(g["xgf"].mean(), prov, None if g["xgf"].notna().any() else "no xG in source for these matches"),
                "xg_against_pg": _stat(g["xga"].mean(), prov),
                "shots_pg": _stat(g["sf"].mean(), prov), "shots_on_target_pg": _stat(g["sotf"].mean(), prov),
                "shots_against_pg": _stat(g["sa"].mean(), prov),
                "possession_pct": _stat(g["poss"].mean(), prov, None if g["poss"].notna().any() else "possession not in source"),
                "clean_sheets": _stat(int(g["cs"].sum()), prov), "btts_rate": _stat(g["btts"].mean(), prov),
                "over25_rate": _stat(g["o25"].mean(), prov),
                "first_half_goals_for_pg": _stat(g["gf_1h"].mean(), prov), "first_half_goals_against_pg": _stat(g["ga_1h"].mean(), prov),
                "second_half_goals_for_pg": _stat((g["gf"] - g["gf_1h"]).mean(), prov),
                "points_pg": _stat(g["pts"].mean(), prov),
            }
        venue = tl[tl["is_home"] == (1 if side == "home" else 0)].tail(10)
        if not venue.empty:
            t["venue_last_10"] = {
                "label": "home games" if side == "home" else "away games",
                "record": _stat(f"{int(venue['win'].sum())}W-{int(venue['draw'].sum())}D-{int(len(venue) - venue['win'].sum() - venue['draw'].sum())}L", prov),
                "goals_for_pg": _stat(venue["gf"].mean(), prov), "goals_against_pg": _stat(venue["ga"].mean(), prov),
            }
        if not tl.empty:
            last = tl["date"].max()
            t["rest_days"] = _stat((kick - last).total_seconds() / 86400, prov)
            t["matches_last_14_days"] = _stat(int(((kick - tl["date"]) <= pd.Timedelta(days=14)).sum()), prov)
            t["form_last_5"] = _stat(FF.form_string(long, team, kick, 5), prov)
        doss["teams"][side] = t
    # head to head
    h2h = hist[((hist["home"] == fixture["home"]) & (hist["away"] == fixture["away"])) |
               ((hist["home"] == fixture["away"]) & (hist["away"] == fixture["home"]))]
    h2h = h2h[h2h["status"] == "final"].tail(6)
    p = _prov(h2h)
    doss["head_to_head"] = [{"date": str(r.date.date()), "home": r.home, "away": r.away,
                             "score": f"{int(r.fthg)}-{int(r.ftag)}", "source": p["source"]} for r in h2h.itertuples()]
    # standings (computed from results)
    lg, season = str(fixture.get("league")), str(fixture.get("season") or "")
    if not season:
        same = hist[hist["league"].astype(str) == lg]
        season = str(same["season"].iloc[-1]) if not same.empty else ""
    table = FF.standings(hist, lg, season, kick) if season else pd.DataFrame()
    if not table.empty:
        n = len(table)
        for side in ("home", "away"):
            row = table[table["team"] == fixture[side]]
            if not row.empty:
                pos = int(row.index[0])
                doss["standings"][side] = {
                    "position": pos, "points": int(row["Pts"].iloc[0]), "played": int(row["P"].iloc[0]),
                    "gd": int(row["GD"].iloc[0]), "points_from_top": int(table["Pts"].iloc[0] - row["Pts"].iloc[0]),
                    "points_above_relegation_zone": int(row["Pts"].iloc[0] - table["Pts"].iloc[min(n - 1, n - 4)]) if n >= 10 else None,
                    "source": "computed from results (" + (_prov(hist)["source"] or "") + ")",
                }
        doss["standings_table"] = table.reset_index().rename(columns={"index": "pos"}).to_dict(orient="records")
    # items that need sources beyond the free datasets
    doss["lineups"] = extra.get("lineups")
    doss["formations"] = extra.get("formations")
    doss["injuries"] = extra.get("injuries")
    doss["weather"] = extra.get("weather")
    doss["limitations"] += extra.get("limitations", [])
    if not extra.get("injuries"):
        doss["limitations"].append("injuries/suspensions: not available (configure API_FOOTBALL_KEY for injury data)")
    if not extra.get("lineups"):
        doss["limitations"].append("probable lineups/formations: not yet published or no lineup source configured")
    if not extra.get("weather"):
        doss["limitations"].append("weather/pitch: not retrieved (needs venue city + Open-Meteo access)")
    doss["limitations"].append("managerial changes and motivation: no structured source – use standings context above")
    doss["injury_uncertainty"] = 0.25 if extra.get("injuries") is not None and extra.get("lineups") else (0.4 if extra.get("injuries") is not None else 0.6)
    return doss


def football_quality(dossier: dict, outputs: list, prices: dict, xg_expected: dict | None) -> dict:
    comp = {}
    n = [dossier["teams"].get(s, {}).get("matches_in_data", 0) for s in ("home", "away")]
    comp["history_depth"] = float(np.clip(min(n) / 30, 0, 1))
    if xg_expected and "real_xg_share_home" in xg_expected:
        share = (xg_expected["real_xg_share_home"] + xg_expected["real_xg_share_away"]) / 2
        comp["shot_quality_data"] = float(0.6 + 0.4 * share)
    else:
        comp["shot_quality_data"] = 0.0
    avail = [o for o in outputs if o.get("available") and o.get("model") != "monte_carlo"]
    comp["models_available"] = float(len(avail) / max(len([o for o in outputs if o.get("model") != "monte_carlo"]), 1))
    comp["market_reference"] = 1.0 if prices else 0.0
    comp["team_news"] = 1 - dossier.get("injury_uncertainty", 0.6)
    ages = [freshness_hours(v.get("last_5", {}).get("goals_for_pg", {}).get("retrieved_at")) for v in dossier["teams"].values()]
    ages = [a for a in ages if a is not None]
    comp["freshness"] = float(np.clip(1 - (max(ages) - 24) / 72, 0, 1)) if ages else 0.0
    w = {"history_depth": 0.25, "shot_quality_data": 0.15, "models_available": 0.2, "market_reference": 0.1,
         "team_news": 0.15, "freshness": 0.15}
    return {"score": round(sum(comp[k] * w[k] for k in w), 3), "components": comp, "weights": w}


# ----------------------------------------------------------------------------
# basketball
# ----------------------------------------------------------------------------
def basketball_dossier(history: pd.DataFrame, fixture: pd.Series, league: str, injuries: pd.DataFrame | None,
                       injury_prov: dict | None, ratings: dict | None = None) -> dict:
    tip = pd.Timestamp(fixture["date"])
    hist = history[history["date"] < tip]
    long = BF.team_long(hist)
    doss: dict = {"teams": {}, "head_to_head": [], "limitations": [], "injuries": {}}
    for side in ("home", "away"):
        team = fixture[side]
        tl = long[long["team"] == team]
        prov = _prov(hist[(hist["home"] == team) | (hist["away"] == team)].tail(15))
        t: dict = {"name": team, "games_in_data": int(len(tl))}
        for w in (5, 10, 15):
            g = tl.tail(w)
            if g.empty:
                continue
            t[f"last_{w}"] = {
                "record": _stat(f"{int(g['win'].sum())}-{int(len(g) - g['win'].sum())}", prov),
                "points_for_pg": _stat(g["pf"].mean(), prov), "points_against_pg": _stat(g["pa"].mean(), prov),
                "offensive_rating": _stat(g["ortg"].mean(), prov, "points per 100 estimated possessions"),
                "defensive_rating": _stat(g["drtg"].mean(), prov), "net_rating": _stat(g["net"].mean(), prov),
                "pace": _stat(g["pace"].mean(), prov), "fg_pct": _stat(g["fg_pct"].mean(), prov),
                "three_pt_pct": _stat(g["tp_pct"].mean(), prov), "ft_pct": _stat(g["ft_pct"].mean(), prov),
                "rebounds_pg": _stat(g["reb"].mean(), prov), "assists_pg": _stat(g["ast"].mean(), prov),
                "turnovers_pg": _stat(g["tov"].mean(), prov, None if g["tov"].notna().any() else "not in scoreboard data"),
                "steals_pg": _stat(g["stl"].mean(), prov), "blocks_pg": _stat(g["blk"].mean(), prov),
            }
        season = tl[tl["season"] == tl["season"].iloc[-1]] if not tl.empty else tl
        for lab, flag in (("home", 1), ("away", 0)):
            s = season[season["is_home"] == flag]
            if not s.empty:
                t[f"season_{lab}_record"] = _stat(f"{int(s['win'].sum())}-{int(len(s) - s['win'].sum())}", prov)
        if not tl.empty:
            last = tl.iloc[-1]
            rest = (tip - last["date"]).total_seconds() / 86400
            t["rest_days"] = _stat(rest, prov)
            t["back_to_back"] = _stat(bool(rest < 1.6), prov)
            t["games_last_7_days"] = _stat(int(((tip - tl["date"]) <= pd.Timedelta(days=7)).sum()), prov)
            if league == "NBA":
                km = BF.haversine_km(BF.NBA_COORDS.get(last["venue_team"]), BF.NBA_COORDS.get(fixture["home"]))
                t["travel_km_since_last_game"] = _stat(km, {"source": "computed from schedule + city coordinates"})
        opp = fixture["away" if side == "home" else "home"]
        if ratings and opp in ratings and not tl.empty:
            # recent results against opponents rated similarly to tonight's opponent
            ref = ratings[opp]
            recent = tl[tl["date"] >= tip - pd.Timedelta(days=365)]
            mask = np.array([o in ratings and abs(ratings[o] - ref) <= 3.0 for o in recent["opp"]], dtype=bool)
            sim = recent.loc[mask]
            t["vs_similar_opponents"] = {
                "definition": f"last 365 days vs teams with adjusted net rating within ±3 of {opp} ({ref:+.1f})",
                "games": _stat(int(len(sim)), prov), "record": _stat(f"{int(sim['win'].sum())}-{int(len(sim) - sim['win'].sum())}", prov),
                "avg_margin": _stat(sim["margin"].mean() if len(sim) else np.nan, prov),
            }
        doss["teams"][side] = t
        if injuries is not None and injury_prov:
            ti = injuries[injuries["team"] == team]
            doss["injuries"][side] = {"source": injury_prov.get("source"), "retrieved_at": injury_prov.get("retrieved_at"),
                                      "players": ti[["player", "status", "type", "detail", "return_date", "comment"]].to_dict(orient="records")}
    h2h = hist[((hist["home"] == fixture["home"]) & (hist["away"] == fixture["away"])) |
               ((hist["home"] == fixture["away"]) & (hist["away"] == fixture["home"]))]
    h2h = h2h[h2h["status"] == "final"].tail(6)
    doss["head_to_head"] = [{"date": str(r.date.date()), "home": r.home, "away": r.away,
                             "score": f"{int(r.home_pts)}-{int(r.away_pts)}"} for r in h2h.itertuples()]
    if injuries is None:
        doss["limitations"].append("injury report unavailable for this league – availability not verified")
        doss["injury_uncertainty"] = 0.8
    else:
        n_q = sum(sum(1 for p in v["players"] if str(p.get("status", "")).lower() in ("questionable", "day-to-day", "doubtful"))
                  for v in doss["injuries"].values())
        doss["injury_uncertainty"] = float(np.clip(0.15 + 0.1 * n_q, 0, 0.8))
    doss["limitations"].append("starting lineups: ESPN publishes starters only once a game begins; probable starters inferred from recent starts")
    return doss


def basketball_quality(dossier: dict, outputs: list, prices: dict, poss_exact_share: float) -> dict:
    comp = {}
    n = [dossier["teams"].get(s, {}).get("games_in_data", 0) for s in ("home", "away")]
    comp["history_depth"] = float(np.clip(min(n) / 25, 0, 1))
    comp["box_score_detail"] = float(0.6 + 0.4 * poss_exact_share)
    avail = [o for o in outputs if o.get("available") and o.get("model") != "monte_carlo"]
    comp["models_available"] = float(len(avail) / max(len([o for o in outputs if o.get("model") != "monte_carlo"]), 1))
    comp["injury_report"] = 1 - dossier.get("injury_uncertainty", 0.8)
    comp["market_reference"] = 1.0 if prices else 0.0
    w = {"history_depth": 0.3, "box_score_detail": 0.1, "models_available": 0.25, "injury_report": 0.25, "market_reference": 0.1}
    return {"score": round(sum(comp[k] * w[k] for k in w), 3), "components": comp, "weights": w}
