import numpy as np
import pandas as pd
import pytest
from scipy.stats import spearmanr

from src.basketball import markets as BM
from src.basketball.efficiency import EfficiencyModel
from src.basketball.elo import BasketballElo
from src.basketball.player_models import project_player, project_team
from src.feature_engineering.basketball_features import add_possessions


def test_markets_consistency():
    p = BM.PeriodParams()
    mk = BM.markets(115, 108, 12, 18, p, spread_lines=[-6.5, -7.0], total_lines=[222.5])
    assert abs(mk["ML:home"] + mk["ML:away"] - 1) < 1e-12
    assert mk["ML:home"] > 0.5
    assert abs(mk["SPREAD:home_-6.5"] + mk["SPREAD:away_+6.5"] - 1) < 1e-9
    # integer line: win + push + lose = 1
    assert abs(mk["SPREAD:home_-7.0"] + mk["SPREAD_PUSH:home_-7.0"] + mk["SPREAD:away_+7.0"] - 1) < 1e-9
    assert abs(mk["TOTAL:over_222.5"] + mk["TOTAL:under_222.5"] - 1) < 1e-9
    assert abs(mk["1H_ML:home"] + mk["1H_ML:draw"] + mk["1H_ML:away"] - 1) < 1e-9
    assert mk["1H_ML:draw"] > 0


@pytest.mark.parametrize("market,exp", [
    ("ML:home", 1), ("SPREAD:home_-5.5", 1), ("SPREAD:home_-6.0", 0.5), ("SPREAD:away_+5.5", 0),
    ("TOTAL:over_210.5", 1), ("TOTAL:under_210.5", 0), ("TEAM_TOTAL:away_over_100.5", 1),
    ("1H_ML:draw", 1), ("Q1_ML:home", 1), ("Q1_TOTAL:over_50.5", 1),
])
def test_settle(market, exp):
    row = {"home_pts": 110.0, "away_pts": 104.0, "home_h1": 55.0, "away_h1": 55.0,
           "home_q1": 30.0, "away_q1": 25.0}
    assert BM.settle(market, row) == exp


def test_elo_and_efficiency_rank_true_strength(basketball_league):
    df, strength = basketball_league
    g, _ = add_possessions(df, "NBA")
    as_of = g["date"].max() + pd.Timedelta(hours=1)
    elo = BasketballElo().fit(g, as_of)
    t = elo.ratings_table().set_index("team")
    assert spearmanr(t.loc[list(strength), "elo"], list(strength.values()))[0] > 0.7
    eff = EfficiencyModel().fit(g, as_of, BM.PeriodParams.estimate(g, "NBA"))
    r = eff.ratings_table().set_index("team")
    assert spearmanr(r.loc[list(strength), "adj_net"], list(strength.values()))[0] > 0.7
    assert 8 < eff.sd_margin < 18  # synthetic noise sd is 12
    best = max(strength, key=strength.get)
    worst = min(strength, key=strength.get)
    o = eff.predict(best, worst)
    assert o.markets["ML:home"] > 0.6


def _logs(n=12, minutes=30.0, pts=20.0):
    return pd.DataFrame({"event_id": [f"e{i}" for i in range(n)], "player": "A Player", "player_id": "1", "team": "T",
                         "min": [minutes] * n, "pts": [pts] * n, "reb": [5.0] * n, "ast": [4.0] * n, "date": pd.date_range("2025", periods=n)})


def test_player_props_require_verified_availability():
    logs = _logs()
    assert project_player(logs, None, None).status == "not produced"                      # no injury report
    assert project_player(logs, "Out", "2025-01-01T00:00Z").status == "not produced"     # listed out
    q = project_player(logs, "Questionable", "2025-01-01T00:00Z")
    assert q.status == "projected" and any("uncertain" in w for w in q.warnings)
    ok = project_player(logs, None, "2025-01-01T00:00Z")
    assert ok.status == "projected"
    assert abs(ok.projections["pts"]["mean"] - 20) < 1e-6
    lines = ok.projections["pts"]["lines"]
    assert all(0 <= v <= 1 for v in lines.values())
    assert list(lines.values()) == sorted(lines.values(), reverse=True)


def test_player_props_need_minutes_history():
    logs = _logs(n=12, minutes=6.0)
    p = project_player(logs, None, "2025-01-01T00:00Z")
    assert p.status == "not produced" and "minutes" in p.reason


def test_project_team_counts_absences_as_zero_minutes():
    a = _logs(n=10)
    b = a.iloc[:4].assign(player="B Bench", player_id="2")   # appeared in only 4 games
    projs = {p.player: p for p in project_team(pd.concat([a, b]), None, "2025-01-01T00:00Z")}
    assert projs["A Player"].status == "projected"
    assert projs["B Bench"].status == "not produced"
