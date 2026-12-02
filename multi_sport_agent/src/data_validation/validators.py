"""Data validation: schema, value sanity, duplicates and completeness.

Invalid rows are removed (and counted) – never repaired with guessed values.
The returned report is attached to the data bundle's limitations so users see
what was dropped and which fields are sparse.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class ValidationReport:
    dataset: str
    rows_in: int = 0
    rows_out: int = 0
    dropped: dict = field(default_factory=dict)
    completeness: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)

    def messages(self) -> list[str]:
        out = [f"{self.dataset}: dropped {n} rows ({why})" for why, n in self.dropped.items() if n]
        return out + [f"{self.dataset}: {w}" for w in self.warnings]


def _drop(df: pd.DataFrame, mask: pd.Series, why: str, rep: ValidationReport) -> pd.DataFrame:
    n = int(mask.sum())
    if n:
        rep.dropped[why] = rep.dropped.get(why, 0) + n
    return df[~mask]


def validate_football(df: pd.DataFrame, name: str = "football") -> tuple[pd.DataFrame, ValidationReport]:
    rep = ValidationReport(name, rows_in=len(df))
    if df.empty:
        rep.warnings.append("no rows")
        return df, rep
    df = _drop(df, df["date"].isna(), "missing date", rep)
    df = _drop(df, df["home"].isna() | df["away"].isna() | (df["home"] == df["away"]), "missing/identical teams", rep)
    final = df["status"] == "final"
    bad_score = final & ((df["fthg"] < 0) | (df["ftag"] < 0) | (df["fthg"] > 20) | (df["ftag"] > 20)
                         | (df["fthg"] % 1 != 0) | (df["ftag"] % 1 != 0))
    df = _drop(df, bad_score, "impossible score", rep)
    ht_bad = df["hthg"].notna() & df["fthg"].notna() & ((df["hthg"] > df["fthg"]) | (df["htag"] > df["ftag"]))
    if ht_bad.any():  # inconsistent half-time: discard the HT value only
        rep.warnings.append(f"{int(ht_bad.sum())} half-time scores exceeded full-time and were blanked")
        df = df.copy()
        df.loc[ht_bad, ["hthg", "htag"]] = np.nan
    sot_bad = df["hst"].notna() & df["hs"].notna() & (df["hst"] > df["hs"])
    if sot_bad.any():
        rep.warnings.append(f"{int(sot_bad.sum())} rows with shots on target > shots: shot data blanked")
        df = df.copy()
        df.loc[sot_bad, ["hs", "as_", "hst", "ast"]] = np.nan
    for c in ("odds_h", "odds_d", "odds_a", "close_h", "close_d", "close_a", "odds_o25", "odds_u25"):
        bad = df[c].notna() & ((df[c] <= 1.0) | (df[c] > 1000))
        if bad.any():
            df = df.copy()
            df.loc[bad, c] = np.nan
            rep.warnings.append(f"{int(bad.sum())} invalid prices in {c} blanked")
    dup = df.duplicated(["league", "home", "away", "date"], keep="last")
    df = _drop(df, dup, "duplicate fixture", rep)
    fin = df[df["status"] == "final"]
    for c in ("hthg", "hs", "hst", "hxg", "hposs", "odds_h", "close_h"):
        if len(fin):
            rep.completeness[c] = round(float(fin[c].notna().mean()), 3)
    rep.rows_out = len(df)
    return df, rep


def validate_basketball(df: pd.DataFrame, name: str = "basketball") -> tuple[pd.DataFrame, ValidationReport]:
    rep = ValidationReport(name, rows_in=len(df))
    if df.empty:
        rep.warnings.append("no rows")
        return df, rep
    df = _drop(df, df["date"].isna(), "missing date", rep)
    df = _drop(df, df["home"].isna() | df["away"].isna() | (df["home"] == df["away"]), "missing/identical teams", rep)
    final = df["status"] == "final"
    bad = final & ((df["home_pts"] < 20) | (df["away_pts"] < 20) | (df["home_pts"] > 250) | (df["away_pts"] > 250)
                   | (df["home_pts"] == df["away_pts"]))
    df = _drop(df, bad, "impossible final score", rep)
    q = [f"home_q{i}" for i in range(1, 5)]
    qsum = df[q].sum(axis=1, min_count=4)
    reg = pd.to_numeric(df["periods"], errors="coerce") == 4
    qbad = reg & qsum.notna() & (qsum != df["home_pts"])
    if qbad.any():
        rep.warnings.append(f"{int(qbad.sum())} games whose quarter scores do not add up: quarter data blanked")
        df = df.copy()
        df.loc[qbad, q + [f"away_q{i}" for i in range(1, 5)] + ["home_h1", "away_h1"]] = np.nan
    fg_bad = df["home_fgm"].notna() & (df["home_fgm"] > df["home_fga"])
    if fg_bad.any():
        df = df.copy()
        df.loc[fg_bad, ["home_fgm", "home_fga", "away_fgm", "away_fga"]] = np.nan
        rep.warnings.append(f"{int(fg_bad.sum())} games with FGM > FGA: shooting data blanked")
    df = _drop(df, df.duplicated(["home", "away", "date"], keep="last"), "duplicate game", rep)
    fin = df[df["status"] == "final"]
    for c in ("home_q1", "home_h1", "home_fga", "home_tov", "spread_line"):
        if len(fin):
            rep.completeness[c] = round(float(fin[c].notna().mean()), 3)
    rep.rows_out = len(df)
    return df, rep
