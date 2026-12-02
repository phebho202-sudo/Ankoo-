"""Basketball prediction engine (game markets + player props)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy.stats import norm

import config
from src.basketball.efficiency import EfficiencyModel
from src.basketball.elo import BasketballElo
from src.basketball.markets import PeriodParams, half_lines, markets
from src.basketball.ml_models import BasketballMLModel, all_ml_models, make_targets
from src.common.ensemble import Ensemble, basketball_ensemble, centre_interval, renormalise
from src.common.probability_calibration import MarketCalibrators
from src.common.types import MatchPrediction, ModelOutput
from src.feature_engineering.basketball_features import add_possessions, build_features

log = logging.getLogger(__name__)
MODELS_DIR = config.DATA_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def artefact_path(league: str, kind: str):
    return MODELS_DIR / f"basketball_{league}_{kind}"


class BasketballEngine:
    def __init__(self, league_code: str, history: pd.DataFrame, use_ml: bool = True,
                 ensemble: Ensemble | None = None, calibrators: MarketCalibrators | None = None):
        self.league_code = league_code
        self.lg = config.BASKETBALL_LEAGUES[league_code]
        h, self.poss_note = add_possessions(history.sort_values("date"), league_code, self.lg.regulation_minutes)
        self.history = h.reset_index(drop=True)
        self.use_ml = use_ml
        self.ensemble = ensemble or basketball_ensemble(artefact_path(league_code, "ensemble.json"))
        self.calibrators = calibrators if calibrators is not None else MarketCalibrators.load(artefact_path(league_code, "calibration.pkl"))
        self.elo = BasketballElo()
        self.elo.compute(self.history)
        self.eff = EfficiencyModel()
        self.ml: list[BasketballMLModel] = all_ml_models() if use_ml else []
        self.period = PeriodParams.estimate(self.history, league_code)
        self.targets = make_targets(self.history)
        self.features: pd.DataFrame | None = None
        self.fit_notes: list[str] = []
        self.as_of = None

    def compute_features(self, extra: pd.DataFrame | None = None) -> pd.DataFrame:
        tg = self.history if extra is None else pd.concat([self.history, extra]).drop_duplicates("game_id")
        self.features = build_features(self.history, self.league_code, self.elo.computed, tg)
        return self.features

    def fit(self, as_of: pd.Timestamp, fit_ml: bool = True) -> "BasketballEngine":
        self.as_of = as_of
        self.fit_notes = [self.poss_note, f"period structure: {self.period.note}"]
        for m in (self.elo,):
            try:
                m.fit(self.history, as_of)
                m._failed = False
            except ValueError as exc:
                m._failed = True
                self.fit_notes.append(f"elo: {exc}")
        try:
            self.eff.fit(self.history, as_of, self.period)
            self.eff._failed = False
        except ValueError as exc:
            self.eff._failed = True
            self.fit_notes.append(f"efficiency: {exc}")
        if self.use_ml and fit_ml:
            if self.features is None:
                self.compute_features()
            for m in self.ml:
                try:
                    m.fit(self.features, self.targets, as_of)
                    m._failed = False
                except ValueError as exc:
                    m._failed = True
                    self.fit_notes.append(f"{m.name}: {exc}")
        return self

    # ------------------------------------------------------------ lines
    def choose_lines(self, row: pd.Series) -> tuple[dict, str]:
        """Book lines when ESPN publishes them, otherwise lines centred on the
        efficiency model's projection (flagged: no market price)."""
        sp, tot = row.get("spread_line"), row.get("total_line")
        lines: dict = {}
        src = []
        if sp is not None and pd.notna(sp):
            lines["spread"] = sorted({float(sp) + d for d in (-4, -2, 0, 2, 4)})
            src.append("spread from bookmaker line")
        if tot is not None and pd.notna(tot):
            lines["total"] = sorted({float(tot) + d for d in (-8, -4, 0, 4, 8)})
            src.append("total from bookmaker line")
        if ("spread" not in lines or "total" not in lines) and not getattr(self.eff, "_failed", True):
            try:
                h, a = self.eff._exp_pts(row["home"], row["away"], not bool(row.get("neutral") or False))
                lines.setdefault("spread", [-l for l in half_lines(h - a, (-6, -3, 0, 3, 6))])
                lines.setdefault("total", half_lines(h + a, (-10, -5, 0, 5, 10)))
                lines.setdefault("team", {"home": half_lines(h, (-5, 0, 5)), "away": half_lines(a, (-5, 0, 5))})
                lines.setdefault("h1_total", half_lines((h + a) * self.period.share_h1, (-5, 0, 5)))
                src.append("other lines centred on model projection (no market price)")
            except KeyError:
                pass
        return lines, "; ".join(src)

    def model_outputs(self, row: pd.Series, feat_row: pd.DataFrame | None, lines: dict) -> list[ModelOutput]:
        home, away, neutral = row["home"], row["away"], bool(row.get("neutral") or False)
        outs = []
        if getattr(self.elo, "_failed", False):
            outs.append(ModelOutput("elo", "rating", available=False, notes=["not fitted"]))
        else:
            o = self.elo.predict(home, away, neutral, str(row.get("season") or ""))
            if o.available:
                m, sd = o.expected["exp_margin"], o.expected["sd_margin"]
                for L in lines.get("spread") or []:
                    p = 1 - norm.cdf(-L, m, sd)
                    o.markets[f"SPREAD:home_{L:+.1f}"] = float(p)
                    o.markets[f"SPREAD:away_{-L:+.1f}"] = float(1 - p)
            outs.append(o)
        if getattr(self.eff, "_failed", True):
            outs.append(ModelOutput("efficiency", "efficiency", available=False, notes=["not fitted"]))
        else:
            outs.append(self.eff.predict(home, away, neutral, lines))
        for m in self.ml:
            if getattr(m, "_failed", True) or feat_row is None:
                outs.append(ModelOutput(m.name, m.family, available=False, notes=["not trained"]))
            else:
                outs.append(m.predict_row(feat_row, self.period, lines))
        return outs

    def predict(self, fixtures: pd.DataFrame, as_of: pd.Timestamp | None = None) -> list[MatchPrediction]:
        as_of = as_of or pd.Timestamp(datetime.now(timezone.utc))
        if self.as_of is None or self.as_of != as_of:
            self.fit(as_of)
        feats = build_features(self.history, self.league_code, self.elo.computed, fixtures) if self.use_ml else None
        out = []
        for _, row in fixtures.iterrows():
            lines, line_src = self.choose_lines(row)
            fr = feats.loc[[row["game_id"]]] if feats is not None and row["game_id"] in feats.index else None
            outs = self.model_outputs(row, fr, lines)
            out.append(self.assemble(row, outs, lines, line_src, fr))
        return out

    def assemble(self, row, outs, lines, line_src, feat_row) -> MatchPrediction:
        notes = list(self.fit_notes) + ([line_src] if line_src else [])
        for o in outs:
            if not o.available:
                notes += [f"{o.model}: {n}" for n in o.notes]
        cons = self.ensemble.combine(outs)
        avail = [o for o in outs if o.available]
        margins = [o.expected["exp_margin"] for o in avail if "exp_margin" in o.expected]
        totals = [o.expected["exp_total"] for o in avail if "exp_total" in o.expected]
        expected = {}
        if margins and totals:
            mu_m, mu_t = float(np.mean(margins)), float(np.mean(totals))
            sd_m = self.eff.sd_margin if not getattr(self.eff, "_failed", True) else 12.0
            sd_t = self.eff.sd_total if not getattr(self.eff, "_failed", True) else 18.0
            spread_m = float(np.std(margins)) if len(margins) > 1 else 1.5
            expected = {"home_pts": (mu_t + mu_m) / 2, "away_pts": (mu_t - mu_m) / 2, "margin": mu_m, "total": mu_t,
                        "sd_margin": sd_m, "sd_total": sd_t, "model_spread_margin": spread_m,
                        "line_source": {"spread": "bookmaker" if pd.notna(row.get("spread_line")) else "model",
                                        "total": "bookmaker" if pd.notna(row.get("total_line")) else "model"}}
            mc, intervals = _simulate(mu_m, mu_t, sd_m, sd_t, max(spread_m, 1.0), self.period, lines)
            outs.append(mc)
            for k, (lo, med, hi) in intervals.items():
                if k in cons:
                    cons[k].interval = centre_interval(cons[k].probability, lo, med, hi)
        for k, c in cons.items():
            gk = _generic_key(k)
            if gk is None:
                continue
            p_cal, done = self.calibrators.apply(gk, c.probability)
            if done:
                c.raw_probability = c.probability
                c.probability, c.calibrated = p_cal, True
                if c.interval:
                    lo, hi = (self.calibrators.apply(gk, x)[0] for x in c.interval)
                    c.interval = (min(lo, hi), max(lo, hi))
        renormalise(cons)
        # market reference: probability of each line market if the bookmaker's own line were the true
        # centre (same spread as our model). Alternative lines far from the book line are "likely" for the
        # market too, so ranking compares the model with this reference instead of a league base rate.
        if expected:
            from scipy.stats import norm as _norm
            sp, tot = row.get("spread_line"), row.get("total_line")
            for k, c in cons.items():
                g, sel = k.split(":", 1)
                try:
                    if g == "SPREAD" and pd.notna(sp):
                        side, L = sel.split("_")
                        mkt_margin = -float(sp)                      # book's expected home margin
                        p_home = 1 - _norm.cdf(-float(L) if side == "home" else float(L), mkt_margin, expected["sd_margin"])
                        c.market_reference = float(p_home if side == "home" else 1 - p_home)
                    elif g == "TOTAL" and pd.notna(tot):
                        side, L = sel.split("_")
                        p_over = 1 - _norm.cdf(float(L), float(tot), expected["sd_total"])
                        c.market_reference = float(p_over if side == "over" else 1 - p_over)
                except ValueError:
                    continue
        if feat_row is not None and len(feat_row):
            fr = feat_row.iloc[0]
            for side in ("home", "away"):
                if fr.get(f"{side}_b2b") == 1:
                    notes.append(f"{row[side]} on a back-to-back")
        prices = {}
        if pd.notna(row.get("ml_home")):
            prices["ML:home"] = float(row["ml_home"])
        if pd.notna(row.get("ml_away")):
            prices["ML:away"] = float(row["ml_away"])
        return MatchPrediction(
            sport="basketball", league=self.league_code, match_id=str(row["game_id"]),
            start_time=pd.Timestamp(row["date"]).isoformat(), home=row["home"], away=row["away"],
            consensus={k: {**c.to_dict(), "raw_probability": getattr(c, "raw_probability", c.probability),
                           **({"market_reference": c.market_reference} if hasattr(c, "market_reference") else {})}
                       for k, c in cons.items()},
            model_outputs=[o.to_dict() for o in outs], expected=expected, notes=notes, market_prices=prices,
            generated_at=datetime.now(timezone.utc).isoformat(), model_version=config.MODEL_VERSION,
        )


def _generic_key(k: str) -> str | None:
    """Calibrators exist only for line-independent markets (winner markets);
    line markets are validated in backtests at fixed reference lines but
    are not re-calibrated line by line."""
    g = k.split(":")[0]
    return k if g in ("ML", "1H_ML", "Q1_ML") else None


def _simulate(mu_m, mu_t, sd_m, sd_t, mean_sd, period, lines, n_param: int = 200, n_sims: int | None = None,
              seed: int = config.RANDOM_SEED):
    """Monte Carlo: parameter draws -> intervals; outcome simulation -> point estimates."""
    rng = np.random.default_rng(seed)
    n_sims = n_sims or config.MONTE_CARLO_SIMULATIONS
    dm = rng.normal(mu_m, mean_sd, n_param)
    dt = rng.normal(mu_t, mean_sd * 1.5, n_param)
    from src.basketball.markets import line_kwargs
    draws = [markets((t + m) / 2, (t - m) / 2, sd_m, sd_t, period, **line_kwargs(lines)) for m, t in zip(dm, dt)]
    common = set(draws[0]).intersection(*draws[1:])  # line keys centred on projections can shift between draws
    intervals = {k: tuple(float(q) for q in np.quantile([d[k] for d in draws], [0.05, 0.5, 0.95])) for k in common}
    sm = rng.normal(mu_m, mean_sd, n_sims) + rng.normal(0, sd_m, n_sims)
    st = rng.normal(mu_t, mean_sd * 1.5, n_sims) + rng.normal(0, sd_t, n_sims)
    sim = {"ML:home": float((sm > 0).mean()), "ML:away": float((sm < 0).mean())}
    for L in lines.get("spread") or []:
        sim[f"SPREAD:home_{L:+.1f}"] = float((sm + L > 0).mean())
    for L in lines.get("total") or []:
        sim[f"TOTAL:over_{L}"] = float((st > L).mean())
        sim[f"TOTAL:under_{L}"] = float((st < L).mean())
    return ModelOutput("monte_carlo", "simulation", sim, {"n_sims": n_sims, "mean_sd": mean_sd},
                       ["derived from ensemble expected scores; not an independent model"]), intervals
