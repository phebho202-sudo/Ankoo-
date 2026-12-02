"""Basketball walk-forward backtest.

Line markets are evaluated at *reference lines known before tip-off* that
are identical for every model: the league's trailing average total, home
margin and first-half total (rounded to .5). This tests whether each
model's distribution of totals/margins is calibrated, without needing
historical bookmaker lines (not freely available – ROI/CLV for basketball
therefore requires a historical odds subscription and is reported as such).
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import config
from src.basketball.markets import settle
from src.basketball.predictions import BasketballEngine, artefact_path
from src.common import backtesting as BT
from src.common.ensemble import Ensemble
from src.common.probability_calibration import MarketCalibrators

KEY_MARKETS = ["ML:home", "ML:away", "SPREAD:home_ref", "TOTAL:over_ref", "TOTAL:under_ref", "1H_ML:home",
               "1H_ML:away", "Q1_ML:home", "1H_TOTAL:over_ref", "TEAM_TOTAL:home_over_ref"]


def _ref(x: float) -> float:
    return float(np.floor(x) + 0.5)


def run(league_code: str, history: pd.DataFrame, test_start, test_end=None, refit_days: int = 7,
        ml_refit_days: int = 28, use_ml: bool = True, val_fraction: float = 0.4, save_artefacts: bool = True,
        progress=None) -> BT.BacktestResult:
    t0 = time.time()
    start = pd.Timestamp(test_start, tz="UTC") if pd.Timestamp(test_start).tzinfo is None else pd.Timestamp(test_start)
    eng = BasketballEngine(league_code, history, use_ml, ensemble=Ensemble(config.BASKETBALL_MODEL_FAMILIES),
                           calibrators=MarketCalibrators())
    hist = eng.history
    end = pd.Timestamp(test_end, tz="UTC") if test_end is not None else hist["date"].max() + pd.Timedelta(days=1)
    feats = eng.compute_features()
    targets = hist[(hist["status"] == "final") & hist["home_pts"].notna() & (hist["date"] >= start) & (hist["date"] < end)]
    if targets.empty:
        raise ValueError("no completed games in the requested test period")
    rows, reg = [], []
    t, last_ml = start, None
    while t < end:
        t_next = t + pd.Timedelta(days=refit_days)
        win = targets[(targets["date"] >= t) & (targets["date"] < t_next)]
        if not win.empty:
            fit_ml = use_ml and (last_ml is None or (t - last_ml).days >= ml_refit_days)
            eng.fit(t, fit_ml=fit_ml)
            if fit_ml:
                last_ml = t
            for m in eng.ml:
                if not getattr(m, "_failed", True):
                    m.prime(feats.loc[win["game_id"]])
            for _, row in win.iterrows():
                fr = feats.loc[[row["game_id"]]]
                f = fr.iloc[0]
                if pd.isna(f.get("lg_total_trailing")):
                    continue
                L_tot = _ref(f["lg_total_trailing"])
                L_spr = -_ref(f["lg_home_margin_trailing"])
                L_h1 = _ref(f["lg_h1_total_trailing"]) if pd.notna(f.get("lg_h1_total_trailing")) else None
                L_team = _ref((f["lg_total_trailing"] + f["lg_home_margin_trailing"]) / 2)
                lines = {"spread": [L_spr], "total": [L_tot], "team": {"home": [L_team], "away": [L_team]},
                         "h1_total": [L_h1] if L_h1 else None}
                mapping = {"ML:home": "ML:home", "ML:away": "ML:away", f"SPREAD:home_{L_spr:+.1f}": "SPREAD:home_ref",
                           f"TOTAL:over_{L_tot}": "TOTAL:over_ref", f"TOTAL:under_{L_tot}": "TOTAL:under_ref",
                           "1H_ML:home": "1H_ML:home", "1H_ML:draw": "1H_ML:draw", "1H_ML:away": "1H_ML:away",
                           "Q1_ML:home": "Q1_ML:home", "Q1_ML:draw": "Q1_ML:draw", "Q1_ML:away": "Q1_ML:away",
                           f"TEAM_TOTAL:home_over_{L_team}": "TEAM_TOTAL:home_over_ref"}
                if L_h1:
                    mapping[f"1H_TOTAL:over_{L_h1}"] = "1H_TOTAL:over_ref"
                res_row = row.to_dict()
                outcomes = {g: settle(k, res_row) for k, g in mapping.items()}
                for o in eng.model_outputs(row, fr, lines):
                    if not o.available:
                        continue
                    for k, g in mapping.items():
                        if k in o.markets and outcomes[g] is not None:
                            rows.append((row["game_id"], row["date"], str(row["season"]), o.model, g, float(o.markets[k]), outcomes[g]))
                    if "exp_margin" in o.expected:
                        reg.append((row["game_id"], row["date"], o.model, o.expected["exp_margin"], o.expected.get("exp_total"),
                                    row["home_pts"] - row["away_pts"], row["home_pts"] + row["away_pts"]))
            if progress:
                progress(min(1.0, (t - start) / (end - start)))
        t = t_next
    P = pd.DataFrame(rows, columns=["match_id", "date", "period", "model", "market", "prob", "outcome"])
    # base rate: trailing frequency of each generic outcome (known pre-game)
    P = P.sort_values("date")
    first = P.drop_duplicates(["match_id", "market"])[["match_id", "date", "market", "outcome"]].sort_values("date")
    first["prob"] = first.groupby("market")["outcome"].transform(lambda s: s.shift(1).rolling(400, min_periods=50).mean())
    base = first.dropna(subset=["prob"])[["match_id", "market", "prob"]]
    res = BT.BacktestResult("basketball", league_code, P, info={
        "generated_at": datetime.now(timezone.utc).isoformat(), "start": str(start.date()), "end": str(end.date()),
        "refit_days": refit_days, "ml_refit_days": ml_refit_days if use_ml else None,
        "reference_lines": "league trailing averages (300 games), rounded to .5",
        "odds_note": "historical basketball odds not available from free sources: ROI/CLV not computed",
        "possessions": eng.poss_note,
    })
    # (outcomes for base_rate rows that pre-date the 50-game warm-up are dropped)
    res = BT.finalize(res, config.BASKETBALL_MODEL_FAMILIES, KEY_MARKETS, base, pd.DataFrame(columns=["match_id", "market", "prob"]),
                      pd.DataFrame(columns=["match_id", "market", "open", "close"]), val_fraction)
    R = pd.DataFrame(reg, columns=["game_id", "date", "model", "pred_margin", "pred_total", "margin", "total"])
    cut = pd.Timestamp(res.info["test_start"], tz="UTC")
    RT = R[R["date"] >= cut]
    res.info["regression_test"] = {
        m: {"margin_mae": float((g["pred_margin"] - g["margin"]).abs().mean()),
            "total_mae": float((g["pred_total"] - g["total"]).abs().mean()) if g["pred_total"].notna().any() else None,
            "n": int(len(g))}
        for m, g in RT.groupby("model")}
    res.info["runtime_s"] = round(time.time() - t0, 1)
    if save_artefacts:
        Ensemble(config.BASKETBALL_MODEL_FAMILIES, res.weights, res.correlations).save(artefact_path(league_code, "ensemble.json"))
        ew = res.predictions[res.predictions["model"] == "ensemble_weighted"]
        MarketCalibrators().fit(ew[ew["market"].str.contains("ML:")]).save(artefact_path(league_code, "calibration.pkl"))
        prof = BT.performance_profile(res)
        prof["regression_test"] = res.info["regression_test"]
        artefact_path(league_code, "performance.json").write_text(json.dumps(prof, indent=1, default=str))
    return res
