"""BEST OPPORTUNITIES: rank evidence-supported predictions.

Probability categories (60/65/75/85%) are FILTERS, not guarantees. Each
candidate is checked against the walk-forward backtest of the same sport,
league and market group: if the historical hit rate in that probability
band does not support the label (lower 90% bound below the band) or the
sample is too small, a warning is attached. If nothing qualifies, the list
is empty – predictions are never forced.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

import numpy as np

import config
from src.common.types import MatchPrediction

EXCLUDED_PREFIXES = ("CS:", "AH_PUSH:", "SPREAD_PUSH:")
SCORE_WEIGHTS = {"probability": 0.20, "history": 0.20, "data_quality": 0.15, "agreement": 0.15,
                 "specificity": 0.15, "injury_certainty": 0.10, "interval": 0.05}
MAX_USEFUL_PROB = 0.97   # near-certain selections are priced too short to matter


@dataclass
class Opportunity:
    sport: str
    league: str
    match_id: str
    start_time: str
    home: str
    away: str
    market: str
    description: str
    probability: float
    category: str
    interval: list | None
    reliability_score: float
    data_quality: float
    family_sd: float | None
    n_families: int
    n_eff: float
    model_probs: dict
    odds: float | None = None
    implied_probability: float | None = None
    edge: float | None = None
    value: bool = False
    backtest_support: str = "unverified"
    backtest_detail: str = ""
    base_rate: float | None = None
    warnings: list = field(default_factory=list)
    components: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def load_profile(sport: str, league: str) -> dict | None:
    path = config.DATA_DIR / "models" / f"{sport}_{league}_performance.json"
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def category(p: float, th: config.OpportunityThresholds) -> str | None:
    if p >= th.very_high:
        return "very-high-probability (85%+)"
    if p >= th.high:
        return "high-probability (75-85%)"
    if p >= th.preferred:
        return "preferred (65-75%)"
    if p >= th.minimum:
        return "minimum (60-65%)"
    return None


def _bucket_bounds(p: float) -> str:
    for lo, hi in ((0.85, 1.0), (0.75, 0.85), (0.65, 0.75), (0.60, 0.65)):
        if p >= lo:
            return f"{lo:.2f}-{hi:.2f}"
    return ""


def generic_market(sport: str, mk: str) -> str:
    """Map a line-specific market to the key it was validated under."""
    if sport != "basketball":
        return mk
    m = re.match(r"(SPREAD|TOTAL|TEAM_TOTAL|1H_TOTAL):(home_over|home|over|under|away)", mk)
    if m:
        return f"{m.group(1)}:{m.group(2)}_ref" if m.group(1) != "TEAM_TOTAL" else f"TEAM_TOTAL:{m.group(2)}_ref"
    return mk


def _history_check(profile: dict | None, sport: str, market: str, p: float, th) -> tuple[str, str, float, list[str]]:
    """Return (support, detail, history_component 0..1, warnings)."""
    warns = []
    if not profile:
        return ("unverified", "no backtest has been run for this league", 0.3,
                ["no backtest for this league – confidence label is unverified (run `python main.py backtest`)"])
    group = market.split(":")[0]
    bucket = _bucket_bounds(p)
    rec = next((b for b in profile.get("buckets_by_group", []) if b.get("market_group") == group and b.get("bucket") == bucket), None)
    mstats = profile.get("markets", {}).get(generic_market(sport, market))
    skill = mstats.get("brier_skill_vs_base") if mstats else None
    hist = 0.3
    if rec is None or rec.get("n", 0) < th.min_backtest_samples:
        n = rec.get("n", 0) if rec else 0
        support, detail = "insufficient", f"only {n} backtest predictions in the {bucket} band for {group}"
        warns.append(f"label not verified: {detail}")
    elif rec.get("supported"):
        support = "supported"
        detail = (f"{group} {bucket}: backtest hit rate {rec['hit_rate']:.1%} "
                  f"(90% CI {rec['hit_lo90']:.1%}-{rec['hit_hi90']:.1%}, n={rec['n']})")
        hist = 1.0
    else:
        support = "not supported"
        detail = (f"{group} {bucket}: backtest hit rate only {rec['hit_rate']:.1%} "
                  f"(90% CI {rec['hit_lo90']:.1%}-{rec['hit_hi90']:.1%}, n={rec['n']})")
        warns.append(f"WARNING – historical performance does not support this confidence label: {detail}")
        hist = 0.0
    if skill is not None:
        if skill <= 0:
            warns.append(f"model did not beat the base rate for this market in backtest (Brier skill {skill:+.3f})")
            hist = min(hist, 0.2)
        else:
            hist = 0.5 * hist + 0.5 * float(np.clip(skill / 0.10, 0, 1))
    return support, detail, hist, warns


LINE_GROUPS = {"SPREAD": "spread", "TOTAL": "total"}


def _line_is_real(p: MatchPrediction, mk: str) -> bool:
    """Basketball line markets are rankable only at/around a bookmaker line."""
    group = mk.split(":")[0]
    if group in ("ML", "1H_ML", "Q1_ML"):
        return True
    kind = LINE_GROUPS.get(group)
    if kind is None:          # team totals, half / quarter totals: lines are always model-derived
        return False
    return (p.expected or {}).get("line_source", {}).get(kind) == "bookmaker"


def _base_rate(profile: dict | None, sport: str, market: str) -> float | None:
    """League frequency of the outcome observed in the backtest period."""
    if not profile:
        return None
    m = profile.get("markets", {}).get(generic_market(sport, market))
    return float(m["hit_rate"]) if m and m.get("hit_rate") is not None else None


def find_opportunities(preds: list[MatchPrediction], th: config.OpportunityThresholds | None = None,
                       markets: list[str] | None = None, min_reliability: float = 0.0,
                       describe=None) -> list[Opportunity]:
    th = th or config.DEFAULT_THRESHOLDS
    profiles: dict[tuple[str, str], dict | None] = {}
    out: list[Opportunity] = []
    for p in preds:
        key = (p.sport, p.league)
        if key not in profiles:
            profiles[key] = load_profile(*key)
        prof = profiles[key]
        if prof is None and th.require_backtest:
            continue  # no walk-forward evidence for this league: predictions shown, but never ranked
        dq = float(p.data_quality.get("score", 0.0))
        inj_unc = float(p.research.get("injury_uncertainty", 0.5)) if p.research else 0.5
        cands = []
        for mk, c in p.consensus.items():
            if mk.startswith(EXCLUDED_PREFIXES):
                continue
            if markets and mk.split(":")[0] not in markets and mk not in markets:
                continue
            prob = float(c["probability"])
            if prob < th.minimum or prob > MAX_USEFUL_PROB:
                continue
            if p.sport == "basketball" and not _line_is_real(p, mk):
                continue  # probability at a model-chosen line: shown in predictions, never ranked
            warns = []
            if dq < th.min_data_quality:
                continue
            fsd = c.get("family_sd")
            fsd = None if fsd is None or (isinstance(fsd, float) and np.isnan(fsd)) else float(fsd)
            if c.get("n_families", 1) < 2:
                warns.append("only one model family priced this market – no independent confirmation")
            if fsd is not None and fsd > th.max_model_disagreement:
                continue  # families disagree too much
            iv = c.get("interval")
            if iv and iv[0] is not None and iv[0] < th.minimum:
                warns.append(f"90% interval reaches {iv[0]:.0%} – below the minimum threshold")
            support, detail, hist, hw = _history_check(prof, p.sport, mk, prob, th)
            warns += hw
            base = c.get("market_reference")
            if base is None:
                base = _base_rate(prof, p.sport, mk)
            lift = abs(prob - base) if base is not None else None
            explicitly_requested = bool(markets) and (mk in markets or mk.split(":")[0] in markets)
            if prof and _base_rate(prof, p.sport, mk) is None and not explicitly_requested:
                continue  # market never validated in this league's backtest -> no evidence to rank it
            if lift is not None and lift < th.min_lift_over_base and not explicitly_requested:
                continue  # the model adds nothing beyond "this usually happens in this league"
            odds = p.market_prices.get(mk)
            implied = edge = None
            value = False
            if odds:
                implied = 1 / odds
                edge = prob * odds - 1
                value = edge >= th.min_edge_for_value
                if implied - prob > 0.08:
                    warns.append(f"bookmakers price this at {implied:.0%} vs model {prob:.0%}: the market may know something the model does not")
            if p.sport == "basketball" and not odds and mk.split(":")[0] in ("SPREAD", "TOTAL", "TEAM_TOTAL"):
                warns.append("bookmaker line used, but no price was available – edge cannot be measured")
            agree = 1 - np.clip((fsd or th.max_model_disagreement) / th.max_model_disagreement, 0, 1)
            tight = 1 - np.clip(((iv[1] - iv[0]) if iv and iv[0] is not None else 0.25) / 0.3, 0, 1)
            comps = {
                "probability": float((prob - th.minimum) / (1 - th.minimum)),
                "history": float(hist), "data_quality": dq, "agreement": float(agree),
                "specificity": float(np.clip(lift / 0.15, 0, 1)) if lift is not None else 0.3,
                "injury_certainty": float(1 - inj_unc), "interval": float(tight),
            }
            score = 100 * sum(SCORE_WEIGHTS[k] * comps[k] for k in SCORE_WEIGHTS)
            if value:
                score += 5
            if implied is not None and implied - prob > 0.05:
                score -= 10
            if support == "not supported":
                score -= 15
            if score < min_reliability:
                continue
            desc = describe(p.sport, mk, p.home, p.away) if describe else mk
            cands.append(Opportunity(
                sport=p.sport, league=p.league, match_id=p.match_id, start_time=p.start_time, home=p.home, away=p.away,
                market=mk, description=desc, probability=prob, category=category(prob, th), interval=iv,
                reliability_score=round(float(score), 1), data_quality=dq, family_sd=fsd,
                n_families=int(c.get("n_families", 1)), n_eff=float(c.get("n_eff", 1)), model_probs=c.get("model_probs", {}),
                odds=odds, implied_probability=implied, edge=edge, value=value, backtest_support=support,
                backtest_detail=detail, base_rate=base, warnings=warns + [n for n in p.notes if "only" in n and "models" in n],
                components=comps))
        cands.sort(key=lambda o: -o.reliability_score)
        out += _dedupe(cands)[: th.max_per_match]
    return sorted(out, key=lambda o: -o.reliability_score)


def _dedupe(cands: list[Opportunity]) -> list[Opportunity]:
    """Keep the best selection per market group for a match (e.g. not three
    alternative spreads of the same game)."""
    seen, keep = set(), []
    for o in cands:
        g = o.market.split(":")[0] + ":" + o.market.split(":")[1].split("_")[0]
        if g in seen:
            continue
        seen.add(g)
        keep.append(o)
    return keep


def unvalidated_leagues(preds: list[MatchPrediction]) -> list[str]:
    """Leagues with predictions but no backtest profile (excluded from ranking)."""
    return sorted({f"{p.sport}/{p.league}" for p in preds if load_profile(p.sport, p.league) is None})
