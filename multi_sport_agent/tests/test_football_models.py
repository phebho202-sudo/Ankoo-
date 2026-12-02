import numpy as np
import pandas as pd
import pytest
from scipy.stats import spearmanr

from src.football import markets as M
from src.football.dixon_coles import DixonColesModel
from src.football.elo import FootballElo
from src.football.poisson import PoissonModel
from src.football.xg_model import XGModel


def test_matrix_and_market_consistency():
    mk = M.markets_from_lambdas(1.6, 1.1, rho=-0.05)
    assert abs(mk["1X2:home"] + mk["1X2:draw"] + mk["1X2:away"] - 1) < 1e-9
    assert abs(mk["HT:home"] + mk["HT:draw"] + mk["HT:away"] - 1) < 1e-9
    assert abs(mk["DC:1X"] - (mk["1X2:home"] + mk["1X2:draw"])) < 1e-12
    assert abs(mk["OU:over_2.5"] + mk["OU:under_2.5"] - 1) < 1e-9
    assert abs(mk["BTTS:yes"] + mk["BTTS:no"] - 1) < 1e-12
    assert mk["OU:over_0.5"] > mk["OU:over_1.5"] > mk["OU:over_2.5"] > mk["OU:over_3.5"] > mk["OU:over_4.5"]
    assert mk["1H_OU:over_0.5"] < mk["OU:over_0.5"]
    # handicap -0.5 for home equals home win
    assert abs(mk["AH:home_-0.5"] - mk["1X2:home"]) < 1e-12
    # whole lines are conditional on no push (like draw-no-bet): home -1 and away +1 are complementary
    assert abs(mk["AH:home_-1.0"] + mk["AH:away_+1.0"] - 1) < 1e-9
    assert 0 < mk["AH_PUSH:home_-1.0"] < 0.3
    assert abs(mk["AH:home_+0.0"] - mk["DNB:home"]) < 1e-9


def test_dixon_coles_tau_changes_low_scores():
    a = M.poisson_matrix(1.3, 1.0)
    b = M.dixon_coles_matrix(1.3, 1.0, -0.1)
    assert b[0, 0] > a[0, 0] and b[1, 1] > a[1, 1]
    assert abs(b.sum() - 1) < 1e-12


@pytest.mark.parametrize("market,h,a,ht,at,exp", [
    ("1X2:home", 2, 1, 1, 0, 1), ("1X2:draw", 2, 1, 1, 0, 0), ("OU:over_2.5", 2, 1, 1, 0, 1),
    ("OU:under_2.5", 2, 1, 1, 0, 0), ("BTTS:yes", 2, 0, 1, 0, 0), ("DNB:home", 1, 1, 0, 0, 0.5),
    ("AH:home_-1.0", 2, 1, 1, 0, 0.5), ("AH:away_+1.5", 2, 1, 1, 0, 1), ("HT:home", 2, 1, 1, 0, 1),
    ("2H_OU:over_1.5", 2, 1, 1, 0, 1), ("CLEAN_SHEET:home", 2, 0, 0, 0, 1), ("CS:2-1", 2, 1, 0, 0, 1),
    ("TEAM_OU:away_over_0.5", 2, 0, 0, 0, 0),
])
def test_settlement(market, h, a, ht, at, exp):
    assert M.settle(market, h, a, ht, at) == exp


def test_half_markets_unsettleable_without_ht():
    assert M.settle("HT:home", 1, 0, np.nan, np.nan) is None
    assert M.settle("1X2:home", np.nan, 0) is None


def test_poisson_recovers_true_strengths(football_league):
    df, att, de = football_league
    m = PoissonModel().fit(df)
    tab = m.team_table().set_index("team")
    assert spearmanr(tab.loc[list(att), "attack"], list(att.values()))[0] > 0.7
    assert spearmanr(tab.loc[list(de), "defence"], list(de.values()))[0] > 0.7
    o = m.predict("Team00", "Team01", "TST")
    assert o.available and abs(sum(o.markets[k] for k in ("1X2:home", "1X2:draw", "1X2:away")) - 1) < 1e-9


def test_dixon_coles_and_unknown_team(football_league):
    df, *_ = football_league
    m = DixonColesModel().fit(df)
    assert -0.25 <= m.rho <= 0.25
    out = m.predict("Team00", "Nobody FC", "TST")
    assert not out.available and "no history" in out.notes[0]


def test_models_only_use_past(football_league):
    """Fitting with as_of must ignore later matches entirely."""
    df, *_ = football_league
    cut = df["date"].iloc[len(df) // 2]
    a = PoissonModel().fit(df, cut)
    tampered = df.copy()
    later = tampered["date"] >= cut
    tampered.loc[later, ["fthg", "ftag"]] = 9.0
    b = PoissonModel().fit(tampered, cut)
    assert np.allclose(a.params, b.params)


def test_elo_pre_match_ratings_are_leak_free(football_league):
    df, *_ = football_league
    e1 = FootballElo().compute(df)
    t = df.copy()
    last = t.index[-1]
    t.loc[last, ["fthg", "ftag"]] = [0.0, 7.0]
    e2 = FootballElo().compute(t)
    assert e1["elo_home_pre"].iloc[-1] == e2["elo_home_pre"].iloc[-1]
    assert e1["elo_home_post"].iloc[-1] != e2["elo_home_post"].iloc[-1]
    model = FootballElo().fit(df)
    o = model.predict("Team00", "Team05", "TST")
    assert o.available and 0 < o.markets["1X2:home"] < 1


def test_xg_model_fits_proxy_from_shots(football_league):
    df, att, _ = football_league
    m = XGModel().fit(df)
    assert m.available and m.proxy_coef is not None
    assert "proxy" in m.note
    o = m.predict("Team00", "Team01", "TST")
    assert o.available and o.expected["lambda_home"] > 0


def test_xg_unavailable_without_shots(football_league):
    df, *_ = football_league
    d = df.copy()
    d[["hs", "as_", "hst", "ast"]] = np.nan
    m = XGModel().fit(d)
    assert not m.available
    assert not m.predict("Team00", "Team01", "TST").available
