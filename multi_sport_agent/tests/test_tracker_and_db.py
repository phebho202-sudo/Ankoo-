"""Prediction-log integrity: no late inserts, no silent modification."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from database.models import ImmutablePredictionError, Prediction, get_engine, get_session
from src.common import performance_tracker as PT
from src.common.types import MatchPrediction


def _pred(match_id, start, p=0.7):
    return MatchPrediction(
        sport="football", league="EPL", match_id=match_id, start_time=start.isoformat(), home="A", away="B",
        consensus={"1X2:home": {"probability": p, "model_probs": {"poisson": p}, "family_sd": 0.01, "n_eff": 1.5,
                                "n_models": 1, "interval": [p - 0.05, p + 0.05]},
                   "OU:over_2.5": {"probability": 0.55, "model_probs": {"poisson": 0.55}}},
        data_quality={"score": 0.8}, model_version="test")


@pytest.fixture()
def db(tmp_path):
    url = f"sqlite:///{tmp_path / 'p.db'}"
    get_engine(url)
    return url


def test_store_before_kickoff_and_refuse_after(db):
    now = datetime.now(timezone.utc)
    st = PT.save_predictions([_pred("m1", now + timedelta(hours=3)), _pred("m2", now - timedelta(minutes=1))], db_url=db)
    assert st["stored"] == 2 and st["refused_started"] == 1


def test_rescan_creates_version_not_overwrite(db):
    now = datetime.now(timezone.utc)
    start = now + timedelta(hours=5)
    PT.save_predictions([_pred("m3", start, 0.70)], db_url=db)
    st = PT.save_predictions([_pred("m3", start, 0.70)], db_url=db)
    assert st["unchanged"] == 2 and st["stored"] == 0
    st = PT.save_predictions([_pred("m3", start, 0.64)], db_url=db)
    assert st["superseded"] == 1
    df = PT.load_predictions(db, include_superseded=True)
    rows = df[(df["match_id"] == "m3") & (df["market"] == "1X2:home")].sort_values("version")
    assert list(rows["probability"]) == [0.70, 0.64]
    assert list(rows["superseded"]) == [True, False]


def test_forecast_columns_are_immutable(db):
    now = datetime.now(timezone.utc)
    PT.save_predictions([_pred("m4", now + timedelta(hours=2))], db_url=db)
    s = get_session(db)
    p = s.query(Prediction).filter_by(match_id="m4", market="1X2:home").one()
    p.probability = 0.99
    with pytest.raises(ImmutablePredictionError):
        s.commit()
    s.rollback()
    s.close()
    # the database itself also refuses (protects against manual edits / other tools)
    with pytest.raises((IntegrityError, OperationalError)):
        with get_engine(db).begin() as conn:
            conn.execute(text("UPDATE predictions SET probability = 0.99 WHERE match_id = 'm4'"))


def test_late_insert_blocked_by_trigger(db):
    with pytest.raises((IntegrityError, OperationalError)):
        with get_engine(db).begin() as conn:
            conn.execute(text("INSERT INTO predictions (uid, sport, league, match_id, start_time, created_at, market, probability) "
                              "VALUES ('x', 'football', 'EPL', 'late', '2025-01-01 15:00:00', '2025-01-01 16:00:00', '1X2:home', 0.5)"))


def test_settlement_and_summary(db):
    now = datetime.now(timezone.utc)
    PT.save_predictions([_pred("m5", now + timedelta(hours=1))], db_url=db)
    PT.record_result("m5", "football", "EPL", "A", "B", now + timedelta(hours=1), 2, 1, {"hthg": 1, "htag": 0},
                     "test", "test://", now.isoformat(), db)
    r = PT.settle_from_results(db)
    assert r["settled"] == 2
    df = PT.load_predictions(db)
    d = df[df["match_id"] == "m5"].set_index("market")
    assert d.loc["1X2:home", "outcome"] == 1.0 and d.loc["OU:over_2.5", "outcome"] == 1.0
    summ = PT.performance_summary(df, ["sport", "market_group"])
    assert set(summ["market_group"]) >= {"1X2", "OU"}


def test_spiegelhalter():
    # well calibrated: 30% forecasts, 30% hits -> z ~ 0 (statistic is undefined at exactly p=0.5)
    assert abs(PT.spiegelhalter_z([0.3] * 100, [1] * 30 + [0] * 70)) < 1e-9
    # 90% forecasts that hit only half the time: badly over-confident -> |z| large
    assert abs(PT.spiegelhalter_z([0.9] * 200, [0] * 100 + [1] * 100)) > 5
