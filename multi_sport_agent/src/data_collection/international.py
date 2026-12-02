"""International football results.

History: the open dataset by Mart Jürisoo (github.com/martj42/international_results,
CC0 licence) – every senior men's international since 1872, updated regularly.
Upcoming international fixtures are discovered from ESPN's scoreboards
(qualifiers, Nations League, friendlies, tournaments).
"""
from __future__ import annotations

import difflib
import io
import logging
from datetime import date

import numpy as np
import pandas as pd

import config
from src.data_collection import espn
from src.data_collection.http_client import HttpClient, SourceUnavailable, get_client
from src.data_collection.schema import FOOTBALL_COLUMNS, conform

log = logging.getLogger(__name__)

URL = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
SOURCE = "martj42/international_results (GitHub, CC0)"

# ESPN name -> dataset name for the handful of teams whose names differ
NAME_ALIASES = {
    "USA": "United States", "United States": "United States", "Korea Republic": "South Korea",
    "South Korea": "South Korea", "Korea DPR": "North Korea", "IR Iran": "Iran", "Türkiye": "Turkey",
    "Turkiye": "Turkey", "Czechia": "Czech Republic", "China PR": "China", "Côte d'Ivoire": "Ivory Coast",
    "Cote d'Ivoire": "Ivory Coast", "Cape Verde Islands": "Cape Verde", "Republic of Ireland": "Republic of Ireland",
    "Bosnia-Herzegovina": "Bosnia and Herzegovina", "North Macedonia": "North Macedonia",
}


def fetch_history(min_year: int = 2010, client: HttpClient | None = None) -> tuple[pd.DataFrame, list[str]]:
    client = client or get_client()
    try:
        res = client.get(URL, SOURCE, ttl_hours=24)
    except SourceUnavailable as exc:
        return conform(pd.DataFrame(), FOOTBALL_COLUMNS), [str(exc)]
    raw = pd.read_csv(io.StringIO(res.text()))
    raw["date"] = pd.to_datetime(raw["date"], errors="coerce", utc=True)
    raw = raw[raw["date"].dt.year >= min_year]
    df = pd.DataFrame({
        "league": "INTL",
        "season": raw["date"].dt.year.astype(str),
        "date": raw["date"] + pd.Timedelta(hours=18),  # dataset has dates only
        "home": raw["home_team"], "away": raw["away_team"],
        "neutral": raw["neutral"].astype(str).str.upper().eq("TRUE"),
        "fthg": pd.to_numeric(raw["home_score"], errors="coerce"),
        "ftag": pd.to_numeric(raw["away_score"], errors="coerce"),
        "tournament": raw["tournament"],
        "source": SOURCE, "source_url": res.url, "retrieved_at": res.retrieved_at.isoformat(),
    })
    df["status"] = np.where(df["fthg"].notna(), "final", "scheduled")
    df["match_id"] = ("intl-" + df["date"].dt.strftime("%Y%m%d") + "-" + df["home"].str.replace(r"\W+", "", regex=True)
                      + "-" + df["away"].str.replace(r"\W+", "", regex=True))
    df = conform(df, FOOTBALL_COLUMNS)
    return df.drop_duplicates("match_id").sort_values("date").reset_index(drop=True), []


def normalise_name(name: str, known: set[str]) -> tuple[str, str | None]:
    """Map an ESPN team name onto the dataset's naming. Returns (name, note)."""
    if name in known:
        return name, None
    if name in NAME_ALIASES and NAME_ALIASES[name] in known:
        return NAME_ALIASES[name], None
    match = difflib.get_close_matches(name, list(known), n=1, cutoff=0.85)
    if match:
        return match[0], f"team name '{name}' fuzzy-matched to '{match[0]}'"
    return name, f"team '{name}' not found in international history"


def fetch_upcoming(day: date, client: HttpClient | None = None) -> tuple[pd.DataFrame, list[str]]:
    frames, problems = [], []
    for slug in config.INTERNATIONAL_ESPN_SLUGS:
        try:
            df, _ = espn.fetch_soccer_day(slug, "INTL", day, client)
            if not df.empty:
                df["competition"] = slug
                frames.append(df)
        except SourceUnavailable as exc:
            problems.append(f"ESPN {slug}: {exc}")
    if not frames:
        return conform(pd.DataFrame(), FOOTBALL_COLUMNS), problems
    return pd.concat(frames, ignore_index=True).drop_duplicates("match_id"), problems
