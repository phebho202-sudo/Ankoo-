"""SQLAlchemy models (SQLite by default).

Integrity rules for the prediction log:
* a prediction can only be inserted BEFORE the event starts;
* the forecast columns of a stored prediction can never be changed – this
  is enforced twice: by an ORM listener and by SQLite triggers;
* re-running a scan before kick-off stores a NEW version and flags the old
  row as superseded (the old forecast remains visible);
* only settlement columns (status/outcome/settled_at/result_source) and the
  superseded flag may be updated.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (Boolean, Column, DateTime, Float, Integer, String, Text, UniqueConstraint, create_engine,
                        event, inspect, text)
from sqlalchemy.orm import Session, declarative_base, sessionmaker

import config

Base = declarative_base()

PROTECTED_COLUMNS = ("uid", "sport", "league", "match_id", "home", "away", "start_time", "created_at", "market",
                     "probability", "raw_probability", "interval_lo", "interval_hi", "model_probs", "family_sd",
                     "n_eff", "n_models", "data_quality", "confidence_label", "odds", "edge", "model_version",
                     "content_hash", "version")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True)
    uid = Column(String(64), unique=True, nullable=False)
    sport = Column(String(16), index=True, nullable=False)
    league = Column(String(32), index=True, nullable=False)
    match_id = Column(String(128), index=True, nullable=False)
    home = Column(String(128))
    away = Column(String(128))
    start_time = Column(DateTime(timezone=True), index=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    market = Column(String(64), index=True, nullable=False)
    description = Column(String(256))
    probability = Column(Float, nullable=False)
    raw_probability = Column(Float)
    interval_lo = Column(Float)
    interval_hi = Column(Float)
    model_probs = Column(Text)          # JSON {model: p}
    family_sd = Column(Float)
    n_eff = Column(Float)
    n_models = Column(Integer)
    data_quality = Column(Float)
    confidence_label = Column(String(32))
    reliability_score = Column(Float)
    odds = Column(Float)
    edge = Column(Float)
    is_opportunity = Column(Boolean, default=False)
    model_version = Column(String(16))
    content_hash = Column(String(64))
    version = Column(Integer, default=1)
    superseded = Column(Boolean, default=False, index=True)
    status = Column(String(16), default="pending", index=True)  # pending|settled|void|unsettleable
    outcome = Column(Float)             # 1 won, 0 lost, 0.5 push
    settled_at = Column(DateTime(timezone=True))
    result_source = Column(String(256))


class MatchResult(Base):
    __tablename__ = "match_results"
    match_id = Column(String(128), primary_key=True)
    sport = Column(String(16))
    league = Column(String(32))
    home = Column(String(128))
    away = Column(String(128))
    start_time = Column(DateTime(timezone=True))
    home_score = Column(Float)
    away_score = Column(Float)
    detail = Column(Text)               # JSON: half-time, quarters ...
    source = Column(String(128))
    source_url = Column(String(512))
    retrieved_at = Column(DateTime(timezone=True))


class BacktestRun(Base):
    __tablename__ = "backtest_runs"
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    sport = Column(String(16))
    league = Column(String(32))
    test_start = Column(String(16))
    test_end = Column(String(16))
    headline = Column(Text)             # JSON
    info = Column(Text)                 # JSON
    report_path = Column(String(512))


class ScanRun(Base):
    __tablename__ = "scan_runs"
    id = Column(Integer, primary_key=True)
    run_at = Column(DateTime(timezone=True), default=utcnow)
    target_date = Column(String(16))
    settings = Column(Text)
    n_fixtures = Column(Integer)
    n_predictions = Column(Integer)
    n_opportunities = Column(Integer)
    limitations = Column(Text)
    report_path = Column(String(512))


class ImmutablePredictionError(RuntimeError):
    pass


@event.listens_for(Prediction, "before_update")
def _guard_prediction(mapper, connection, target):
    state = inspect(target)
    for col in PROTECTED_COLUMNS:
        hist = state.attrs[col].history
        if hist.has_changes() and hist.deleted and hist.deleted[0] is not None:
            raise ImmutablePredictionError(f"prediction {target.uid}: column '{col}' is immutable once stored")


_TRIGGERS = [
    f"""CREATE TRIGGER IF NOT EXISTS predictions_immutable
        BEFORE UPDATE OF {", ".join(PROTECTED_COLUMNS)} ON predictions
        BEGIN SELECT RAISE(ABORT, 'stored predictions are immutable'); END;""",
    """CREATE TRIGGER IF NOT EXISTS predictions_no_late_insert
        BEFORE INSERT ON predictions
        WHEN julianday(NEW.created_at) >= julianday(NEW.start_time)
        BEGIN SELECT RAISE(ABORT, 'cannot store a prediction after the event has started'); END;""",
]

_engines: dict[str, object] = {}


def get_engine(url: str | None = None):
    url = url or config.DB_URL
    if url not in _engines:
        eng = create_engine(url, future=True)
        Base.metadata.create_all(eng)
        if eng.dialect.name == "sqlite":
            with eng.begin() as conn:
                for ddl in _TRIGGERS:
                    conn.execute(text(ddl))
        _engines[url] = eng
    return _engines[url]


def get_session(url: str | None = None) -> Session:
    return sessionmaker(bind=get_engine(url), expire_on_commit=False, future=True)()
