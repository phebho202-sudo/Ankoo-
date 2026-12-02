"""High-level data access: one place that knows which source serves which
competition, merges sources and records every limitation encountered."""
from __future__ import annotations

import difflib
import logging
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

import config
from src.data_collection import espn, football_data_uk, international
from src.data_collection.http_client import HttpClient, SourceUnavailable, get_client
from src.data_collection.optional_apis import EuroLeague
from src.data_collection.schema import BASKETBALL_COLUMNS, FOOTBALL_COLUMNS, conform
from src.data_validation.validators import validate_basketball, validate_football

log = logging.getLogger(__name__)


@dataclass
class DataBundle:
    data: pd.DataFrame
    limitations: list[str] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)


# ----------------------------------------------------------------------------
# Team-name matching between providers
# ----------------------------------------------------------------------------
_FD_ALIASES = {
    # ESPN / common long name -> football-data.co.uk short name
    "manchester united": "Man United", "manchester city": "Man City", "newcastle united": "Newcastle",
    "nottingham forest": "Nott'm Forest", "wolverhampton wanderers": "Wolves", "tottenham hotspur": "Tottenham",
    "west ham united": "West Ham", "brighton & hove albion": "Brighton", "leeds united": "Leeds",
    "sheffield united": "Sheffield United", "sheffield wednesday": "Sheffield Weds", "afc bournemouth": "Bournemouth",
    "queens park rangers": "QPR", "west bromwich albion": "West Brom", "athletic club": "Ath Bilbao",
    "atletico madrid": "Ath Madrid", "atlético madrid": "Ath Madrid", "real betis": "Betis", "celta vigo": "Celta",
    "rayo vallecano": "Vallecano", "real sociedad": "Sociedad", "espanyol": "Espanol", "deportivo alavés": "Alaves",
    "alavés": "Alaves", "bayern munich": "Bayern Munich", "borussia dortmund": "Dortmund",
    "borussia mönchengladbach": "M'gladbach", "bayer leverkusen": "Leverkusen", "eintracht frankfurt": "Ein Frankfurt",
    "vfb stuttgart": "Stuttgart", "1. fc köln": "FC Koln", "fc cologne": "FC Koln", "mainz": "Mainz",
    "inter milan": "Inter", "internazionale": "Inter", "ac milan": "Milan", "as roma": "Roma",
    "paris saint-germain": "Paris SG", "olympique marseille": "Marseille", "olympique lyonnais": "Lyon",
    "as monaco": "Monaco", "sporting cp": "Sp Lisbon", "fc porto": "Porto", "sl benfica": "Benfica",
    "psv eindhoven": "PSV Eindhoven", "ajax amsterdam": "Ajax", "az alkmaar": "AZ Alkmaar", "feyenoord rotterdam": "Feyenoord",
}


def _clean(n: str) -> str:
    n = n.lower().strip()
    n = re.sub(r"\b(fc|cf|afc|sc|ac|ssc|club|de|1\.)\b", " ", n)
    return re.sub(r"\s+", " ", n).strip()


def match_team_name(name: str, known: set[str] | list[str]) -> tuple[str | None, str | None]:
    """Map ``name`` to one of ``known``. Returns (match, note). Never guesses
    below a similarity floor – returns (None, note) instead."""
    known = set(known)
    if name in known:
        return name, None
    alias = _FD_ALIASES.get(name.lower())
    if alias and alias in known:
        return alias, None
    cleaned = {_clean(k): k for k in known}
    c = _clean(name)
    if c in cleaned:
        return cleaned[c], None
    # token containment ("Brentford FC" ~ "Brentford")
    for ck, orig in cleaned.items():
        if ck and (ck in c.split() or c in ck.split()):
            return orig, f"name '{name}' matched to '{orig}' by token"
    m = difflib.get_close_matches(c, list(cleaned), n=1, cutoff=0.8)
    if m:
        return cleaned[m[0]], f"name '{name}' fuzzy-matched to '{cleaned[m[0]]}'"
    return None, f"team '{name}' could not be matched to historical data"


# ----------------------------------------------------------------------------
# Football
# ----------------------------------------------------------------------------
def _save_snapshot(df: pd.DataFrame, path) -> None:
    try:
        df.to_csv(path, index=False)
    except Exception as exc:  # pragma: no cover
        log.warning("snapshot write failed: %s", exc)


def load_football_history(league_code: str, n_seasons: int | None = None, client: HttpClient | None = None,
                          today: date | None = None) -> DataBundle:
    lg = config.FOOTBALL_LEAGUES[league_code]
    n_seasons = n_seasons or config.FOOTBALL_HISTORY_SEASONS
    today = today or date.today()
    client = client or get_client()
    lim: list[str] = []
    if lg.source == "football-data":
        df, lim = football_data_uk.fetch_league_history(league_code, lg.fd_code, n_seasons, client, today)
        for feeder in lg.feeder_fd_codes:
            fdf, flim = football_data_uk.fetch_league_history(feeder, feeder, n_seasons, client, today)
            lim += flim
            if not fdf.empty:
                df = pd.concat([df, fdf], ignore_index=True)
    elif lg.source == "international":
        df, lim = international.fetch_history(min_year=today.year - max(n_seasons * 2, 8), client=client)
    elif lg.is_cup:
        # cross-league pool so cup opponents from different countries are comparable
        start = today - timedelta(days=365 * min(n_seasons, 2) + 30)
        frames = []
        for slug in config.EUROPEAN_POOL_ESPN_SLUGS:
            d, p = espn.fetch_soccer_range(slug, slug, start, today, client)
            lim += p
            frames.append(d)
        df = pd.concat(frames, ignore_index=True) if frames else conform(pd.DataFrame(), FOOTBALL_COLUMNS)
        df = df.drop_duplicates("match_id")
        df["competition"] = df["league"]
        lim.append("Cup model is trained on a pooled ESPN dataset (major European leagues + UEFA competitions);"
                   " cross-league strength relies on the relatively few European fixtures.")
    else:
        start = today - timedelta(days=365 * n_seasons)
        df, lim = espn.fetch_soccer_range(lg.espn_slug, league_code, start, today, client)
    if not df.empty:
        df, rep = validate_football(df, f"{league_code} history")
        lim += rep.messages()
        df = df.sort_values("date").reset_index(drop=True)
        _save_snapshot(df, config.FOOTBALL_DATA_DIR / f"{league_code}_history.csv")
    src = sorted(set(df["source"].dropna())) if not df.empty else []
    return DataBundle(df, lim, [{"source": s} for s in src])


_FD_DIV_TO_LEAGUE = {lg.fd_code: code for code, lg in config.FOOTBALL_LEAGUES.items() if lg.fd_code}


def get_football_fixtures(day: date, league_codes: list[str], histories: dict[str, pd.DataFrame] | None = None,
                          client: HttpClient | None = None) -> DataBundle:
    """Fixtures on ``day`` (UTC) for the requested competitions."""
    client = client or get_client()
    frames, lim, sources = [], [], []
    fd_leagues = [c for c in league_codes if config.FOOTBALL_LEAGUES[c].source == "football-data"]
    fd_found: set[str] = set()
    if fd_leagues:
        try:
            fx, prov = football_data_uk.fetch_fixtures(client)
            sources.append(prov)
            fx["league"] = fx["league"].map(_FD_DIV_TO_LEAGUE)
            fx = fx[fx["league"].isin(fd_leagues) & (fx["date"].dt.date == day)].copy()
            fx["match_id"] = football_data_uk.make_match_ids(fx)  # same id the results file will produce
            fd_found = set(fx["league"])
            frames.append(fx)
        except SourceUnavailable as exc:
            lim.append(f"football-data fixtures unavailable: {exc}")
    for code in league_codes:
        lg = config.FOOTBALL_LEAGUES[code]
        try:
            if lg.source == "international":
                df, p = international.fetch_upcoming(day, client)
                lim += p
                known = set(histories[code]["home"]).union(histories[code]["away"]) if histories and code in histories else set()
                if known and not df.empty:
                    for col in ("home", "away"):
                        mapped = [international.normalise_name(n, known) for n in df[col]]
                        df[col] = [m[0] for m in mapped]
                        lim += [m[1] for m in mapped if m[1]]
                frames.append(df)
            elif lg.source == "espn" or (lg.source == "football-data" and code not in fd_found):
                df, prov = espn.fetch_soccer_day(lg.espn_slug, code, day, client)
                sources.append(prov)
                if lg.source == "football-data" and not df.empty:
                    # ESPN names -> football-data names so the history lines up
                    known = set(histories[code]["home"]) if histories and code in histories else set()
                    if known:
                        for col in ("home", "away"):
                            res = [match_team_name(n, known) for n in df[col]]
                            lim += [r[1] for r in res if r[1]]
                            df[col] = [r[0] if r[0] else n for r, n in zip(res, df[col])]
                    df["match_id"] = football_data_uk.make_match_ids(df)  # settle against the football-data results file
                    lim.append(f"{code}: fixtures for {day} taken from ESPN (not in football-data fixtures list)")
                frames.append(df)
        except SourceUnavailable as exc:
            lim.append(f"{code} fixtures unavailable: {exc}")
    df = pd.concat([f for f in frames if not f.empty], ignore_index=True) if any(not f.empty for f in frames) \
        else conform(pd.DataFrame(), FOOTBALL_COLUMNS)
    if not df.empty:
        df = df[df["date"].dt.date == day]
        # de-duplicate same game from two sources (keep football-data: it has odds)
        df["_key"] = df["league"].astype(str) + df["home"].astype(str) + df["away"].astype(str)
        df = df.sort_values("source", key=lambda s: s.ne(football_data_uk.SOURCE)).drop_duplicates("_key").drop(columns="_key")
    return DataBundle(df.reset_index(drop=True), lim, sources)


# ----------------------------------------------------------------------------
# Basketball
# ----------------------------------------------------------------------------
def _basketball_history_start(lg: config.BasketballLeague, n_seasons: int, today: date) -> date:
    if lg.season_start_month <= 6:  # WNBA: calendar-year seasons
        return date(today.year - n_seasons + 1 if today.month >= lg.season_start_month else today.year - n_seasons,
                    lg.season_start_month, 1)
    cur_start_year = today.year if today.month >= lg.season_start_month - 1 else today.year - 1
    return date(cur_start_year - n_seasons + 1, lg.season_start_month - 1 if lg.season_start_month > 1 else 1, 1)


def load_basketball_history(league_code: str, n_seasons: int | None = None, client: HttpClient | None = None,
                            today: date | None = None) -> DataBundle:
    lg = config.BASKETBALL_LEAGUES[league_code]
    n_seasons = n_seasons or config.BASKETBALL_HISTORY_SEASONS
    today = today or date.today()
    client = client or get_client()
    if lg.source == "euroleague":
        el = EuroLeague(client)
        cur = today.year if today.month >= 9 else today.year - 1
        frames, lim = [], []
        for y in range(cur - n_seasons + 1, cur + 1):
            d, p = el.season_games(y)
            frames.append(d)
            lim += p
        df = pd.concat(frames, ignore_index=True) if frames else conform(pd.DataFrame(), BASKETBALL_COLUMNS)
    else:
        start = _basketball_history_start(lg, n_seasons, today)
        df, lim = espn.fetch_basketball_range(lg.espn_path, league_code, start, today + timedelta(days=1),
                                              lg.season_start_month, lg.espn_groups, client)
    if not df.empty:
        df, rep = validate_basketball(df, f"{league_code} history")
        lim += rep.messages()
        df = df.sort_values("date").reset_index(drop=True)
        _save_snapshot(df, config.BASKETBALL_DATA_DIR / f"{league_code}_history.csv")
    return DataBundle(df, lim, [{"source": s} for s in sorted(set(df["source"].dropna()))] if not df.empty else [])


def get_basketball_fixtures(day: date, league_code: str, history: pd.DataFrame | None = None,
                            client: HttpClient | None = None) -> DataBundle:
    lg = config.BASKETBALL_LEAGUES[league_code]
    client = client or get_client()
    if lg.source == "euroleague":
        if history is None or history.empty:
            return DataBundle(conform(pd.DataFrame(), BASKETBALL_COLUMNS), ["EuroLeague schedule unavailable"])
        fx = history[(history["date"].dt.date == day)]
        return DataBundle(fx.reset_index(drop=True), [], [{"source": EuroLeague.SOURCE}])
    try:
        df, prov = espn.fetch_basketball_day(lg.espn_path, league_code, day, lg.season_start_month, lg.espn_groups, client)
        return DataBundle(df, [], [prov])
    except SourceUnavailable as exc:
        return DataBundle(conform(pd.DataFrame(), BASKETBALL_COLUMNS), [f"{league_code} fixtures unavailable: {exc}"])


def enrich_basketball_box_scores(df: pd.DataFrame, league_code: str, max_games: int = 400,
                                 client: HttpClient | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Add turnovers / offensive rebounds / steals / blocks from per-game
    summaries (needed for exact possession counts). Costs one request per
    game, so it is limited to the most recent ``max_games`` finals; summaries
    of completed games are cached permanently."""
    lg = config.BASKETBALL_LEAGUES[league_code]
    if lg.source != "espn":
        return df, ["box-score enrichment only implemented for ESPN leagues"]
    df = df.copy()
    lim = []
    finals = df[(df["status"] == "final") & df["home_tov"].isna()].tail(max_games)
    for idx, row in finals.iterrows():
        try:
            s, _ = espn.fetch_basketball_summary(lg.espn_path, row["game_id"].replace("espn-", ""), client)
        except SourceUnavailable as exc:
            lim.append(str(exc))
            continue
        for side in ("home", "away"):
            t = s["teams"].get(side) or {}
            for k in ("tov", "oreb", "stl", "blk"):
                df.at[idx, f"{side}_{k}"] = t.get(k, np.nan)
    return df, lim
