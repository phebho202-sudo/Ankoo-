"""End-to-end checks on synthetic data: engines, backtests, opportunities, reports."""
import json

import numpy as np
import pandas as pd

import config
from src.common.opportunities import find_opportunities
from src.common.types import MatchPrediction


def _register_test_league():
    if "TST" not in config.FOOTBALL_LEAGUES:
        config.FOOTBALL_LEAGUES["TST"] = config.FootballLeague("TST", "Test league", "Nowhere", "football-data", "TST", None)


def test_football_engine_and_backtest(football_league, tmp_path):
    _register_test_league()
    from src.football import backtest as FB
    from src.football.predictions import FootballEngine
    df, *_ = football_league
    res = FB.run("TST", df, df["date"].iloc[int(len(df) * 0.6)], use_ml=True, save_artefacts=True, ml_refit_days=60)
    assert {"poisson", "dixon_coles", "elo", "xg", "ensemble_calibrated", "base_rate", "bookmaker"} <= set(res.predictions["model"])
    assert res.info["test_start"] > res.info["val_start"]
    h = res.headline()
    # with real signal in the synthetic league the ensemble must beat the base rate
    assert h.loc["ensemble_weighted", "brier"] < h.loc["base_rate", "brier"]
    assert not res.buckets.empty
    res.save(tmp_path)
    assert (tmp_path / "football_TST_report.md").exists()
    prof = json.loads((config.DATA_DIR / "models" / "football_TST_performance.json").read_text())
    assert prof["markets"]
    # live prediction on a "future" fixture
    fx = pd.DataFrame([{"match_id": "fx1", "league": "TST", "season": "2425", "date": df["date"].max() + pd.Timedelta(days=3),
                        "home": "Team00", "away": "Team01", "neutral": False, "status": "scheduled", "odds_h": 2.0}])
    eng = FootballEngine("TST", df)
    p = eng.predict(fx, df["date"].max() + pd.Timedelta(days=1))[0]
    assert abs(sum(p.consensus[k]["probability"] for k in ("1X2:home", "1X2:draw", "1X2:away")) - 1) < 1e-6
    assert p.consensus["1X2:home"]["interval"] is not None
    for k, c in p.consensus.items():  # every probability lies inside its own interval
        if c.get("interval"):
            assert c["interval"][0] - 1e-9 <= c["probability"] <= c["interval"][1] + 1e-9, k
    # whole-line Asian handicap is conditional on no push -> complementary sides sum to one
    assert abs(p.consensus["AH:home_-1.0"]["probability"] + p.consensus["AH:away_+1.0"]["probability"] - 1) < 0.02
    assert p.expected["most_likely_score"]
    assert p.market_prices["1X2:home"] == 2.0


def test_basketball_backtest(basketball_league):
    from src.basketball import backtest as BB
    df, _ = basketball_league
    res = BB.run("NBA", df, df["date"].iloc[int(len(df) * 0.6)], use_ml=False, save_artefacts=False, refit_days=14)
    h = res.headline()
    assert "efficiency" in h.index and "elo" in h.index
    assert res.info["regression_test"]["efficiency"]["margin_mae"] < 14


def _mp(prob, family_sd=0.02, dq=0.9, sport="football", market="1X2:home"):
    return MatchPrediction(sport=sport, league="NOBT", match_id=f"m{prob}", start_time="2030-01-01T15:00:00+00:00",
                           home="H", away="A", consensus={market: {"probability": prob, "model_probs": {"a": prob},
                                                                    "family_sd": family_sd, "n_families": 2, "n_eff": 1.6,
                                                                    "interval": [prob - .05, prob + .05]}},
                           data_quality={"score": dq})


def test_opportunities_filters_and_never_forces():
    th = config.OpportunityThresholds()
    assert find_opportunities([_mp(0.78)], th) == []                 # no backtest for the league -> not ranked
    th.require_backtest = False
    assert find_opportunities([_mp(0.55)], th) == []                 # below minimum
    assert find_opportunities([_mp(0.70, dq=0.3)], th) == []         # poor data
    assert find_opportunities([_mp(0.70, family_sd=0.3)], th) == []  # families disagree
    o = find_opportunities([_mp(0.78)], th)
    assert len(o) == 1 and o[0].category.startswith("high")
    assert o[0].backtest_support == "unverified"
    assert any("unverified" in w for w in o[0].warnings)


def test_opportunity_warning_when_backtest_contradicts(tmp_path):
    prof = {"markets": {"1X2:home": {"hit_rate": 0.45, "brier_skill_vs_base": 0.02}},
            "buckets_by_group": [{"market_group": "1X2", "bucket": "0.75-0.85", "n": 300, "hit_rate": 0.68,
                                  "hit_lo90": 0.64, "hit_hi90": 0.72, "supported": False}]}
    p = config.DATA_DIR / "models" / "football_BADLG_performance.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(prof))
    m = _mp(0.80)
    m.league = "BADLG"
    o = find_opportunities([m], config.OpportunityThresholds())
    assert o and o[0].backtest_support == "not supported"
    assert any("does not support" in w for w in o[0].warnings)


def test_report_generation(tmp_path):
    from src.automation import report_generator as R
    from src.research.agent import ScanResult
    res = ScanResult("2030-01-01", predictions=[_mp(0.7)], finished_at="2030-01-01T08:00:00+00:00",
                     limitations=["example limitation"], steps=[{"time": "2030-01-01T08:00:00", "step": "x", "detail": "y"}])
    res.predictions[0].expected = {"goals_home": 1.5, "goals_away": 1.0, "most_likely_score": "1-0"}
    paths = R.write_reports(res, tmp_path)
    md = paths["markdown"].read_text()
    assert "No prediction met the reliability filters" in md and "example limitation" in md
    assert paths["html"].read_text().startswith("<!doctype html>")


def test_odds_api_mapping_offline(monkeypatch):
    """The Odds API cannot be called without a key; check the mapping on a mocked payload."""
    from src.data_collection import optional_apis
    from src.research.agent import ResearchAgent, ScanResult
    rows = [
        {"event_id": "e", "commence_time": "", "home": "Boston Celtics", "away": "New York Knicks", "market": "h2h",
         "outcome": "Boston Celtics", "point": np.nan, "price_median": 1.5, "price_best": 1.55, "n_books": 5},
        {"event_id": "e", "commence_time": "", "home": "Boston Celtics", "away": "New York Knicks", "market": "spreads",
         "outcome": "Boston Celtics", "point": -5.5, "price_median": 1.91, "price_best": 1.95, "n_books": 5},
        {"event_id": "e", "commence_time": "", "home": "Boston Celtics", "away": "New York Knicks", "market": "totals",
         "outcome": "Over", "point": 221.5, "price_median": 1.9, "price_best": 1.95, "n_books": 5},
    ]
    monkeypatch.setattr(optional_apis.OddsApi, "enabled", property(lambda self: True))
    monkeypatch.setattr(optional_apis.OddsApi, "odds", lambda self, k, m: (pd.DataFrame(rows), {"source": "mock"}))
    fx = pd.DataFrame([{"game_id": "g1", "home": "Boston Celtics", "away": "New York Knicks",
                        "spread_line": np.nan, "total_line": np.nan}])
    prices = ResearchAgent(verbose=False)._odds_api_prices("basketball", "NBA", fx, ScanResult("x"))
    assert prices["g1"] == {"ML:home": 1.5, "SPREAD:home_-5.5": 1.91, "TOTAL:over_221.5": 1.9}
    assert fx.loc[0, "spread_line"] == -5.5 and fx.loc[0, "total_line"] == 221.5


def test_basketball_model_lines_not_ranked():
    th = config.OpportunityThresholds()
    th.require_backtest = False
    m = _mp(0.72, sport="basketball", market="TOTAL:over_200.5")
    m.expected = {"line_source": {"spread": "model", "total": "model"}}
    assert find_opportunities([m], th) == []
    m.expected = {"line_source": {"spread": "model", "total": "bookmaker"}}
    assert len(find_opportunities([m], th)) == 1
    w = _mp(0.72, sport="basketball", market="ML:home")
    assert len(find_opportunities([w], th)) == 1


def test_alt_lines_compared_with_market_reference():
    th = config.OpportunityThresholds()
    th.require_backtest = False
    m = _mp(0.72, sport="basketball", market="TOTAL:over_212.5")
    m.expected = {"line_source": {"spread": "bookmaker", "total": "bookmaker"}}
    m.consensus["TOTAL:over_212.5"]["market_reference"] = 0.70   # the book line implies ~70% too
    assert find_opportunities([m], th) == []                    # model merely agrees with the market
    m.consensus["TOTAL:over_212.5"]["market_reference"] = 0.55
    assert len(find_opportunities([m], th)) == 1
