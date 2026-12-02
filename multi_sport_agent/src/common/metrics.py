"""Forecast evaluation metrics."""
from __future__ import annotations

import numpy as np
import pandas as pd

EPS = 1e-12


def brier(p: np.ndarray, y: np.ndarray) -> float:
    """Binary Brier score (mean squared error of probability)."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def multiclass_brier(P: np.ndarray, Y: np.ndarray) -> float:
    """Sum over classes of squared error, averaged over events (0..2)."""
    return float(np.mean(np.sum((np.asarray(P) - np.asarray(Y)) ** 2, axis=1)))


def multiclass_log_loss(P: np.ndarray, Y: np.ndarray) -> float:
    P = np.clip(np.asarray(P, float), EPS, 1)
    return float(-np.mean(np.sum(np.asarray(Y) * np.log(P), axis=1)))


def accuracy_binary(p: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((np.asarray(p) >= 0.5) == (np.asarray(y) >= 0.5)))


def calibration_table(p: np.ndarray, y: np.ndarray, bins=(0, .1, .2, .3, .4, .5, .6, .65, .7, .75, .8, .85, .9, 1.0001)) -> pd.DataFrame:
    df = pd.DataFrame({"p": np.asarray(p, float), "y": np.asarray(y, float)})
    df["bin"] = pd.cut(df["p"], bins=bins, right=False)
    t = df.groupby("bin", observed=True).agg(n=("y", "size"), mean_pred=("p", "mean"), hit_rate=("y", "mean")).reset_index()
    t["bin"] = t["bin"].astype(str)
    # Wilson 90% interval on the observed hit rate
    z = 1.645
    n = t["n"].clip(lower=1)
    phat = t["hit_rate"]
    denom = 1 + z ** 2 / n
    centre = (phat + z ** 2 / (2 * n)) / denom
    half = z * np.sqrt(phat * (1 - phat) / n + z ** 2 / (4 * n ** 2)) / denom
    t["hit_lo"], t["hit_hi"] = centre - half, centre + half
    return t


def ece(p: np.ndarray, y: np.ndarray, n_bins: int = 10) -> float:
    """Expected calibration error."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    edges = np.linspace(0, 1, n_bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, n_bins - 1)
    tot = 0.0
    for b in range(n_bins):
        m = idx == b
        if m.any():
            tot += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(tot)


def brier_skill(p, y, p_ref) -> float:
    b, r = brier(p, y), brier(p_ref, y)
    return float(1 - b / r) if r > 0 else float("nan")


def devig(odds: np.ndarray) -> np.ndarray:
    """Remove bookmaker margin by proportional normalisation.
    ``odds`` shape (n, k) decimal odds -> fair probabilities (n, k)."""
    inv = 1.0 / np.asarray(odds, float)
    return inv / inv.sum(axis=1, keepdims=True)


def betting_returns(p: np.ndarray, y: np.ndarray, odds: np.ndarray, min_edge: float = 0.02,
                    close_odds: np.ndarray | None = None) -> dict:
    """Flat 1-unit stakes on every selection with p*odds - 1 >= min_edge.
    ``y`` may contain 0.5 for pushes (stake returned)."""
    p, y, odds = map(lambda a: np.asarray(a, float), (p, y, odds))
    ok = np.isfinite(odds) & (odds > 1) & np.isfinite(p) & np.isfinite(y)
    edge = p * odds - 1
    bet = ok & (edge >= min_edge)
    n = int(bet.sum())
    if n == 0:
        return {"bets": 0, "roi": float("nan"), "profit": 0.0, "roi_ci": (float("nan"), float("nan")),
                "clv": float("nan"), "hit_rate": float("nan")}
    pnl = np.where(y[bet] == 0.5, 0.0, np.where(y[bet] == 1, odds[bet] - 1, -1.0))
    out = {"bets": n, "profit": float(pnl.sum()), "roi": float(pnl.mean()), "hit_rate": float((y[bet] == 1).mean()),
           "avg_odds": float(odds[bet].mean()), "roi_ci": bootstrap_ci(pnl, np.mean)}
    if close_odds is not None:
        c = np.asarray(close_odds, float)[bet]
        good = np.isfinite(c) & (c > 1)
        # CLV: price obtained vs closing price (positive = beat the close)
        out["clv"] = float(np.mean(odds[bet][good] / c[good] - 1)) if good.any() else float("nan")
        out["clv_n"] = int(good.sum())
    return out


def bootstrap_ci(x: np.ndarray, stat=np.mean, n_boot: int = 2000, alpha: float = 0.10, seed: int = 0) -> tuple[float, float]:
    x = np.asarray(x, float)
    if len(x) < 5:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n_boot, len(x)))
    vals = np.apply_along_axis(stat, 1, x[idx]) if stat is not np.mean else x[idx].mean(axis=1)
    return (float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2)))


def summarise_binary(p, y) -> dict:
    p, y = np.asarray(p, float), np.asarray(y, float)
    m = np.isfinite(p) & np.isfinite(y) & (y != 0.5)
    p, y = p[m], y[m]
    if len(p) == 0:
        return {"n": 0}
    return {"n": int(len(p)), "brier": brier(p, y), "log_loss": log_loss(p, y), "accuracy": accuracy_binary(p, y),
            "ece": ece(p, y), "mean_pred": float(p.mean()), "hit_rate": float(y.mean())}
