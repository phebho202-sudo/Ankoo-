"""Football prediction engine: fits every football model on data available
before a cut-off and produces per-match, per-market consensus predictions."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd

import config
from src.common.ensemble import Ensemble, centre_interval, football_ensemble, renormalise
from src.common.monte_carlo import football_monte_carlo
from src.common.probability_calibration import MarketCalibrators
from src.common.types import MatchPrediction, ModelOutput
from src.feature_engineering.football_features import build_features
from src.football.dixon_coles import DixonColesModel
from src.football.elo import FootballElo
from src.football.markets import dixon_coles_matrix
from src.football.ml_models import FootballMLModel, all_ml_models, make_targets
from src.football.poisson import PoissonModel
from src.football.xg_model import XGModel

log = logging.getLogger(__name__)

MODELS_DIR = config.DATA_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def artefact_path(league: str, kind: str):
    return MODELS_DIR / f"football_{league}_{kind}"


class FootballEngine:
    def __init__(self, league_code: str, history: pd.DataFrame, use_ml: bool = True,
                 ensemble: Ensemble | None = None, calibrators: MarketCalibrators | None = None):
        self.league_code = league_code
        self.lg = config.FOOTBALL_LEAGUES[league_code]
        self.model_league = self.lg.model_key
        self.history = history.sort_values("date").reset_index(drop=True)
        self.use_ml = use_ml
        self.ensemble = ensemble or football_ensemble(artefact_path(league_code, "ensemble.json"))
        self.calibrators = calibrators if calibrators is not None else MarketCalibrators.load(artefact_path(league_code, "calibration.pkl"))
        self.elo = FootballElo()
        self.elo.compute(self.history)
        self.poisson = PoissonModel()
        self.dc = DixonColesModel()
        self.xg = XGModel()
        self.ml: list[FootballMLModel] = all_ml_models() if use_ml else []
        self.features: pd.DataFrame | None = None
        self.targets = make_targets(self.history)
        self.as_of: pd.Timestamp | None = None
        self.fit_notes: list[str] = []

    # ------------------------------------------------------------------ fit
    def compute_features(self, extra: pd.DataFrame | None = None) -> pd.DataFrame:
        targets = self.history if extra is None else pd.concat([self.history, extra]).drop_duplicates("match_id")
        self.features = build_features(self.history, self.elo.computed, targets)
        return self.features

    def fit(self, as_of: pd.Timestamp, fit_ml: bool = True) -> "FootballEngine":
        self.as_of = as_of
        self.fit_notes = []
        for m in (self.poisson, self.dc, self.xg, self.elo):
            try:
                m.fit(self.history, as_of)
            except ValueError as exc:
                self.fit_notes.append(f"{m.name}: not fitted ({exc})")
                setattr(m, "_failed", True)
            else:
                setattr(m, "_failed", False)
        if self.use_ml and fit_ml:
            if self.features is None:
                self.compute_features()
            for m in self.ml:
                try:
                    m.fit(self.features, self.targets, as_of)
                    m._failed = False
                except ValueError as exc:
                    m._failed = True
                    self.fit_notes.append(f"{m.name}: not trained ({exc})")
        return self

    # -------------------------------------------------------------- predict
    def model_outputs(self, row: pd.Series, feat_row: pd.DataFrame | None) -> list[ModelOutput]:
        home, away, neutral = row["home"], row["away"], bool(row.get("neutral") or False)
        lg = self.model_league if row.get("league") in (self.league_code, None) else str(row.get("league"))
        outs = []
        for m in (self.poisson, self.dc, self.xg, self.elo):
            if getattr(m, "_failed", False):
                outs.append(ModelOutput(m.name, m.family, available=False, notes=["model not fitted"]))
            else:
                outs.append(m.predict(home, away, lg, neutral))
        for m in self.ml:
            if getattr(m, "_failed", True) or feat_row is None:
                outs.append(ModelOutput(m.name, m.family, available=False, notes=["model not trained"]))
            else:
                outs.append(m.predict_row(feat_row))
        return outs

    def predict(self, fixtures: pd.DataFrame, as_of: pd.Timestamp | None = None) -> list[MatchPrediction]:
        as_of = as_of or pd.Timestamp(datetime.now(timezone.utc))
        if self.as_of is None or self.as_of != as_of:
            self.fit(as_of)
        feats = build_features(self.history, self.elo.computed, fixtures) if self.use_ml else None
        preds = []
        for _, row in fixtures.iterrows():
            fr = feats.loc[[row["match_id"]]] if feats is not None and row["match_id"] in feats.index else None
            outs = self.model_outputs(row, fr)
            preds.append(self.assemble(row, outs))
        return preds

    def assemble(self, row: pd.Series, outs: list[ModelOutput]) -> MatchPrediction:
        notes = list(self.fit_notes)
        for o in outs:
            notes += [f"{o.model}: {n}" for n in o.notes if n and not o.available]
        cons = self.ensemble.combine(outs)
        lam = [(o.expected["lambda_home"], o.expected["lambda_away"]) for o in outs
               if o.available and "lambda_home" in o.expected]
        expected = {}
        if lam:
            lh = float(np.exp(np.mean(np.log([x[0] for x in lam]))))
            la = float(np.exp(np.mean(np.log([x[1] for x in lam]))))
            spread = float(np.std(np.log([x[0] for x in lam]) + np.log([x[1] for x in lam]))) / 2 if len(lam) > 1 else 0.1
            log_sd = float(np.sqrt(spread ** 2 + 0.08 ** 2))  # model spread + estimation error floor
            mc, intervals = football_monte_carlo(lh, la, log_sd, self.dc.rho, self.dc.ht_share)
            outs.append(mc)
            for k, (lo, med, hi) in intervals.items():
                if k in cons:
                    cons[k].interval = centre_interval(cons[k].probability, lo, med, hi)
            mat = dixon_coles_matrix(lh, la, self.dc.rho)
            i, j = np.unravel_index(np.argmax(mat), mat.shape)
            expected = {"goals_home": lh, "goals_away": la, "total_goals": lh + la,
                        "most_likely_score": f"{i}-{j}", "most_likely_score_prob": float(mat[i, j]),
                        "lambda_log_sd": log_sd}
        # calibration (fitted in walk-forward backtests on earlier data)
        for k, c in cons.items():
            p_cal, done = self.calibrators.apply(k, c.probability)
            if done:
                c.raw_probability = c.probability
                c.probability, c.calibrated = p_cal, True
                if c.interval:
                    lo, hi = (self.calibrators.apply(k, x)[0] for x in c.interval)
                    c.interval = (min(lo, hi), max(lo, hi))
        renormalise(cons)  # calibrated exclusive outcomes (1X2, HT) must still sum to one
        avail = [o for o in outs if o.available and o.model != "monte_carlo"]
        if len(avail) < 3:
            notes.append(f"only {len(avail)} models available – treat with caution")
        prices = {}
        for col, mk in (("odds_h", "1X2:home"), ("odds_d", "1X2:draw"), ("odds_a", "1X2:away"),
                        ("odds_o25", "OU:over_2.5"), ("odds_u25", "OU:under_2.5")):
            v = row.get(col)
            if v is not None and pd.notna(v) and v > 1:
                prices[mk] = float(v)
        return MatchPrediction(
            sport="football", league=self.league_code, match_id=str(row["match_id"]),
            start_time=pd.Timestamp(row["date"]).isoformat(), home=row["home"], away=row["away"],
            consensus={k: _cons_dict(c) for k, c in cons.items()},
            model_outputs=[o.to_dict() for o in outs], expected=expected, notes=notes,
            market_prices=prices, generated_at=datetime.now(timezone.utc).isoformat(),
            model_version=config.MODEL_VERSION,
        )


def _cons_dict(c) -> dict:
    d = c.to_dict()
    d.setdefault("raw_probability", getattr(c, "raw_probability", c.probability))
    return d
