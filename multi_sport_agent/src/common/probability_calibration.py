"""Probability calibration.

Calibrators are fitted on an *earlier* validation period than the one they
are applied to (walk-forward), never on the evaluation data. Platt scaling
on the logit is the default: it has two parameters and is hard to over-fit.
Isotonic regression is available for large samples (>= 2,000).
"""
from __future__ import annotations

import pickle
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from src.common.metrics import calibration_table, ece

MIN_SAMPLES = 300


def _logit(p):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


@dataclass
class BinaryCalibrator:
    method: str = "platt"
    model: object = None
    n: int = 0

    def fit(self, p, y) -> "BinaryCalibrator":
        p, y = np.asarray(p, float), np.asarray(y, float)
        m = np.isfinite(p) & np.isin(y, (0.0, 1.0))
        p, y = p[m], y[m]
        self.n = len(p)
        if self.n < MIN_SAMPLES or len(np.unique(y)) < 2:
            self.model = None
            return self
        if self.method == "isotonic" and self.n >= 2000:
            self.model = IsotonicRegression(out_of_bounds="clip", y_min=0.01, y_max=0.99).fit(p, y)
        else:
            self.method = "platt"
            self.model = LogisticRegression(C=1e3).fit(_logit(p).reshape(-1, 1), y)
        return self

    @property
    def fitted(self) -> bool:
        return self.model is not None

    def transform(self, p):
        p = np.asarray(p, float)
        if self.model is None:
            return p
        if self.method == "isotonic":
            return self.model.predict(p)
        return self.model.predict_proba(_logit(p).reshape(-1, 1))[:, 1]


@dataclass
class MarketCalibrators:
    """One calibrator per market key (e.g. 'OU:over_2.5')."""
    calibrators: dict[str, BinaryCalibrator] = field(default_factory=dict)
    diagnostics: dict[str, dict] = field(default_factory=dict)

    def fit(self, preds, method: str = "platt", select: bool = True, min_gain: float = 0.0005) -> "MarketCalibrators":
        """``preds``: DataFrame with columns market, prob, outcome (and date).

        With ``select`` a calibrator is only kept if, fitted on the earliest
        70% of the rows, it lowers log loss on the latest 30% – calibration
        that does not demonstrably help out-of-sample is not applied."""
        for mk, g in preds.groupby("market"):
            g = g[g["outcome"].isin([0.0, 1.0])]
            if "date" in g.columns:
                g = g.sort_values("date")
            if len(g) < MIN_SAMPLES:
                continue
            if select:
                k = int(len(g) * 0.7)
                tr, te = g.iloc[:k], g.iloc[k:]
                c = BinaryCalibrator(method).fit(tr["prob"], tr["outcome"])
                if not c.fitted:
                    continue
                before = _ll(te["prob"], te["outcome"])
                after = _ll(c.transform(te["prob"]), te["outcome"])
                self.diagnostics[mk] = {"n": len(g), "holdout_logloss_raw": before, "holdout_logloss_cal": after,
                                        "kept": bool(after < before - min_gain)}
                if after >= before - min_gain:
                    continue
            cal = BinaryCalibrator(method).fit(g["prob"], g["outcome"])
            if cal.fitted:
                self.calibrators[mk] = cal
                self.diagnostics.setdefault(mk, {})["ece_before"] = ece(g["prob"], g["outcome"])
        return self

    def apply(self, market: str, p: float) -> tuple[float, bool]:
        cal = self.calibrators.get(market)
        if cal is None:
            return p, False
        return float(cal.transform([p])[0]), True

    def save(self, path: Path) -> None:
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @staticmethod
    def load(path: Path) -> "MarketCalibrators":
        try:
            with open(path, "rb") as f:
                obj = pickle.load(f)
            return obj if isinstance(obj, MarketCalibrators) else MarketCalibrators()
        except FileNotFoundError:
            return MarketCalibrators()
        except Exception as exc:  # e.g. pickled with another scikit-learn version
            import logging
            logging.getLogger(__name__).warning("calibrators at %s unusable (%s) – re-run the backtest; "
                                                "continuing without calibration", path, exc)
            return MarketCalibrators()


def _ll(p, y) -> float:
    p = np.clip(np.asarray(p, float), 1e-9, 1 - 1e-9)
    y = np.asarray(y, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def reliability(p, y):
    return calibration_table(p, y)
