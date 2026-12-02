"""Walk-forward backtesting (no look-ahead).

Protocol
--------
1. Chronological walk-forward: at each refit date t, every model is fitted
   using only matches that finished before t, then predicts the matches in
   [t, t + refit_days). Pre-match features are computed as-of kick-off.
2. The predicted period is split chronologically into a VALIDATION part
   (first ``val_fraction``) and a TEST part (the rest).
   * Ensemble weights, probability calibrators and model correlations are
     learned on VALIDATION only and evaluated on TEST.
3. Baselines on exactly the same matches:
   * base_rate – the league's historical frequency of the outcome (trailing,
     known before kick-off);
   * market – bookmaker opening prices with the margin removed (only where
     prices exist).
4. Betting simulation uses *opening* prices (available pre-match); closing
   prices are only used to measure closing-line value (CLV).
5. Artefacts saved for live use (weights, calibrators, reliability tables)
   are refitted on the whole backtest period, which lies entirely before
   any future prediction.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import config
from src.common import metrics as M
from src.common.ensemble import Ensemble, weights_from_scores
from src.common.probability_calibration import MarketCalibrators
from src.common.types import ModelOutput

log = logging.getLogger(__name__)

CONF_BUCKETS = [(0.60, 0.65), (0.65, 0.75), (0.75, 0.85), (0.85, 1.0001)]


@dataclass
class BacktestResult:
    sport: str
    league: str
    predictions: pd.DataFrame          # match_id, date, period, split, model, market, prob, outcome
    summary: pd.DataFrame = field(default_factory=pd.DataFrame)
    by_period: pd.DataFrame = field(default_factory=pd.DataFrame)
    by_group: pd.DataFrame = field(default_factory=pd.DataFrame)
    calibration: pd.DataFrame = field(default_factory=pd.DataFrame)
    buckets: pd.DataFrame = field(default_factory=pd.DataFrame)
    betting: pd.DataFrame = field(default_factory=pd.DataFrame)
    weights: dict = field(default_factory=dict)
    correlations: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)

    def headline(self) -> pd.DataFrame:
        """Pooled metrics over the markets that *every* statistical model and
        both ensembles produced (so the comparison is like-for-like)."""
        s = self.summary
        if s.empty:
            return s
        models = [m for m in s["model"].unique() if m != "bookmaker"]
        shared = [mk for mk, g in s.groupby("market") if set(models) <= set(g["model"])]
        s = s[s["market"].isin(shared) & (s["model"] != "bookmaker")]
        return (s.groupby("model")[["n", "brier", "log_loss", "accuracy", "ece"]]
                .apply(lambda g: pd.Series({"markets": len(g), "n": g["n"].sum(),
                                            "brier": np.average(g["brier"], weights=g["n"]),
                                            "log_loss": np.average(g["log_loss"], weights=g["n"]),
                                            "accuracy": np.average(g["accuracy"], weights=g["n"])}))
                .sort_values("brier"))

    def save(self, out_dir: Path) -> Path:
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = f"{self.sport}_{self.league}"
        self.predictions.to_csv(out_dir / f"{stem}_predictions.csv.gz", index=False, compression="gzip")
        for name in ("summary", "by_period", "by_group", "calibration", "buckets", "betting"):
            getattr(self, name).to_csv(out_dir / f"{stem}_{name}.csv", index=False)
        (out_dir / f"{stem}_info.json").write_text(json.dumps(
            {"info": self.info, "weights": self.weights, "correlations": self.correlations}, indent=1, default=str))
        (out_dir / f"{stem}_report.md").write_text(self.markdown())
        return out_dir

    def markdown(self) -> str:
        i = self.info
        lines = [f"# Backtest – {self.sport} / {self.league}", "",
                 f"* Generated: {i.get('generated_at')}",
                 f"* Predicted period: {i.get('start')} → {i.get('end')} ({i.get('n_matches')} matches)",
                 f"* Validation (weights/calibration learned): {i.get('val_start')} → {i.get('val_end')}",
                 f"* Test (reported below): {i.get('test_start')} → {i.get('test_end')}",
                 f"* Refit every {i.get('refit_days')} days (ML every {i.get('ml_refit_days')} days); no look-ahead.",
                 "", "## Headline (TEST period; markets produced by every model, pooled)", "",
                 _md(self.headline().reset_index()), "",
                 "## Key markets (TEST period)", "",
                 _md(self.by_group), "",
                 "## Confidence buckets – calibrated ensemble (TEST period)", "",
                 "Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval",
                 "is at or above the band's lower edge.", "", _md(self.buckets), "",
                 "## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)", "",
                 _md(self.betting), "",
                 "## By period (calibrated ensemble vs baselines)", "", _md(self.by_period), ""]
        return "\n".join(lines)


def _md(df: pd.DataFrame) -> str:
    if df is None or df.empty:
        return "_no data_"
    d = df.copy()
    for c in d.columns:
        if d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v:.4f}" if abs(v) < 10 else f"{v:.1f}")
    cols = list(d.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


# ----------------------------------------------------------------------------
# generic evaluation once predictions + outcomes exist
# ----------------------------------------------------------------------------
def market_group(mk: str) -> str:
    return mk.split(":")[0]


def finalize(result: BacktestResult, families: dict[str, str], key_markets: list[str],
             base_rate: pd.DataFrame, market_probs: pd.DataFrame, odds: pd.DataFrame,
             val_fraction: float = 0.4) -> BacktestResult:
    """Learn weights/calibration on validation, evaluate on test.

    base_rate / market_probs: long frames (match_id, market, prob).
    odds: (match_id, market, open, close) decimal prices for betting sim."""
    P = result.predictions
    P = P[P["outcome"].notna()].copy()
    dates = np.sort(P["date"].unique())
    cut = dates[int(len(dates) * val_fraction)] if len(dates) > 5 else dates[-1]
    P["split"] = np.where(P["date"] < cut, "validation", "test")
    models = sorted(P["model"].unique())

    # ---------------- weights from validation log loss on markets all models share
    val = P[P["split"] == "validation"]
    shared = [m for m in key_markets if val[val["market"] == m]["model"].nunique() == len(models)]
    scores = {}
    for mname, g in val[val["market"].isin(shared or key_markets)].groupby("model"):
        b = g[g["outcome"] != 0.5]
        scores[mname] = M.log_loss(b["prob"], b["outcome"])
    weights = weights_from_scores(scores)
    # correlations of model predictions (validation)
    piv = val.pivot_table(index=["match_id", "market"], columns="model", values="prob")
    corr = piv.corr(min_periods=50).round(3)
    corr_d = {a: {b: float(corr.loc[a, b]) for b in corr.columns if pd.notna(corr.loc[a, b])} for a in corr.index}

    # ---------------- ensembles for all rows
    ens_eq = Ensemble(families, {}, corr_d)
    ens_w = Ensemble(families, weights, corr_d)
    rows = []
    for (mid, date, period), g in P.groupby(["match_id", "date", "period"], sort=False):
        outs = [ModelOutput(m, families.get(m, m), dict(zip(gg["market"], gg["prob"]))) for m, gg in g.groupby("model")]
        for name, ens in (("ensemble_equal", ens_eq), ("ensemble_weighted", ens_w)):
            for mk, c in ens.combine(outs).items():
                rows.append((mid, date, period, name, mk, c.probability, c.family_sd))
    E = pd.DataFrame(rows, columns=["match_id", "date", "period", "model", "market", "prob", "family_sd"])
    out_map = P.drop_duplicates(["match_id", "market"]).set_index(["match_id", "market"])["outcome"]
    E["outcome"] = out_map.reindex(pd.MultiIndex.from_frame(E[["match_id", "market"]])).to_numpy()
    E["split"] = np.where(E["date"] < cut, "validation", "test")

    # ---------------- calibration learned on validation, applied to test
    cal = MarketCalibrators().fit(E[(E["model"] == "ensemble_weighted") & (E["split"] == "validation")])
    C = E[E["model"] == "ensemble_weighted"].copy()
    C["model"] = "ensemble_calibrated"
    C["prob"] = [cal.apply(m, p)[0] for m, p in zip(C["market"], C["prob"])]
    C = _renormalise_frame(C)
    # baselines
    meta = P.drop_duplicates(["match_id", "market"])[["match_id", "date", "period", "market", "outcome", "split"]]
    B = meta.merge(base_rate, on=["match_id", "market"], how="inner").assign(model="base_rate")
    MK = meta.merge(market_probs, on=["match_id", "market"], how="inner").assign(model="bookmaker")
    parts = [x for x in (P, E.drop(columns="family_sd"), C.drop(columns="family_sd"), B, MK) if not x.empty]
    ALL = pd.concat(parts, ignore_index=True)
    ALL["prob"] = pd.to_numeric(ALL["prob"], errors="coerce").astype(float)
    ALL["outcome"] = pd.to_numeric(ALL["outcome"], errors="coerce").astype(float)
    result.predictions = ALL

    # ---------------- metrics on TEST
    T = ALL[(ALL["split"] == "test") & (ALL["outcome"] != 0.5)]
    summ = []
    for (model, mk), g in T.groupby(["model", "market"]):
        s = M.summarise_binary(g["prob"], g["outcome"])
        if s.get("n", 0) >= 20:
            summ.append({"model": model, "market": mk, **s})
    result.summary = pd.DataFrame(summ)
    # key markets comparison table
    kg = T[T["market"].isin(key_markets)]
    piv_rows = []
    for mk, g in kg.groupby("market"):
        rec = {"market": mk}
        for model, gg in g.groupby("model"):
            rec[model] = M.brier(gg["prob"], gg["outcome"])
        rec["n"] = int(g[g["model"] == "ensemble_calibrated"].shape[0])
        piv_rows.append(rec)
    by_group = pd.DataFrame(piv_rows)
    if not by_group.empty:
        front = ["market", "n", "ensemble_calibrated", "ensemble_weighted", "bookmaker", "base_rate"]
        cols = [c for c in front if c in by_group.columns] + [c for c in by_group.columns if c not in front]
        by_group = by_group[cols]
        by_group.insert(1, "metric", "brier (lower=better)")
    result.by_group = by_group
    # by period
    per = []
    for (period, model), g in ALL[(ALL["split"] == "test") & ALL["model"].isin(["ensemble_calibrated", "ensemble_weighted", "base_rate", "bookmaker"])
                                  & ALL["market"].isin(key_markets) & (ALL["outcome"] != 0.5)].groupby(["period", "model"]):
        per.append({"period": period, "model": model, **M.summarise_binary(g["prob"], g["outcome"])})
    result.by_period = pd.DataFrame(per)
    # calibration + confidence buckets (calibrated ensemble, all markets except correct score)
    ce = T[(T["model"] == "ensemble_calibrated") & ~T["market"].str.startswith("CS:")]
    result.calibration = M.calibration_table(ce["prob"], ce["outcome"]) if len(ce) else pd.DataFrame()
    result.buckets = bucket_table(ce)
    # betting with opening prices
    result.betting = betting_table(ALL[ALL["split"] == "test"], odds)
    result.weights, result.correlations = weights, corr_d
    result.info.update({
        "val_start": str(pd.Timestamp(dates[0]).date()), "val_end": str(pd.Timestamp(cut).date()),
        "test_start": str(pd.Timestamp(cut).date()), "test_end": str(pd.Timestamp(dates[-1]).date()),
        "n_matches": int(P["match_id"].nunique()), "models": models, "validation_logloss": scores,
    })
    return result


def _renormalise_frame(C: pd.DataFrame) -> pd.DataFrame:
    from src.common.ensemble import EXCLUSIVE_GROUPS
    C = C.copy()
    grp = C["market"].str.split(":").str[0]
    for g, sels in EXCLUSIVE_GROUPS.items():
        m = grp == g
        if not m.any():
            continue
        sub = C[m]
        full = sub.groupby("match_id")["market"].transform("size") == len(sels)
        tot = sub.groupby("match_id")["prob"].transform("sum")
        idx = sub.index[full.to_numpy()]
        C.loc[idx, "prob"] = (sub.loc[idx, "prob"] / tot.loc[idx]).to_numpy()
    return C


def bucket_table(df: pd.DataFrame, by_group: bool = False) -> pd.DataFrame:
    rows = []
    keys = ["market_group"] if by_group else []
    d = df.copy()
    d["market_group"] = d["market"].map(market_group)
    groups = d.groupby(keys) if keys else [((), d)]
    for gk, g in groups:
        for lo, hi in CONF_BUCKETS:
            b = g[(g["prob"] >= lo) & (g["prob"] < hi)]
            n = len(b)
            if n == 0:
                rows.append({**({"market_group": gk[0] if isinstance(gk, tuple) else gk} if keys else {}),
                             "bucket": f"{lo:.2f}-{min(hi, 1):.2f}", "n": 0})
                continue
            hit = float(b["outcome"].mean())
            z = 1.645
            denom = 1 + z ** 2 / n
            centre = (hit + z ** 2 / (2 * n)) / denom
            half = z * np.sqrt(hit * (1 - hit) / n + z ** 2 / (4 * n * n)) / denom
            rows.append({**({"market_group": gk[0] if isinstance(gk, tuple) else gk} if keys else {}),
                         "bucket": f"{lo:.2f}-{min(hi, 1):.2f}", "n": n, "mean_pred": float(b["prob"].mean()),
                         "hit_rate": hit, "hit_lo90": centre - half, "hit_hi90": centre + half,
                         "supported": bool(centre - half >= lo)})
    return pd.DataFrame(rows)


def betting_table(T: pd.DataFrame, odds: pd.DataFrame) -> pd.DataFrame:
    if odds is None or odds.empty:
        return pd.DataFrame()
    rows = []
    d = T.merge(odds, on=["match_id", "market"], how="inner")
    for model in ("ensemble_calibrated", "ensemble_weighted", "dixon_coles", "xgboost", "elo", "efficiency", "base_rate"):
        g = d[d["model"] == model]
        if g.empty:
            continue
        for grp, gg in [("all", g)] + list(g.groupby(g["market"].map(market_group))):
            r = M.betting_returns(gg["prob"], gg["outcome"], gg["open"], 0.02, gg["close"])
            rows.append({"model": model, "markets": grp, **{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()}})
    out = pd.DataFrame(rows)
    if "roi_ci" in out:
        out["roi_ci90"] = out["roi_ci"].map(lambda v: f"[{v[0]:.3f}, {v[1]:.3f}]" if isinstance(v, list) and np.isfinite(v[0]) else "")
        out = out.drop(columns=["roi_ci"])
    return out


def performance_profile(result: BacktestResult) -> dict:
    """Compact, JSON-able summary used by the opportunity ranker."""
    T = result.predictions
    T = T[(T["split"] == "test") & (T["outcome"] != 0.5)] if "split" in T else T
    ce = T[T["model"] == "ensemble_calibrated"].copy()
    base = T[T["model"] == "base_rate"].set_index(["match_id", "market"])["prob"]
    prof = {"generated_at": datetime.now(timezone.utc).isoformat(), "league": result.league, "sport": result.sport,
            "test_period": [result.info.get("test_start"), result.info.get("test_end")], "markets": {}}
    for mk, g in ce.groupby("market"):
        if len(g) < 20:
            continue
        s = M.summarise_binary(g["prob"], g["outcome"])
        br = pd.to_numeric(base.reindex(pd.MultiIndex.from_frame(g[["match_id", "market"]])), errors="coerce").to_numpy(float)
        ok = np.isfinite(br)
        s["brier_skill_vs_base"] = M.brier_skill(g["prob"].to_numpy()[ok], g["outcome"].to_numpy()[ok], br[ok]) if ok.sum() > 20 else None
        prof["markets"][mk] = s
    bt = bucket_table(ce, by_group=True)
    prof["buckets_by_group"] = bt.to_dict(orient="records")
    prof["buckets_all"] = bucket_table(ce).to_dict(orient="records")
    return prof
