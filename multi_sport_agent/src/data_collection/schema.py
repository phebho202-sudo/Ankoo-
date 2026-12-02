"""Canonical column layouts shared by all collectors.

Collectors convert every source into these layouts so that models never
depend on a specific provider. Missing values are NaN – never invented.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FOOTBALL_COLUMNS = [
    "match_id", "league", "season", "date", "home", "away", "neutral", "status",
    "fthg", "ftag", "hthg", "htag",
    "hs", "as_", "hst", "ast", "hxg", "axg", "hposs", "aposs", "hc", "ac", "hr", "ar",
    # pre-match (opening) prices and closing prices, decimal odds
    "odds_h", "odds_d", "odds_a", "close_h", "close_d", "close_a",
    "odds_o25", "odds_u25", "close_o25", "close_u25",
    "ah_line", "odds_ahh", "odds_aha",
    "venue", "espn_id", "source", "source_url", "retrieved_at",
]

BASKETBALL_COLUMNS = [
    "game_id", "league", "season", "date", "home", "away", "home_id", "away_id", "neutral", "status",
    "home_pts", "away_pts", "periods",
    "home_q1", "home_q2", "home_q3", "home_q4", "away_q1", "away_q2", "away_q3", "away_q4",
    "home_h1", "away_h1",
    "home_fga", "home_fgm", "home_fta", "home_ftm", "home_3pa", "home_3pm", "home_reb", "home_ast",
    "away_fga", "away_fgm", "away_fta", "away_ftm", "away_3pa", "away_3pm", "away_reb", "away_ast",
    "home_tov", "away_tov", "home_oreb", "away_oreb", "home_stl", "away_stl", "home_blk", "away_blk",
    "spread_line", "total_line", "ml_home", "ml_away",
    "venue", "venue_city", "source", "source_url", "retrieved_at",
]


def empty_frame(columns: list[str]) -> pd.DataFrame:
    return pd.DataFrame({c: pd.Series(dtype="object") for c in columns})


def conform(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Add any missing canonical columns as NaN and order them."""
    for c in columns:
        if c not in df.columns:
            df[c] = np.nan
    extra = [c for c in df.columns if c not in columns]
    out = df[columns + extra].copy()
    out["date"] = pd.to_datetime(out["date"], utc=True, errors="coerce")
    return out
