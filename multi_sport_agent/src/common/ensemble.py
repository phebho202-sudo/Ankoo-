"""Ensembling and multi-model agreement analysis.

Key principle: models that share inputs and assumptions (e.g. Poisson and
Dixon-Coles, or three tree/linear learners on the same features) are *not*
independent confirmations. We therefore

1. average models inside a family first (one vote per family),
2. measure disagreement between family means,
3. estimate the effective number of independent models
       n_eff = n^2 / sum_ij rho_ij
   from the correlation of the models' historical predictions (measured in
   backtests; conservative defaults otherwise).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np

import config
from src.common.types import ModelOutput

DEFAULT_CORR_SAME_FAMILY = 0.92
DEFAULT_CORR_CROSS_FAMILY = 0.70

# groups whose selections must sum to one
EXCLUSIVE_GROUPS = {"1X2": ["home", "draw", "away"], "HT": ["home", "draw", "away"],
                    "ML": ["home", "away"], "1H_ML": ["home", "draw", "away"], "Q1_ML": ["home", "draw", "away"]}


@dataclass
class MarketConsensus:
    market: str
    probability: float
    model_probs: dict[str, float]
    family_probs: dict[str, float]
    family_sd: float           # disagreement between families
    model_range: float         # max - min across all models
    n_models: int
    n_families: int
    n_eff: float               # effective number of independent models
    interval: tuple[float, float] | None = None
    calibrated: bool = False

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["interval"] = list(self.interval) if self.interval else None
        return d


@dataclass
class Ensemble:
    families: dict[str, str]
    weights: dict[str, float] = field(default_factory=dict)          # model -> weight
    correlations: dict[str, dict[str, float]] = field(default_factory=dict)
    exclude: tuple[str, ...] = ("monte_carlo",)                       # derived, not independent

    def corr(self, a: str, b: str) -> float:
        if a == b:
            return 1.0
        c = self.correlations.get(a, {}).get(b)
        if c is not None and np.isfinite(c):
            return float(np.clip(c, 0.0, 1.0))
        return DEFAULT_CORR_SAME_FAMILY if self.families.get(a) == self.families.get(b) else DEFAULT_CORR_CROSS_FAMILY

    def n_eff(self, models: list[str]) -> float:
        n = len(models)
        if n == 0:
            return 0.0
        s = sum(self.corr(a, b) for a in models for b in models)
        return float(n * n / s)

    def combine(self, outputs: list[ModelOutput]) -> dict[str, MarketConsensus]:
        outs = [o for o in outputs if o.available and o.model not in self.exclude]
        markets = sorted({k for o in outs for k in o.markets})
        result: dict[str, MarketConsensus] = {}
        for mk in markets:
            probs = {o.model: float(o.markets[mk]) for o in outs if mk in o.markets and np.isfinite(o.markets[mk])}
            if not probs:
                continue
            fam: dict[str, list[tuple[float, float]]] = {}
            for m, p in probs.items():
                fam.setdefault(self.families.get(m, m), []).append((p, self.weights.get(m, 1.0)))
            fam_probs = {f: float(np.average([p for p, _ in v], weights=[w for _, w in v])) for f, v in fam.items()}
            fam_w = {f: float(sum(w for _, w in v)) for f, v in fam.items()}
            # one vote per family, scaled by (normalised) learned weights
            fw = np.array([fam_w[f] / len(fam[f]) for f in fam_probs])
            p = float(np.average(list(fam_probs.values()), weights=fw))
            vals = list(probs.values())
            result[mk] = MarketConsensus(
                market=mk, probability=p, model_probs=probs, family_probs=fam_probs,
                family_sd=float(np.std(list(fam_probs.values()))) if len(fam_probs) > 1 else float("nan"),
                model_range=float(max(vals) - min(vals)), n_models=len(probs), n_families=len(fam_probs),
                n_eff=self.n_eff(list(probs)),
            )
        _renormalise(result)
        return result

    # ----------------------------------------------------------- persistence
    def save(self, path) -> None:
        with open(path, "w") as f:
            json.dump({"weights": self.weights, "correlations": self.correlations}, f, indent=1)

    @classmethod
    def load(cls, path, families: dict[str, str]) -> "Ensemble":
        try:
            with open(path) as f:
                d = json.load(f)
            return cls(families, d.get("weights", {}), d.get("correlations", {}))
        except (FileNotFoundError, json.JSONDecodeError):
            return cls(families)


def renormalise(result: dict[str, MarketConsensus]) -> None:
    """Public alias used after calibration."""
    _renormalise(result)


def centre_interval(p: float, lo: float, med: float, hi: float) -> tuple[float, float]:
    """Keep the width/shape of a simulated interval but centre it on the
    consensus probability (the simulation's own centre can differ because it
    only uses the expected-score models)."""
    return (float(min(max(p + lo - med, 0.0), p)), float(max(min(p + hi - med, 1.0), p)))


def _renormalise(result: dict[str, MarketConsensus]) -> None:
    for group, sels in EXCLUSIVE_GROUPS.items():
        keys = [f"{group}:{s}" for s in sels]
        present = [k for k in keys if k in result]
        if len(present) == len(keys):
            tot = sum(result[k].probability for k in keys)
            if tot > 0:
                for k in keys:
                    result[k].probability /= tot


def weights_from_scores(scores: dict[str, float], temperature: float = 0.02) -> dict[str, float]:
    """Softmax weights from (lower-is-better) log-loss scores on a validation
    period. Temperature keeps weights from collapsing onto one model."""
    if not scores:
        return {}
    names = list(scores)
    s = np.array([scores[n] for n in names])
    w = np.exp(-(s - s.min()) / temperature)
    w = w / w.sum() * len(w)
    return {n: float(x) for n, x in zip(names, w)}


def football_ensemble(path=None) -> Ensemble:
    return Ensemble.load(path, config.FOOTBALL_MODEL_FAMILIES) if path else Ensemble(config.FOOTBALL_MODEL_FAMILIES)


def basketball_ensemble(path=None) -> Ensemble:
    return Ensemble.load(path, config.BASKETBALL_MODEL_FAMILIES) if path else Ensemble(config.BASKETBALL_MODEL_FAMILIES)
