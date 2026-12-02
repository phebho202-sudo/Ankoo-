"""Football walk-forward backtest (see src/common/backtesting.py for protocol)."""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import config
from src.common import backtesting as BT
from src.common.ensemble import Ensemble
from src.common.metrics import devig
from src.common.probability_calibration import MarketCalibrators
from src.football.markets import settle
from src.football.predictions import FootballEngine, artefact_path

log = logging.getLogger(__name__)

EVAL_MARKETS = (
    ["1X2:home", "1X2:draw", "1X2:away", "DC:1X", "DC:12", "DC:X2", "DNB:home", "DNB:away", "BTTS:yes", "BTTS:no",
     "TEAM_OU:home_over_0.5", "TEAM_OU:away_over_0.5", "CLEAN_SHEET:home", "CLEAN_SHEET:away",
     "HT:home", "HT:draw", "HT:away", "AH:home_-1.5", "AH:away_+1.5", "AH:home_+1.5", "AH:away_-1.5",
     "AH:home_-1.0", "AH:away_+1.0"]
    + [f"OU:over_{l}" for l in (0.5, 1.5, 2.5, 3.5, 4.5)] + [f"OU:under_{l}" for l in (1.5, 2.5, 3.5)]
    + [f"1H_OU:over_{l}" for l in (0.5, 1.5)] + [f"2H_OU:over_{l}" for l in (0.5, 1.5)]
)
KEY_MARKETS = ["1X2:home", "1X2:draw", "1X2:away", "DC:1X", "DC:X2", "OU:over_1.5", "OU:over_2.5", "OU:over_3.5",
               "BTTS:yes", "1H_OU:over_0.5", "TEAM_OU:home_over_0.5"]


def outcome_matrix(matches: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for r in matches.itertuples(index=False):
        rows[r.match_id] = {mk: settle(mk, r.fthg, r.ftag, r.hthg, r.htag) for mk in EVAL_MARKETS}
    return pd.DataFrame.from_dict(rows, orient="index", dtype=float)


def trailing_base_rates(hist: pd.DataFrame, outcomes: pd.DataFrame, targets: pd.DataFrame, window: int = 760) -> pd.DataFrame:
    h = hist.sort_values("date")
    O = outcomes.reindex(h["match_id"]).to_numpy(float)
    vals = np.nan_to_num(O)
    cnt = np.isfinite(O).astype(float)
    cs = np.vstack([np.zeros(O.shape[1]), np.cumsum(vals, axis=0)])
    cc = np.vstack([np.zeros(O.shape[1]), np.cumsum(cnt, axis=0)])
    dates = h["date"].dt.tz_convert(None).to_numpy()
    rows = []
    for r in targets.itertuples(index=False):
        idx = int(np.searchsorted(dates, r.date.tz_convert(None).to_datetime64(), "left"))
        st = max(0, idx - window)
        n = cc[idx] - cc[st]
        with np.errstate(invalid="ignore", divide="ignore"):
            rate = (cs[idx] - cs[st]) / n
        for j, mk in enumerate(outcomes.columns):
            if n[j] >= 50:
                rows.append((r.match_id, mk, float(rate[j])))
    return pd.DataFrame(rows, columns=["match_id", "market", "prob"])


def market_baseline(targets: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, odds_rows = [], []
    t = targets
    ok = t[["odds_h", "odds_d", "odds_a"]].notna().all(axis=1) & (t[["odds_h", "odds_d", "odds_a"]] > 1).all(axis=1)
    if ok.any():
        fair = devig(t.loc[ok, ["odds_h", "odds_d", "odds_a"]].to_numpy())
        for mid, (ph, pd_, pa) in zip(t.loc[ok, "match_id"], fair):
            rows += [(mid, "1X2:home", ph), (mid, "1X2:draw", pd_), (mid, "1X2:away", pa),
                     (mid, "DC:1X", ph + pd_), (mid, "DC:X2", pd_ + pa), (mid, "DC:12", ph + pa)]
    ok2 = t[["odds_o25", "odds_u25"]].notna().all(axis=1) & (t[["odds_o25", "odds_u25"]] > 1).all(axis=1)
    if ok2.any():
        fair = devig(t.loc[ok2, ["odds_o25", "odds_u25"]].to_numpy())
        for mid, (po, pu) in zip(t.loc[ok2, "match_id"], fair):
            rows += [(mid, "OU:over_2.5", po), (mid, "OU:under_2.5", pu)]
    for r in t.itertuples(index=False):
        for mk, o, c in (("1X2:home", r.odds_h, r.close_h), ("1X2:draw", r.odds_d, r.close_d), ("1X2:away", r.odds_a, r.close_a),
                         ("OU:over_2.5", r.odds_o25, r.close_o25), ("OU:under_2.5", r.odds_u25, r.close_u25)):
            if pd.notna(o) and o > 1:
                odds_rows.append((r.match_id, mk, float(o), float(c) if pd.notna(c) else np.nan))
    return (pd.DataFrame(rows, columns=["match_id", "market", "prob"]),
            pd.DataFrame(odds_rows, columns=["match_id", "market", "open", "close"]))


def run(league_code: str, history: pd.DataFrame, test_start: str | pd.Timestamp, test_end=None,
        refit_days: int = 7, ml_refit_days: int = 28, use_ml: bool = True, val_fraction: float = 0.4,
        save_artefacts: bool = True, progress=None) -> BT.BacktestResult:
    t0 = time.time()
    lg = config.FOOTBALL_LEAGUES[league_code]
    start = pd.Timestamp(test_start, tz="UTC") if pd.Timestamp(test_start).tzinfo is None else pd.Timestamp(test_start)
    end = (pd.Timestamp(test_end, tz="UTC") if test_end is not None else history["date"].max() + pd.Timedelta(days=1))
    hist = history.sort_values("date").reset_index(drop=True)
    # fresh engine: never reuse live artefacts (they were fitted on later data)
    eng = FootballEngine(league_code, hist, use_ml, ensemble=Ensemble(config.FOOTBALL_MODEL_FAMILIES),
                         calibrators=MarketCalibrators())
    feats = eng.compute_features() if use_ml else None
    own = hist[(hist["league"].astype(str) == lg.model_key) | (hist["league"].astype(str) == league_code)]
    if lg.is_cup and lg.espn_slug:
        own = hist[hist["league"].astype(str) == lg.espn_slug]
    targets = own[(own["status"] == "final") & own["fthg"].notna() & (own["date"] >= start) & (own["date"] < end)]
    if targets.empty:
        raise ValueError("no completed matches in the requested test period")
    rows = []
    t = start
    last_ml = None
    eval_set = set(EVAL_MARKETS)
    while t < end:
        t_next = t + pd.Timedelta(days=refit_days)
        window = targets[(targets["date"] >= t) & (targets["date"] < t_next)]
        if not window.empty:
            fit_ml = use_ml and (last_ml is None or (t - last_ml).days >= ml_refit_days)
            eng.fit(t, fit_ml=fit_ml)
            if fit_ml:
                last_ml = t
            for m in eng.ml:
                if not getattr(m, "_failed", True):
                    m.prime(feats.loc[window["match_id"]])
            for _, row in window.iterrows():
                fr = feats.loc[[row["match_id"]]] if feats is not None else None
                for o in eng.model_outputs(row, fr):
                    if not o.available:
                        continue
                    for mk, p in o.markets.items():
                        if mk in eval_set:
                            rows.append((row["match_id"], row["date"], str(row["season"]), o.model, mk, float(p)))
            if progress:
                progress(min(1.0, (t - start) / (end - start)))
        t = t_next
    P = pd.DataFrame(rows, columns=["match_id", "date", "period", "model", "market", "prob"])
    outcomes = outcome_matrix(own[own["status"] == "final"].dropna(subset=["fthg", "ftag"]))
    long_out = outcomes.stack(future_stack=True).rename("outcome").reset_index().rename(columns={"level_0": "match_id", "level_1": "market"})
    P = P.merge(long_out, on=["match_id", "market"], how="left")
    base = trailing_base_rates(own[own["status"] == "final"], outcomes, targets)
    mprobs, odds = market_baseline(targets)
    res = BT.BacktestResult("football", league_code, P, info={
        "generated_at": datetime.now(timezone.utc).isoformat(), "start": str(start.date()), "end": str(end.date()),
        "refit_days": refit_days, "ml_refit_days": ml_refit_days if use_ml else None,
        "history_rows": len(hist), "data_sources": sorted(set(hist["source"].dropna())),
    })
    res = BT.finalize(res, config.FOOTBALL_MODEL_FAMILIES, KEY_MARKETS, base, mprobs, odds, val_fraction)
    res.info["runtime_s"] = round(time.time() - t0, 1)
    if save_artefacts:
        save_live_artefacts(res, league_code)
    return res


def save_live_artefacts(res: BT.BacktestResult, league_code: str) -> None:
    """Weights/correlations/calibrators for live predictions, refitted on the
    complete backtest period (which precedes any future fixture)."""
    P = res.predictions
    raw_models = [m for m in P["model"].unique() if m in config.FOOTBALL_MODEL_FAMILIES]
    Ens = Ensemble(config.FOOTBALL_MODEL_FAMILIES, res.weights, res.correlations)
    Ens.save(artefact_path(league_code, "ensemble.json"))
    ew = P[P["model"] == "ensemble_weighted"]
    MarketCalibrators().fit(ew).save(artefact_path(league_code, "calibration.pkl"))
    prof = BT.performance_profile(res)
    prof["models"] = raw_models
    artefact_path(league_code, "performance.json").write_text(json.dumps(prof, indent=1, default=str))
