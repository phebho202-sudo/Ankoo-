"""Collector for ESPN's public site API (site.api.espn.com).

This is an *undocumented* public JSON API used by espn.com. It needs no key,
but it is not an official, contracted API: endpoints can change without
notice and ESPN's terms restrict commercial reuse. It is used here for
personal research only, with caching and a request delay. Every row keeps
its source URL and retrieval time.

Coverage used by this project:
* soccer scoreboards (results, shots, shots on target, possession, corners,
  goal timings -> half-time score), lineups/formations in match summaries
* basketball scoreboards (scores, quarter line scores, team box totals),
  game summaries (full team + player box scores, injuries), league injuries
* upcoming fixtures and, when ESPN shows them, bookmaker lines (DraftKings)
"""
from __future__ import annotations

import logging
import re
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd

from src.data_collection.http_client import HttpClient, SourceUnavailable, get_client, utcnow
from src.data_collection.schema import BASKETBALL_COLUMNS, FOOTBALL_COLUMNS, conform

log = logging.getLogger(__name__)

BASE = "https://site.api.espn.com/apis/site/v2/sports"
SOURCE = "ESPN public API"


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def american_to_decimal(ml) -> float:
    try:
        ml = float(ml)
    except (TypeError, ValueError):
        return np.nan
    if ml == 0 or np.isnan(ml):
        return np.nan
    return 1 + (ml / 100.0 if ml > 0 else 100.0 / abs(ml))


def _ttl_for_period(start: date, end: date) -> float | None:
    """Completed periods older than 3 days are immutable -> cache forever."""
    if end < date.today() - timedelta(days=3):
        return None
    if start > date.today():
        return 2.0
    return 2.0


def _months(start: date, end: date) -> list[tuple[int, int]]:
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def _stat_map(stats: list[dict]) -> dict[str, str]:
    return {s.get("name"): s.get("displayValue") for s in stats or []}


def _num(v) -> float:
    try:
        return float(str(v).replace("%", ""))
    except (TypeError, ValueError):
        return np.nan


def _odds_block(comp: dict) -> dict:
    odds = (comp.get("odds") or [None])[0] or {}
    return odds if isinstance(odds, dict) else {}


def fetch_scoreboard(path: str, dates: str, client: HttpClient | None = None, groups: str | None = None,
                     ttl_hours: float | None = 2.0) -> tuple[list[dict], dict]:
    """``path`` like 'soccer/eng.1' or 'basketball/nba'; ``dates`` YYYYMMDD or YYYYMM."""
    client = client or get_client()
    params = {"dates": dates, "limit": 1000}
    if groups:
        params["groups"] = groups
    res = client.get(f"{BASE}/{path}/scoreboard", SOURCE, params=params, ttl_hours=ttl_hours)
    data = res.json()
    if "events" not in data:
        raise SourceUnavailable(f"ESPN scoreboard {path} {dates}: {data.get('message', 'no events key')}")
    return data["events"], res.provenance


# ----------------------------------------------------------------------------
# soccer
# ----------------------------------------------------------------------------
_MIN_RE = re.compile(r"(\d+)'")


def _goal_half(display: str) -> int | None:
    if not display:
        return None
    if display.startswith("45'+"):
        return 1
    m = _MIN_RE.match(display)
    if not m:
        return None
    return 1 if int(m.group(1)) <= 45 else 2


def parse_soccer_event(ev: dict, league_code: str, prov: dict) -> dict | None:
    comp = (ev.get("competitions") or [None])[0]
    if not comp:
        return None
    teams = {c["homeAway"]: c for c in comp.get("competitors", [])}
    if "home" not in teams or "away" not in teams:
        return None
    h, a = teams["home"], teams["away"]
    st = ev.get("status", {}).get("type", {})
    completed = bool(st.get("completed"))
    hs, as_ = _stat_map(h.get("statistics")), _stat_map(a.get("statistics"))
    row = {
        "match_id": f"espn-{ev['id']}",
        "espn_id": str(ev["id"]),
        "league": league_code,
        "season": str((ev.get("season") or {}).get("year", "")),
        "date": ev.get("date"),
        "home": h["team"].get("displayName"),
        "away": a["team"].get("displayName"),
        "neutral": bool(comp.get("neutralSite", False)),
        "status": "final" if completed else ("postponed" if st.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED") else "scheduled"),
        "fthg": _num(h.get("score")) if completed else np.nan,
        "ftag": _num(a.get("score")) if completed else np.nan,
        "hs": _num(hs.get("totalShots")), "as_": _num(as_.get("totalShots")),
        "hst": _num(hs.get("shotsOnTarget")), "ast": _num(as_.get("shotsOnTarget")),
        "hposs": _num(hs.get("possessionPct")), "aposs": _num(as_.get("possessionPct")),
        "hc": _num(hs.get("wonCorners")), "ac": _num(as_.get("wonCorners")),
        "venue": (comp.get("venue") or {}).get("fullName"),
        "venue_city": ((comp.get("venue") or {}).get("address") or {}).get("city"),
        "espn_slug": ((ev.get("league") or {}).get("slug")) or None,
        "source": SOURCE, "source_url": prov["url"], "retrieved_at": prov["retrieved_at"],
    }
    # Half-time score from goal events (only when ESPN lists them)
    if completed:
        details = comp.get("details") or []
        goals = [d for d in details if d.get("scoringPlay") and not d.get("shootout")]
        if goals or (row["fthg"] == 0 and row["ftag"] == 0):
            hid = str(h["team"].get("id"))
            ht = {"h": 0, "a": 0}
            ok = True
            for g in goals:
                half = _goal_half((g.get("clock") or {}).get("displayValue", ""))
                if half is None:
                    ok = False
                    break
                if half == 1:
                    ht["h" if str((g.get("team") or {}).get("id")) == hid else "a"] += 1
            # consistency check: goal events must add up to the final score
            n_h = sum(1 for g in goals if str((g.get("team") or {}).get("id")) == hid)
            if ok and n_h == row["fthg"] and len(goals) - n_h == row["ftag"]:
                row["hthg"], row["htag"] = ht["h"], ht["a"]
    odds = _odds_block(comp)
    if odds and not completed:
        row["odds_h"] = american_to_decimal((odds.get("homeTeamOdds") or {}).get("moneyLine"))
        row["odds_a"] = american_to_decimal((odds.get("awayTeamOdds") or {}).get("moneyLine"))
        row["odds_d"] = american_to_decimal((odds.get("drawOdds") or {}).get("moneyLine"))
    return row


def fetch_soccer_range(slug: str, league_code: str, start: date, end: date,
                       client: HttpClient | None = None) -> tuple[pd.DataFrame, list[str]]:
    rows, problems = [], []
    for (y, m) in _months(start, end):
        m_start, m_end = date(y, m, 1), (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
        try:
            events, prov = fetch_scoreboard(f"soccer/{slug}", f"{y}{m:02d}", client,
                                            ttl_hours=_ttl_for_period(m_start, m_end))
        except SourceUnavailable as exc:
            problems.append(str(exc))
            continue
        for ev in events:
            r = parse_soccer_event(ev, league_code, prov)
            if r:
                rows.append(r)
    df = conform(pd.DataFrame(rows), FOOTBALL_COLUMNS) if rows else conform(pd.DataFrame(), FOOTBALL_COLUMNS)
    if not df.empty:
        df = df.drop_duplicates("match_id").sort_values("date").reset_index(drop=True)
    return df, problems


def fetch_soccer_day(slug: str, league_code: str, day: date, client: HttpClient | None = None) -> tuple[pd.DataFrame, dict]:
    events, prov = fetch_scoreboard(f"soccer/{slug}", day.strftime("%Y%m%d"), client, ttl_hours=1.0)
    rows = [r for r in (parse_soccer_event(ev, league_code, prov) for ev in events) if r]
    return conform(pd.DataFrame(rows), FOOTBALL_COLUMNS), prov


def fetch_soccer_summary(slug: str, event_id: str, client: HttpClient | None = None) -> tuple[dict, dict]:
    """Lineups / formation / team stats for one match (lineups appear ~1h before kick-off)."""
    client = client or get_client()
    res = client.get(f"{BASE}/soccer/{slug}/summary", SOURCE, params={"event": event_id}, ttl_hours=1.0)
    data = res.json()
    out: dict = {"lineups": {}, "formation": {}}
    for r in data.get("rosters", []) or []:
        side = r.get("homeAway")
        out["formation"][side] = r.get("formation")
        starters = [p.get("athlete", {}).get("displayName") for p in r.get("roster", []) if p.get("starter")]
        out["lineups"][side] = starters
    return out, res.provenance


# ----------------------------------------------------------------------------
# basketball
# ----------------------------------------------------------------------------
_BASKETBALL_STAT_KEYS = {
    "fieldGoalsAttempted": "fga", "fieldGoalsMade": "fgm", "freeThrowsAttempted": "fta",
    "freeThrowsMade": "ftm", "threePointFieldGoalsAttempted": "3pa", "threePointFieldGoalsMade": "3pm",
    "rebounds": "reb", "assists": "ast",
}


def _parse_spread(details: str, home_abbr: str, away_abbr: str) -> float:
    """ESPN 'details' like 'BOS -5.5' -> home spread (negative = home favoured)."""
    if not details:
        return np.nan
    if details.strip().upper() in ("EVEN", "PK", "PICK"):
        return 0.0
    m = re.match(r"([A-Z0-9&.\-]+)\s+([+-]?\d+(?:\.\d+)?)", details.strip())
    if not m:
        return np.nan
    abbr, val = m.group(1), float(m.group(2))
    if abbr == home_abbr:
        return val
    if abbr == away_abbr:
        return -val
    return np.nan


def parse_basketball_event(ev: dict, league_code: str, season_label: str, prov: dict) -> dict | None:
    comp = (ev.get("competitions") or [None])[0]
    if not comp:
        return None
    teams = {c["homeAway"]: c for c in comp.get("competitors", [])}
    if "home" not in teams or "away" not in teams:
        return None
    h, a = teams["home"], teams["away"]
    st = ev.get("status", {}).get("type", {})
    completed = bool(st.get("completed"))
    row = {
        "game_id": f"espn-{ev['id']}", "league": league_code, "season": season_label, "date": ev.get("date"),
        "home": h["team"].get("displayName"), "away": a["team"].get("displayName"),
        "home_id": str(h["team"].get("id")), "away_id": str(a["team"].get("id")),
        "neutral": bool(comp.get("neutralSite", False)),
        "status": "final" if completed else ("postponed" if st.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED") else "scheduled"),
        "home_pts": _num(h.get("score")) if completed else np.nan,
        "away_pts": _num(a.get("score")) if completed else np.nan,
        "venue": (comp.get("venue") or {}).get("fullName"),
        "venue_city": ((comp.get("venue") or {}).get("address") or {}).get("city"),
        "season_type": (ev.get("season") or {}).get("type"),
        "source": SOURCE, "source_url": prov["url"], "retrieved_at": prov["retrieved_at"],
    }
    if completed:
        hl = [_num(x.get("value")) for x in h.get("linescores", []) or []]
        al = [_num(x.get("value")) for x in a.get("linescores", []) or []]
        row["periods"] = len(hl)
        for i in range(4):
            row[f"home_q{i + 1}"] = hl[i] if i < len(hl) else np.nan
            row[f"away_q{i + 1}"] = al[i] if i < len(al) else np.nan
        if len(hl) >= 2:
            # NCAA men play halves (2 periods); others play quarters
            n_first = 1 if league_code == "NCAAM" else 2
            row["home_h1"] = float(np.nansum(hl[:n_first]))
            row["away_h1"] = float(np.nansum(al[:n_first]))
        for side, c in (("home", h), ("away", a)):
            sm = {s.get("name"): s.get("displayValue") for s in c.get("statistics", []) or []}
            for k, short in _BASKETBALL_STAT_KEYS.items():
                row[f"{side}_{short}"] = _num(sm.get(k))
    odds = _odds_block(comp)
    if odds:
        row["total_line"] = _num(odds.get("overUnder"))
        row["spread_line"] = _parse_spread(odds.get("details", ""), h["team"].get("abbreviation", ""),
                                           a["team"].get("abbreviation", ""))
        row["ml_home"] = american_to_decimal((odds.get("homeTeamOdds") or {}).get("moneyLine"))
        row["ml_away"] = american_to_decimal((odds.get("awayTeamOdds") or {}).get("moneyLine"))
    return row


def basketball_season_label(d: date, start_month: int) -> str:
    """'2026-27' style label for seasons spanning years; '2026' for WNBA."""
    if start_month <= 6:
        return str(d.year)
    y = d.year if d.month >= start_month - 1 else d.year - 1
    return f"{y}-{(y + 1) % 100:02d}"


def fetch_basketball_range(path: str, league_code: str, start: date, end: date, start_month: int,
                           groups: str | None = None, client: HttpClient | None = None) -> tuple[pd.DataFrame, list[str]]:
    rows, problems = [], []
    for (y, m) in _months(start, end):
        m_start, m_end = date(y, m, 1), (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
        try:
            events, prov = fetch_scoreboard(path, f"{y}{m:02d}", client, groups=groups,
                                            ttl_hours=_ttl_for_period(m_start, m_end))
        except SourceUnavailable as exc:
            problems.append(str(exc))
            continue
        if groups and len(events) >= 1000:
            # Too many games for one monthly call (NCAA) -> go day by day
            events = []
            d = m_start
            while d <= min(m_end, end):
                try:
                    evs, prov = fetch_scoreboard(path, d.strftime("%Y%m%d"), client, groups=groups,
                                                 ttl_hours=_ttl_for_period(d, d))
                    events.extend(evs)
                except SourceUnavailable as exc:
                    problems.append(str(exc))
                d += timedelta(days=1)
        for ev in events:
            ev_date = pd.to_datetime(ev.get("date"), utc=True).date()
            r = parse_basketball_event(ev, league_code, basketball_season_label(ev_date, start_month), prov)
            if r:
                rows.append(r)
    df = conform(pd.DataFrame(rows), BASKETBALL_COLUMNS) if rows else conform(pd.DataFrame(), BASKETBALL_COLUMNS)
    if not df.empty:
        # keep regular season (2) and post-season (3); drop pre-season (1) and all-star (4) games
        if "season_type" in df.columns:
            st = pd.to_numeric(df["season_type"], errors="coerce")
            df = df[st.isna() | st.isin([2, 3])]
        df = df.drop_duplicates("game_id").sort_values("date").reset_index(drop=True)
    return df, problems


def fetch_basketball_day(path: str, league_code: str, day: date, start_month: int, groups: str | None = None,
                         client: HttpClient | None = None) -> tuple[pd.DataFrame, dict]:
    events, prov = fetch_scoreboard(path, day.strftime("%Y%m%d"), client, groups=groups, ttl_hours=1.0)
    rows = [r for r in (parse_basketball_event(ev, league_code, basketball_season_label(day, start_month), prov)
                        for ev in events) if r]
    return conform(pd.DataFrame(rows), BASKETBALL_COLUMNS), prov


def _split_made_att(v: str) -> tuple[float, float]:
    try:
        m, a = str(v).split("-")
        return float(m), float(a)
    except ValueError:
        return np.nan, np.nan


def fetch_basketball_summary(path: str, event_id: str, client: HttpClient | None = None,
                             completed: bool = True) -> tuple[dict, dict]:
    """Full box score: team totals (incl. turnovers/off. rebounds) and player lines."""
    client = client or get_client()
    res = client.get(f"{BASE}/{path}/summary", SOURCE, params={"event": event_id},
                     ttl_hours=None if completed else 1.0)
    data = res.json()
    out: dict = {"teams": {}, "players": [], "injuries": []}
    header_comp = ((data.get("header") or {}).get("competitions") or [{}])[0]
    side_by_team = {str(c.get("team", {}).get("id")): c.get("homeAway") for c in header_comp.get("competitors", [])}
    for t in (data.get("boxscore") or {}).get("teams", []) or []:
        tid = str(t.get("team", {}).get("id"))
        sm = {s.get("name"): s.get("displayValue") for s in t.get("statistics", [])}
        out["teams"][side_by_team.get(tid, tid)] = {
            "team": t.get("team", {}).get("displayName"), "team_id": tid,
            "tov": _num(sm.get("totalTurnovers", sm.get("turnovers"))),
            "oreb": _num(sm.get("offensiveRebounds")), "stl": _num(sm.get("steals")), "blk": _num(sm.get("blocks")),
        }
    for p in (data.get("boxscore") or {}).get("players", []) or []:
        tid = str(p.get("team", {}).get("id"))
        team_name = p.get("team", {}).get("displayName")
        for block in p.get("statistics", []) or []:
            names = block.get("names") or block.get("labels") or []
            for ath in block.get("athletes", []) or []:
                stats = dict(zip(names, ath.get("stats") or []))
                a = ath.get("athlete", {})
                rec = {
                    "event_id": event_id, "team": team_name, "team_id": tid,
                    "side": side_by_team.get(tid), "player": a.get("displayName"), "player_id": str(a.get("id")),
                    "starter": bool(ath.get("starter")), "dnp": bool(ath.get("didNotPlay")),
                    "min": _num(stats.get("MIN")), "pts": _num(stats.get("PTS")),
                    "reb": _num(stats.get("REB")), "ast": _num(stats.get("AST")),
                    "stl": _num(stats.get("STL")), "blk": _num(stats.get("BLK")), "tov": _num(stats.get("TO")),
                }
                rec["fgm"], rec["fga"] = _split_made_att(stats.get("FG"))
                rec["3pm"], rec["3pa"] = _split_made_att(stats.get("3PT"))
                rec["ftm"], rec["fta"] = _split_made_att(stats.get("FT"))
                if rec["dnp"] and np.isnan(rec["min"]):
                    rec["min"] = 0.0
                out["players"].append(rec)
    for team_inj in data.get("injuries", []) or []:
        for inj in team_inj.get("injuries", []) or []:
            out["injuries"].append(_parse_injury(inj, team_inj.get("team", {}).get("displayName")))
    return out, res.provenance


def _parse_injury(inj: dict, team: str | None) -> dict:
    a = inj.get("athlete") or {}
    det = inj.get("details") or {}
    return {
        "team": team or (a.get("team") or {}).get("displayName"),
        "player": a.get("displayName"),
        "player_id": str(a.get("id")) if a.get("id") else None,
        "status": inj.get("status"),
        "type": det.get("type"),
        "detail": det.get("detail"),
        "return_date": det.get("returnDate"),
        "comment": inj.get("shortComment"),
        "reported": inj.get("date"),
    }


def fetch_basketball_injuries(path: str, client: HttpClient | None = None) -> tuple[pd.DataFrame, dict]:
    """League-wide injury report (NBA/WNBA). Short TTL: availability changes fast."""
    client = client or get_client()
    res = client.get(f"{BASE}/{path}/injuries", SOURCE, ttl_hours=1.0)
    data = res.json()
    rows = []
    for team in data.get("injuries", []) or []:
        for inj in team.get("injuries", []) or []:
            r = _parse_injury(inj, team.get("displayName"))
            # league-level payload nests the athlete id in links; recover it
            if not r["player_id"] or r["player_id"] == "None":
                href = ((inj.get("athlete") or {}).get("links") or [{}])[0].get("href", "")
                m = re.search(r"/id/(\d+)", href)
                r["player_id"] = m.group(1) if m else None
            rows.append(r)
    df = pd.DataFrame(rows, columns=["team", "player", "player_id", "status", "type", "detail", "return_date",
                                     "comment", "reported"])
    df["source"] = SOURCE
    df["retrieved_at"] = res.retrieved_at.isoformat()
    return df, res.provenance


def today_utc() -> date:
    return datetime.now(timezone.utc).date()


__all__ = [
    "fetch_soccer_range", "fetch_soccer_day", "fetch_soccer_summary", "fetch_basketball_range",
    "fetch_basketball_day", "fetch_basketball_summary", "fetch_basketball_injuries", "american_to_decimal",
    "basketball_season_label", "today_utc", "utcnow",
]
