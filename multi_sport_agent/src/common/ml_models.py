"""Shared machine-learning classifiers / regressors (sport-agnostic).

Algorithms: logistic regression, random forest, XGBoost, LightGBM.
Hyper-parameters are deliberately conservative (shallow trees, strong
regularisation): sports outcomes are noisy and over-fitting produces
over-confident probabilities, which is the failure mode we most want to
avoid. All training is done by callers on data strictly before the
prediction date.
"""
from __future__ import annotations

import logging
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import config

log = logging.getLogger(__name__)

try:
    from xgboost import XGBClassifier, XGBRegressor
except Exception:  # pragma: no cover
    XGBClassifier = XGBRegressor = None
try:
    from lightgbm import LGBMClassifier, LGBMRegressor
except Exception:  # pragma: no cover
    LGBMClassifier = LGBMRegressor = None

ALGORITHMS = ["logistic", "random_forest", "xgboost", "lightgbm"]


def available_algorithms() -> list[str]:
    out = ["logistic", "random_forest"]
    if XGBClassifier is not None:
        out.append("xgboost")
    if LGBMClassifier is not None:
        out.append("lightgbm")
    return out


def make_classifier(algo: str, n_classes: int):
    seed = config.RANDOM_SEED
    if algo == "logistic":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             LogisticRegression(C=0.1, max_iter=2000))
    if algo == "random_forest":
        return make_pipeline(SimpleImputer(strategy="median"),
                             RandomForestClassifier(n_estimators=200, max_depth=6, min_samples_leaf=25,
                                                    max_features="sqrt", n_jobs=-1, random_state=seed))
    if algo == "xgboost":
        kw = dict(n_estimators=250, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.7,
                  min_child_weight=10, reg_lambda=5.0, random_state=seed, n_jobs=4, verbosity=0)
        if n_classes > 2:
            return XGBClassifier(objective="multi:softprob", num_class=n_classes, eval_metric="mlogloss", **kw)
        return XGBClassifier(objective="binary:logistic", eval_metric="logloss", **kw)
    if algo == "lightgbm":
        return LGBMClassifier(n_estimators=250, num_leaves=8, max_depth=3, learning_rate=0.03, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.7, min_child_samples=40, reg_lambda=5.0,
                              random_state=seed, verbose=-1, n_jobs=4)
    raise ValueError(algo)


def make_regressor(algo: str):
    seed = config.RANDOM_SEED
    if algo == "logistic":  # linear counterpart for continuous targets
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10.0))
    if algo == "random_forest":
        return make_pipeline(SimpleImputer(strategy="median"),
                             RandomForestRegressor(n_estimators=300, max_depth=6, min_samples_leaf=25,
                                                   max_features=0.5, n_jobs=-1, random_state=seed))
    if algo == "xgboost":
        return XGBRegressor(n_estimators=250, max_depth=3, learning_rate=0.03, subsample=0.8, colsample_bytree=0.7,
                            min_child_weight=10, reg_lambda=5.0, random_state=seed, n_jobs=4, verbosity=0)
    if algo == "lightgbm":
        return LGBMRegressor(n_estimators=250, num_leaves=8, max_depth=3, learning_rate=0.03, subsample=0.8,
                             subsample_freq=1, colsample_bytree=0.7, min_child_samples=40, reg_lambda=5.0,
                             random_state=seed, verbose=-1, n_jobs=4)
    raise ValueError(algo)


def _single_thread(model) -> None:
    est = model.steps[-1][1] if hasattr(model, "steps") else model
    for attr in ("n_jobs",):
        if hasattr(est, attr):
            try:
                est.set_params(**{attr: 1})
            except ValueError:
                pass


@dataclass
class TargetSpec:
    name: str
    kind: str  # "binary" | "multiclass" | "regression"


@dataclass
class MLSuite:
    """One algorithm trained on several targets with a shared feature list."""
    algo: str
    feature_cols: list[str]
    targets: list[TargetSpec]
    min_train: int = 300
    models: dict = field(default_factory=dict)
    classes: dict = field(default_factory=dict)
    resid_sd: dict = field(default_factory=dict)
    n_train: int = 0

    def fit(self, X: pd.DataFrame, y: pd.DataFrame) -> "MLSuite":
        X = X[self.feature_cols].astype(float)
        self.n_train = len(X)
        if len(X) < self.min_train:
            raise ValueError(f"only {len(X)} training rows (< {self.min_train})")
        for t in self.targets:
            yt = y[t.name]
            mask = yt.notna().to_numpy()
            Xt, yt = X[mask], yt[mask]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if t.kind == "regression":
                    # residual spread measured out-of-sample on the latest 20%
                    # (rows are chronological), then refit on everything
                    k = int(len(Xt) * 0.8)
                    probe = make_regressor(self.algo).fit(Xt.iloc[:k], yt.iloc[:k].astype(float))
                    resid = yt.iloc[k:].astype(float) - probe.predict(Xt.iloc[k:])
                    self.resid_sd[t.name] = float(np.std(resid))
                    m = make_regressor(self.algo)
                    m.fit(Xt, yt.astype(float))
                else:
                    classes = np.sort(yt.astype(int).unique())
                    enc = {c: i for i, c in enumerate(classes)}
                    m = make_classifier(self.algo, len(classes))
                    m.fit(Xt, yt.astype(int).map(enc))
                    self.classes[t.name] = list(classes)
            _single_thread(m)  # parallel training, but per-row prediction is faster single-threaded
            self.models[t.name] = m
        return self

    def predict(self, X: pd.DataFrame) -> dict[str, np.ndarray]:
        X = X[self.feature_cols].astype(float)
        out = {}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for t in self.targets:
                m = self.models.get(t.name)
                if m is None:
                    continue
                out[t.name] = m.predict(X) if t.kind == "regression" else m.predict_proba(X)
        return out
