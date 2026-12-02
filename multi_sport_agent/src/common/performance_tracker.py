"""Prediction log, settlement and live performance tracking."""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
from sqlalchemy import select

import config
from database.models import MatchResult, Prediction, get_session
from src.common import metrics as M
from src.common.types import MatchPrediction

log = logging.getLogger(__name__)

SKIP_PREFIXES = ("AH_PUSH:", "SPREAD_PUSH:")


def _utc(dt) -> datetime:
    ts = pd.Timestamp(dt)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.to_pydatetime()


def _naive_utc(dt) -> datetime:
    return _utc(dt).replace(tzinfo=None)


def confidence_label(p: float) -> str:
    for lo, label in config.CONFIDENCE_LABELS:
        if p >= lo:
            return label
    return "below-threshold"


def content_hash(d: dict) -> str:
    return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()


# ----------------------------------------------------------------------------
# saving
# ----------------------------------------------------------------------------
def save_predictions(preds: list[MatchPrediction], opportunities: dict[tuple[str, str], dict] | None = None,
                     now: datetime | None = None, db_url: str | None = None) -> dict:
    """Store every market of every prediction made before kick-off.

    Returns counts {stored, unchanged, superseded, refused_started}."""
    now = _utc(now or datetime.now(timezone.utc))
    opportunities = opportunities or {}
    stats = {"stored": 0, "unchanged": 0, "superseded": 0, "refused_started": 0}
    s = get_session(db_url)
    try:
        for p in preds:
            start = _utc(p.start_time)
            if now >= start:
                stats["refused_started"] += 1
                continue
            existing = {r.market: r for r in s.execute(select(Prediction).where(
                Prediction.match_id == p.match_id, Prediction.superseded.is_(False))).scalars()}
            for mk, c in p.consensus.items():
                if mk.startswith(SKIP_PREFIXES):
                    continue
                prob = float(c["probability"])
                opp = opportunities.get((p.match_id, mk), {})
                payload = {"match_id": p.match_id, "market": mk, "p": round(prob, 6), "start": start.isoformat()}
                h = content_hash(payload)
                old = existing.get(mk)
                if old is not None and old.content_hash == h:
                    stats["unchanged"] += 1
                    continue
                version = 1
                if old is not None:
                    old.superseded = True   # allowed: flags the earlier forecast, does not alter it
                    version = (old.version or 1) + 1
                    stats["superseded"] += 1
                iv = c.get("interval") or [None, None]
                s.add(Prediction(
                    uid=hashlib.sha256(f"{p.match_id}|{mk}|{now.isoformat()}|{version}".encode()).hexdigest()[:40],
                    sport=p.sport, league=p.league, match_id=p.match_id, home=p.home, away=p.away,
                    start_time=_naive_utc(start), created_at=_naive_utc(now), market=mk,
                    description=opp.get("description"), probability=prob,
                    raw_probability=c.get("raw_probability"), interval_lo=iv[0], interval_hi=iv[1],
                    model_probs=json.dumps(c.get("model_probs", {})), family_sd=_f(c.get("family_sd")),
                    n_eff=_f(c.get("n_eff")), n_models=c.get("n_models"),
                    data_quality=_f(p.data_quality.get("score")), confidence_label=confidence_label(prob),
                    reliability_score=_f(opp.get("reliability_score")), odds=_f(p.market_prices.get(mk)),
                    edge=_f(opp.get("edge")), is_opportunity=bool(opp), model_version=p.model_version,
                    content_hash=h, version=version))
                stats["stored"] += 1
        s.commit()
    finally:
        s.close()
    return stats


def _f(v):
    try:
        v = float(v)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


# ----------------------------------------------------------------------------
# settlement
# ----------------------------------------------------------------------------
def record_result(match_id: str, sport: str, league: str, home: str, away: str, start, hs: float, as_: float,
                  detail: dict, source: str, source_url: str, retrieved_at: str, db_url: str | None = None) -> None:
    s = get_session(db_url)
    try:
        r = s.get(MatchResult, match_id) or MatchResult(match_id=match_id)
        r.sport, r.league, r.home, r.away = sport, league, home, away
        r.start_time = _naive_utc(start)
        r.home_score, r.away_score = float(hs), float(as_)
        r.detail = json.dumps(detail, default=float)
        r.source, r.source_url, r.retrieved_at = source, source_url, _naive_utc(retrieved_at)
        s.merge(r)
        s.commit()
    finally:
        s.close()


def settle_from_results(db_url: str | None = None) -> dict:
    """Settle every pending prediction whose result is stored."""
    from src.basketball import markets as bm
    from src.football import markets as fm
    s = get_session(db_url)
    n_settled, n_unsettleable = 0, 0
    try:
        pend = s.execute(select(Prediction).where(Prediction.status == "pending")).scalars().all()
        results = {r.match_id: r for r in s.execute(select(MatchResult)).scalars()}
        for p in pend:
            r = results.get(p.match_id)
            if r is None:
                continue
            d = json.loads(r.detail or "{}")
            if p.sport == "football":
                out = fm.settle(p.market, r.home_score, r.away_score, d.get("hthg"), d.get("htag"))
            else:
                row = {"home_pts": r.home_score, "away_pts": r.away_score, **{k: v for k, v in d.items()}}
                out = bm.settle(p.market, row)
            if out is None:
                p.status = "unsettleable"
                n_unsettleable += 1
            else:
                p.status, p.outcome = "settled", float(out)
                n_settled += 1
            p.settled_at = _naive_utc(datetime.now(timezone.utc))
            p.result_source = f"{r.source} ({r.retrieved_at:%Y-%m-%d %H:%M} UTC)"
        s.commit()
    finally:
        s.close()
    return {"settled": n_settled, "unsettleable": n_unsettleable}


def pending_matches(db_url: str | None = None, min_age_hours: float = 2.5) -> pd.DataFrame:
    s = get_session(db_url)
    try:
        cutoff = _naive_utc(datetime.now(timezone.utc) - timedelta(hours=min_age_hours))
        rows = s.execute(select(Prediction.sport, Prediction.league, Prediction.match_id, Prediction.home,
                                Prediction.away, Prediction.start_time)
                         .where(Prediction.status == "pending", Prediction.start_time < cutoff).distinct()).all()
    finally:
        s.close()
    return pd.DataFrame(rows, columns=["sport", "league", "match_id", "home", "away", "start_time"])


def fetch_and_record_results(db_url: str | None = None) -> dict:
    """Retrieve final scores for matches with pending predictions."""
    from src.data_collection import espn, football_data_uk, international
    from src.data_collection.http_client import SourceUnavailable
    pend = pending_matches(db_url)
    if pend.empty:
        return {"matches": 0, "recorded": 0, "problems": []}
    recorded, problems = 0, []
    pend["day"] = pd.to_datetime(pend["start_time"]).dt.date
    for (sport, league), g in pend.groupby(["sport", "league"]):
        try:
            if sport == "football":
                lg = config.FOOTBALL_LEAGUES[league]
                if lg.source == "football-data":
                    season = football_data_uk.season_code(football_data_uk.season_start_year(g["day"].max()))
                    df = football_data_uk.fetch_season(league, lg.fd_code, season, current=True)
                elif lg.source == "international":
                    df, _ = international.fetch_history(min_year=g["day"].min().year)
                    esp = [international.fetch_upcoming(d)[0] for d in sorted(set(g["day"]))]
                    df = pd.concat([df] + esp, ignore_index=True)
                else:
                    df = pd.concat([espn.fetch_soccer_day(lg.espn_slug, league, d)[0] for d in sorted(set(g["day"]))])
                df = df[df["status"] == "final"].set_index("match_id")
                for r in g.itertuples(index=False):
                    if r.match_id in df.index:
                        x = df.loc[r.match_id]
                        record_result(r.match_id, sport, league, r.home, r.away, r.start_time, x["fthg"], x["ftag"],
                                      {"hthg": _f(x.get("hthg")), "htag": _f(x.get("htag"))},
                                      x["source"], x["source_url"], x["retrieved_at"], db_url)
                        recorded += 1
            else:
                lg = config.BASKETBALL_LEAGUES[league]
                if lg.source != "espn":
                    problems.append(f"{league}: automatic settlement only implemented for ESPN leagues")
                    continue
                df = pd.concat([espn.fetch_basketball_day(lg.espn_path, league, d, lg.season_start_month, lg.espn_groups)[0]
                                for d in sorted(set(g["day"]) | {d + timedelta(days=1) for d in g["day"]})])
                df = df[df["status"] == "final"].drop_duplicates("game_id").set_index("game_id")
                for r in g.itertuples(index=False):
                    if r.match_id in df.index:
                        x = df.loc[r.match_id]
                        detail = {c: _f(x.get(c)) for c in ["home_h1", "away_h1"] + [f"{s}_q{i}" for s in ("home", "away") for i in range(1, 5)]}
                        record_result(r.match_id, sport, league, r.home, r.away, r.start_time, x["home_pts"], x["away_pts"],
                                      detail, x["source"], x["source_url"], x["retrieved_at"], db_url)
                        recorded += 1
        except SourceUnavailable as exc:
            problems.append(f"{sport}/{league}: {exc}")
    return {"matches": int(pend["match_id"].nunique()), "recorded": recorded, "problems": problems}


def update(db_url: str | None = None) -> dict:
    r = fetch_and_record_results(db_url)
    r.update(settle_from_results(db_url))
    return r


# ----------------------------------------------------------------------------
# analysis
# ----------------------------------------------------------------------------
def load_predictions(db_url: str | None = None, include_superseded: bool = False) -> pd.DataFrame:
    s = get_session(db_url)
    try:
        q = select(Prediction)
        if not include_superseded:
            q = q.where(Prediction.superseded.is_(False))
        rows = [r.__dict__ for r in s.execute(q).scalars()]
    finally:
        s.close()
    df = pd.DataFrame(rows).drop(columns=["_sa_instance_state"], errors="ignore")
    if not df.empty:
        df["market_group"] = df["market"].str.split(":").str[0]
    return df


def spiegelhalter_z(p, y) -> float:
    """Calibration test: |z| > 1.96 -> probabilities inconsistent with outcomes."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    num = np.sum((y - p) * (1 - 2 * p))
    den = np.sqrt(np.sum((1 - 2 * p) ** 2 * p * (1 - p)))
    return float(num / den) if den > 0 else float("nan")


def performance_summary(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    d = df[(df["status"] == "settled") & df["outcome"].isin([0.0, 1.0])]
    rows = []
    for k, g in d.groupby(by):
        k = k if isinstance(k, tuple) else (k,)
        s = M.summarise_binary(g["probability"], g["outcome"])
        s["spiegelhalter_z"] = spiegelhalter_z(g["probability"], g["outcome"])
        s["expected_hits"] = float(g["probability"].sum())
        s["actual_hits"] = float(g["outcome"].sum())
        rows.append({**dict(zip(by, k)), **s})
    return pd.DataFrame(rows)


def model_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Per-model scores from the stored per-model probabilities."""
    d = df[(df["status"] == "settled") & df["outcome"].isin([0.0, 1.0])]
    rows = []
    for r in d.itertuples(index=False):
        for m, p in json.loads(r.model_probs or "{}").items():
            rows.append((r.sport, r.league, r.market_group, m, float(p), r.outcome, r.start_time))
    x = pd.DataFrame(rows, columns=["sport", "league", "market_group", "model", "p", "y", "start_time"])
    if x.empty:
        return x
    out = []
    for (sport, model), g in x.groupby(["sport", "model"]):
        out.append({"sport": sport, "model": model, **M.summarise_binary(g["p"], g["y"])})
    return pd.DataFrame(out).sort_values(["sport", "brier"])


def deterioration_report(df: pd.DataFrame, recent_n: int = 200, min_total: int = 300) -> pd.DataFrame:
    """Flag (sport, league, market group) – and individual models – whose
    recent Brier score is significantly worse than their own earlier record,
    or whose recent probabilities fail the calibration test."""
    d = df[(df["status"] == "settled") & df["outcome"].isin([0.0, 1.0])].sort_values("start_time")
    rows = []
    for key, g in d.groupby(["sport", "league", "market_group"]):
        if len(g) < min_total:
            continue
        rec, old = g.tail(recent_n), g.iloc[:-recent_n]
        e_rec = (rec["probability"] - rec["outcome"]) ** 2
        e_old = (old["probability"] - old["outcome"]) ** 2
        diff = e_rec.mean() - e_old.mean()
        se = np.sqrt(e_rec.var() / len(e_rec) + e_old.var() / len(e_old))
        z = diff / se if se > 0 else 0.0
        zc = spiegelhalter_z(rec["probability"], rec["outcome"])
        rows.append({"sport": key[0], "league": key[1], "market_group": key[2], "n_recent": len(rec),
                     "brier_recent": e_rec.mean(), "brier_before": e_old.mean(), "z_worse": z,
                     "calibration_z_recent": zc,
                     "flag": bool(z > 1.96 or abs(zc) > 1.96)})
    return pd.DataFrame(rows)
