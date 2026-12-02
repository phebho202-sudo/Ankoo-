"""Critical: pre-match features must not depend on the match's own result or
any later result."""
import numpy as np
import pandas as pd

from src.feature_engineering import basketball_features as BF
from src.feature_engineering import football_features as FF
from src.football.elo import FootballElo


def test_football_features_ignore_own_and_future_results(football_league):
    df, *_ = football_league
    idx = len(df) * 2 // 3
    target = df.iloc[[idx]]
    cut = target["date"].iloc[0]
    f1 = FF.build_features(df, FootballElo().compute(df), target)
    tampered = df.copy()
    future = tampered["date"] >= cut
    tampered.loc[future, ["fthg", "ftag", "hthg", "htag"]] = [9.0, 0.0, 5.0, 0.0]
    tampered.loc[future, ["hs", "hst"]] = 40.0
    f2 = FF.build_features(tampered, FootballElo().compute(tampered), target)
    num = f1.select_dtypes("number").columns
    pd.testing.assert_frame_equal(f1[num], f2[num])


def test_same_day_matches_do_not_see_each_other(football_league):
    df, *_ = football_league
    d = df.copy()
    # two matches of the same team on the same timestamp: the second must not see the first
    t0 = d["date"].iloc[-1]
    feats = FF.build_features(d, None, d[d["date"] == t0])
    assert feats["home_n_matches"].notna().all()
    long = FF.team_long(d)
    before = long[long["date"] < t0].groupby("team").size()
    for mid, r in feats.iterrows():
        assert r["home_n_matches"] == before[r["home"]]


def test_basketball_features_ignore_future(basketball_league):
    df, _ = basketball_league
    df, _ = BF.add_possessions(df, "NBA")
    target = df.iloc[[len(df) * 2 // 3]]
    cut = target["date"].iloc[0]
    f1 = BF.build_features(df, "NBA", None, target)
    t = df.copy()
    fut = t["date"] >= cut
    t.loc[fut, ["home_pts", "away_pts"]] = [200.0, 50.0]
    f2 = BF.build_features(t, "NBA", None, target)
    num = f1.select_dtypes("number").columns
    pd.testing.assert_frame_equal(f1[num], f2[num])


def test_possessions_fallback_is_flagged(basketball_league):
    df, _ = basketball_league
    g, note = BF.add_possessions(df, "NBA")
    assert "approximated" in note
    assert (g["poss_exact"] == False).all()  # noqa: E712
    assert g["pace"].between(80, 120).all()
