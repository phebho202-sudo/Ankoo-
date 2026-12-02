"""Collector for https://www.football-data.co.uk (free CSV downloads).

Provides results, half-time scores, shots, shots on target, corners, cards,
expected goals (from 2026/27 for some divisions) and pre-match + closing
odds from several bookmakers. The site permits downloading the CSVs for
personal analysis; please respect it by keeping the request delay and cache.
"""
from __future__ import annotations

import io
import logging
from datetime import date, datetime

import numpy as np
import pandas as pd

from src.data_collection.http_client import HttpClient, SourceUnavailable, get_client
from src.data_collection.schema import FOOTBALL_COLUMNS, conform

log = logging.getLogger(__name__)

BASE = "https://www.football-data.co.uk"
SOURCE = "football-data.co.uk"


def season_start_year(d: date | datetime) -> int:
    """European seasons start in July/August."""
    return d.year if d.month >= 7 else d.year - 1


def season_code(start_year: int) -> str:
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def recent_season_codes(n: int, today: date | None = None) -> list[str]:
    today = today or date.today()
    cur = season_start_year(today)
    return [season_code(y) for y in range(cur - n + 1, cur + 1)]


def _first(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    """First available non-null column among ``cols`` (row-wise)."""
    out = pd.Series(np.nan, index=df.index, dtype="float64")
    for c in cols:
        if c in df.columns:
            out = out.fillna(pd.to_numeric(df[c], errors="coerce"))
    return out


def parse_csv(text: str, league_code: str, season: str, url: str, retrieved_at: str) -> pd.DataFrame:
    raw = pd.read_csv(io.StringIO(text), on_bad_lines="skip", encoding_errors="replace")
    raw.columns = [c.strip().lstrip("﻿") for c in raw.columns]
    if "HomeTeam" not in raw.columns:
        # "new" leagues layout (Home/Away/HG/AG)
        raw = raw.rename(columns={"Home": "HomeTeam", "Away": "AwayTeam", "HG": "FTHG", "AG": "FTAG"})
    raw = raw.dropna(subset=["HomeTeam", "AwayTeam"])
    if raw.empty:
        return conform(pd.DataFrame(), FOOTBALL_COLUMNS)

    dt = pd.to_datetime(raw["Date"], dayfirst=True, errors="coerce")
    if "Time" in raw.columns:
        t = pd.to_datetime(raw["Time"].fillna("15:00"), format="%H:%M", errors="coerce")
        dt = dt + pd.to_timedelta(t.dt.hour.fillna(15), unit="h") + pd.to_timedelta(t.dt.minute.fillna(0), unit="m")
    # football-data times are UK local time; we keep them tz-aware as Europe/London -> UTC
    dt = dt.dt.tz_localize("Europe/London", ambiguous="NaT", nonexistent="shift_forward").dt.tz_convert("UTC")

    df = pd.DataFrame({
        "league": league_code,
        "season": season,
        "date": dt,
        "home": raw["HomeTeam"].astype(str).str.strip(),
        "away": raw["AwayTeam"].astype(str).str.strip(),
        "neutral": False,
        "fthg": _first(raw, ["FTHG"]),
        "ftag": _first(raw, ["FTAG"]),
        "hthg": _first(raw, ["HTHG"]),
        "htag": _first(raw, ["HTAG"]),
        "hs": _first(raw, ["HS"]),
        "as_": _first(raw, ["AS"]),
        "hst": _first(raw, ["HST"]),
        "ast": _first(raw, ["AST"]),
        "hxg": _first(raw, ["HxG"]),
        "axg": _first(raw, ["AxG"]),
        "hc": _first(raw, ["HC"]),
        "ac": _first(raw, ["AC"]),
        "hr": _first(raw, ["HR"]),
        "ar": _first(raw, ["AR"]),
        # Pre-match prices: market average preferred, Bet365 / Pinnacle as fallback
        "odds_h": _first(raw, ["AvgH", "BbAvH", "B365H", "PSH"]),
        "odds_d": _first(raw, ["AvgD", "BbAvD", "B365D", "PSD"]),
        "odds_a": _first(raw, ["AvgA", "BbAvA", "B365A", "PSA"]),
        "close_h": _first(raw, ["AvgCH", "PSCH", "B365CH"]),
        "close_d": _first(raw, ["AvgCD", "PSCD", "B365CD"]),
        "close_a": _first(raw, ["AvgCA", "PSCA", "B365CA"]),
        "odds_o25": _first(raw, ["Avg>2.5", "BbAv>2.5", "B365>2.5"]),
        "odds_u25": _first(raw, ["Avg<2.5", "BbAv<2.5", "B365<2.5"]),
        "close_o25": _first(raw, ["AvgC>2.5", "B365C>2.5", "PC>2.5"]),
        "close_u25": _first(raw, ["AvgC<2.5", "B365C<2.5", "PC<2.5"]),
        "ah_line": _first(raw, ["AHh", "BbAHh"]),
        "odds_ahh": _first(raw, ["AvgAHH", "BbAvAHH", "B365AHH"]),
        "odds_aha": _first(raw, ["AvgAHA", "BbAvAHA", "B365AHA"]),
        "source": SOURCE,
        "source_url": url,
        "retrieved_at": retrieved_at,
    })
    df["status"] = np.where(df["fthg"].notna() & df["ftag"].notna(), "final", "scheduled")
    df["match_id"] = make_match_ids(df)
    return conform(df, FOOTBALL_COLUMNS)


def make_match_ids(df: pd.DataFrame) -> pd.Series:
    """Stable id shared by fixtures and results: fd-<league>-<yyyymmdd>-<home>-<away>."""
    return ("fd-" + df["league"].astype(str) + "-" + df["date"].dt.strftime("%Y%m%d") + "-"
            + df["home"].str.replace(r"\W+", "", regex=True) + "-" + df["away"].str.replace(r"\W+", "", regex=True))


def fetch_season(league_code: str, fd_code: str, season: str, client: HttpClient | None = None,
                 current: bool = False) -> pd.DataFrame:
    client = client or get_client()
    url = f"{BASE}/mmz4281/{season}/{fd_code}.csv"
    res = client.get(url, SOURCE, ttl_hours=12 if current else None)
    if not res.content.strip():
        raise SourceUnavailable(f"empty file {url}")
    return parse_csv(res.text(), league_code, season, res.url, res.retrieved_at.isoformat())


def fetch_league_history(league_code: str, fd_code: str, n_seasons: int, client: HttpClient | None = None,
                         today: date | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Return (matches, limitations) for the last ``n_seasons`` seasons."""
    seasons = recent_season_codes(n_seasons, today)
    frames, problems = [], []
    for s in seasons:
        try:
            frames.append(fetch_season(league_code, fd_code, s, client, current=(s == seasons[-1])))
        except SourceUnavailable as exc:
            problems.append(f"{SOURCE} {fd_code} {s}: {exc}")
            log.warning("football-data season unavailable: %s", exc)
    if not frames:
        return conform(pd.DataFrame(), FOOTBALL_COLUMNS), problems
    df = pd.concat(frames, ignore_index=True)
    df = df.dropna(subset=["date"]).drop_duplicates("match_id").sort_values("date").reset_index(drop=True)
    return df, problems


def fetch_fixtures(client: HttpClient | None = None) -> tuple[pd.DataFrame, dict]:
    """Upcoming fixtures (with current prices) for all covered divisions."""
    client = client or get_client()
    url = f"{BASE}/fixtures.csv"
    res = client.get(url, SOURCE, ttl_hours=3)
    raw_text = res.text()
    raw = pd.read_csv(io.StringIO(raw_text), on_bad_lines="skip")
    raw.columns = [c.strip().lstrip("﻿") for c in raw.columns]
    frames = []
    for div, grp in raw.groupby("Div"):
        buf = io.StringIO()
        grp.to_csv(buf, index=False)
        frames.append(parse_csv(buf.getvalue(), str(div), "", res.url, res.retrieved_at.isoformat()))
    df = pd.concat(frames, ignore_index=True) if frames else conform(pd.DataFrame(), FOOTBALL_COLUMNS)
    df["status"] = "scheduled"
    return df, res.provenance
