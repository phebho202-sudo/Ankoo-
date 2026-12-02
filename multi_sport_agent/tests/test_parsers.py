"""Source parsers on small offline samples (structure mirrors the live feeds)."""
import numpy as np

from src.data_collection import espn, football_data_uk
from src.data_collection.repository import match_team_name

FD_SAMPLE = """Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,FTR,HTHG,HTAG,HTR,HS,AS,HST,AST,HxG,AxG,AvgH,AvgD,AvgA,AvgCH,AvgCD,AvgCA,Avg>2.5,Avg<2.5
E0,21/08/2026,20:00,Arsenal,Coventry,3,0,H,2,0,H,20,4,6,1,1.88,0.2,1.2,7,13,1.19,6.77,14.19,1.55,2.4
E0,22/08/2026,15:00,Leeds,Hull,,,,,,,,,,,,,2.1,3.4,3.5,,,,1.9,1.9
"""


def test_football_data_parse():
    df = football_data_uk.parse_csv(FD_SAMPLE, "EPL", "2627", "https://example", "2026-12-01T00:00:00+00:00")
    assert len(df) == 2
    r = df.iloc[0]
    assert r["home"] == "Arsenal" and r["fthg"] == 3 and r["hthg"] == 2 and r["hxg"] == 1.88
    assert r["odds_h"] == 1.2 and r["close_h"] == 1.19 and r["status"] == "final"
    assert str(r["date"].tz) == "UTC" and r["date"].hour == 19  # 20:00 BST -> 19:00 UTC
    s = df.iloc[1]
    assert s["status"] == "scheduled" and np.isnan(s["fthg"])  # missing values stay missing


def test_season_codes():
    from datetime import date
    assert football_data_uk.season_code(2026) == "2627"
    assert football_data_uk.recent_season_codes(2, date(2026, 12, 2)) == ["2526", "2627"]
    assert football_data_uk.recent_season_codes(1, date(2027, 3, 1)) == ["2627"]


def _soccer_event(completed=True):
    return {"id": "1", "date": "2026-11-29T16:30Z", "season": {"year": 2026},
            "status": {"type": {"completed": completed, "name": "STATUS_FINAL" if completed else "STATUS_SCHEDULED"}},
            "competitions": [{"neutralSite": False, "venue": {"fullName": "Ground", "address": {"city": "London"}},
                              "competitors": [
                                  {"homeAway": "home", "score": "2", "team": {"id": "10", "displayName": "Home FC"},
                                   "statistics": [{"name": "totalShots", "displayValue": "14"}, {"name": "shotsOnTarget", "displayValue": "5"},
                                                  {"name": "possessionPct", "displayValue": "55.5"}]},
                                  {"homeAway": "away", "score": "1", "team": {"id": "20", "displayName": "Away FC"}, "statistics": []}],
                              "details": [
                                  {"scoringPlay": True, "clock": {"displayValue": "12'"}, "team": {"id": "10"}},
                                  {"scoringPlay": True, "clock": {"displayValue": "45'+2'"}, "team": {"id": "20"}},
                                  {"scoringPlay": True, "clock": {"displayValue": "80'"}, "team": {"id": "10"}}],
                              "odds": [{"homeTeamOdds": {"moneyLine": -150}, "awayTeamOdds": {"moneyLine": 400}, "drawOdds": {"moneyLine": 280}}]}]}


def test_espn_soccer_parse_half_time_from_goal_events():
    r = espn.parse_soccer_event(_soccer_event(), "EPL", {"url": "u", "retrieved_at": "t"})
    assert (r["fthg"], r["ftag"], r["hthg"], r["htag"]) == (2, 1, 1, 1)
    assert r["hs"] == 14 and r["hposs"] == 55.5 and r["venue_city"] == "London"
    s = espn.parse_soccer_event(_soccer_event(False), "EPL", {"url": "u", "retrieved_at": "t"})
    assert s["status"] == "scheduled" and abs(s["odds_h"] - (1 + 100 / 150)) < 1e-9 and s["odds_a"] == 5.0


def test_espn_spread_parse():
    assert espn._parse_spread("BOS -5.5", "BOS", "NYK") == -5.5
    assert espn._parse_spread("NYK -3", "BOS", "NYK") == 3.0
    assert espn._parse_spread("EVEN", "BOS", "NYK") == 0.0
    assert espn.american_to_decimal(100) == 2.0


def test_team_name_matching():
    known = {"Man United", "Man City", "Nott'm Forest", "Brentford", "Wolves"}
    assert match_team_name("Manchester United", known)[0] == "Man United"
    assert match_team_name("Brentford FC", known)[0] == "Brentford"
    assert match_team_name("Wolverhampton Wanderers", known)[0] == "Wolves"
    m, note = match_team_name("Totally Unknown", known)
    assert m is None and "could not be matched" in note


def test_validators_drop_and_blank_not_invent():
    import pandas as pd
    from src.data_validation.validators import validate_basketball, validate_football
    df = football_data_uk.parse_csv(FD_SAMPLE, "EPL", "2627", "u", "t")
    bad = df.iloc[[0]].copy()
    bad["fthg"] = -1
    bad["home"] = "X"
    odd = df.iloc[[0]].copy()
    odd["home"], odd["hthg"], odd["odds_h"] = "Y", 9, 0.5
    out, rep = validate_football(pd.concat([df, bad, odd], ignore_index=True))
    assert rep.dropped.get("impossible score") == 1
    y = out[out["home"] == "Y"].iloc[0]
    assert np.isnan(y["hthg"]) and np.isnan(y["odds_h"]) and y["fthg"] == 3
    assert any("half-time" in m for m in rep.messages())


def test_fixture_and_result_ids_match():
    """Regression: fixtures.csv rows (division code E0) must get the same id as
    the results file (league code EPL), otherwise predictions never settle."""
    import pandas as pd
    res = football_data_uk.parse_csv(FD_SAMPLE, "EPL", "2627", "u", "t")
    fx = football_data_uk.parse_csv(FD_SAMPLE, "E0", "", "u", "t")
    fx["league"] = "EPL"
    fx["match_id"] = football_data_uk.make_match_ids(fx)
    assert list(fx["match_id"]) == list(res["match_id"])
    assert res["match_id"].iloc[0] == "fd-EPL-20260821-Arsenal-Coventry"
