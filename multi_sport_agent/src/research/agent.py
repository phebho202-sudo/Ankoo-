"""Autonomous research agent.

Pipeline per run (mirrors the specification):
  1. find upcoming games            2. collect current statistics
  3. retrieve historical data       4. check injuries / availability
  5. evaluate recent form           6. calculate team strength
  7. run multiple models            8. compare model outputs
  9. estimate probabilities        10. rank by statistical reliability
 11. produce a research report (see automation/report_generator.py)

Every limitation met along the way (missing source, unmatched team, model
that could not be fitted ...) is collected and reported, never hidden.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timezone

import pandas as pd

import config
from src.basketball import markets as bmarkets
from src.basketball.player_models import project_team
from src.basketball.predictions import BasketballEngine
from src.common.opportunities import Opportunity, find_opportunities
from src.common.types import MatchPrediction
from src.data_collection import espn, repository
from src.data_collection.http_client import SourceUnavailable
from src.data_collection.optional_apis import ApiFootball, Weather
from src.football import markets as fmarkets
from src.football.predictions import FootballEngine
from src.research import dossier as D

log = logging.getLogger(__name__)


def describe(sport: str, market: str, home: str, away: str) -> str:
    return (fmarkets.describe if sport == "football" else bmarkets.describe)(market, home, away)


@dataclass
class ScanResult:
    target_date: str
    predictions: list[MatchPrediction] = field(default_factory=list)
    opportunities: list[Opportunity] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)
    started_at: str = ""
    finished_at: str = ""


class ResearchAgent:
    def __init__(self, settings: config.ScanSettings | None = None, use_ml: bool = True, verbose: bool = True,
                 fetch_extras: bool = True):
        self.settings = settings or config.ScanSettings()
        self.use_ml = use_ml
        self.verbose = verbose
        self.fetch_extras = fetch_extras
        self._fb_hist: dict[str, pd.DataFrame] = {}
        self._bb_hist: dict[str, pd.DataFrame] = {}
        self.api_football = ApiFootball()
        self.weather = Weather()

    def _step(self, res: ScanResult, name: str, detail: str) -> None:
        res.steps.append({"time": datetime.now(timezone.utc).isoformat(), "step": name, "detail": detail})
        if self.verbose:
            print(f"[{name}] {detail}", flush=True)

    # ------------------------------------------------------------------ run
    def run(self, day: date, as_of: pd.Timestamp | None = None) -> ScanResult:
        res = ScanResult(str(day), started_at=datetime.now(timezone.utc).isoformat())
        as_of = as_of or pd.Timestamp(datetime.now(timezone.utc))
        if "football" in self.settings.sports:
            self._football(day, as_of, res)
        if "basketball" in self.settings.sports:
            self._basketball(day, as_of, res)
        self._step(res, "10-rank", "ranking opportunities")
        res.opportunities = find_opportunities(res.predictions, self.settings.thresholds, self.settings.markets,
                                               getattr(self.settings, "min_reliability", 0.0), describe)
        self._step(res, "10-rank", f"{len(res.opportunities)} opportunities passed the filters "
                   f"(min probability {self.settings.thresholds.minimum:.0%}, min data quality {self.settings.thresholds.min_data_quality:.0%})")
        res.finished_at = datetime.now(timezone.utc).isoformat()
        return res

    # ------------------------------------------------------------- football
    def _football(self, day: date, as_of, res: ScanResult) -> None:
        leagues = self.settings.football_leagues
        self._step(res, "1-fixtures", f"football: looking for fixtures on {day} in {', '.join(leagues)}")
        # history is needed for name matching of fixtures, so load it for leagues lazily
        fx = repository.get_football_fixtures(day, leagues, None)
        res.limitations += fx.limitations
        res.sources += fx.sources
        fixtures = fx.data
        if fixtures.empty:
            self._step(res, "1-fixtures", "football: no fixtures found")
            return
        self._step(res, "1-fixtures", f"football: {len(fixtures)} fixtures in {fixtures['league'].nunique()} competitions")
        for lg_code, fxl in fixtures.groupby("league"):
            t0 = time.time()
            self._step(res, "2/3-history", f"{lg_code}: loading results/statistics history")
            if lg_code not in self._fb_hist:
                hb = repository.load_football_history(lg_code)
                res.limitations += [f"{lg_code}: {l}" for l in hb.limitations]
                self._fb_hist[lg_code] = hb.data
            hist = self._fb_hist[lg_code]
            if hist.empty:
                res.limitations.append(f"{lg_code}: no historical data – fixtures skipped")
                continue
            known = set(hist["home"]).union(hist["away"])
            fxl = fxl.copy()
            for col in ("home", "away"):
                mapped = [repository.match_team_name(n, known) for n in fxl[col]]
                for (m, note), n in zip(mapped, fxl[col]):
                    if note:
                        res.limitations.append(f"{lg_code}: {note}")
                fxl[col] = [m or n for (m, _), n in zip(mapped, fxl[col])]
            self._step(res, "5/6-form+strength", f"{lg_code}: fitting Poisson, Dixon-Coles, xG, Elo"
                       + (" and ML models" if self.use_ml else ""))
            try:
                eng = FootballEngine(lg_code, hist, use_ml=self.use_ml)
                preds = eng.predict(fxl, as_of)
            except Exception as exc:  # report, never hide
                log.exception("football engine failed")
                res.limitations.append(f"{lg_code}: prediction engine failed: {exc}")
                continue
            self._step(res, "7/8/9-models", f"{lg_code}: {len(preds)} matches priced in {time.time() - t0:.0f}s")
            for p, (_, row) in zip(preds, fxl.iterrows()):
                extra = self._football_extras(lg_code, row) if self.fetch_extras else {"limitations": ["extras skipped"]}
                p.research = D.football_dossier(hist, row, extra)
                xg_out = next((o for o in p.model_outputs if o["model"] == "xg" and o["available"]), None)
                p.data_quality = D.football_quality(p.research, p.model_outputs, p.market_prices,
                                                    xg_out["expected"] if xg_out else None)
                res.predictions.append(p)

    def _football_extras(self, lg_code: str, row: pd.Series) -> dict:
        """Step 4: team news (lineups, injuries) and weather when sources allow."""
        extra: dict = {"limitations": []}
        lg = config.FOOTBALL_LEAGUES[lg_code]
        espn_id = row.get("espn_id")
        if isinstance(espn_id, str) and espn_id:
            slug = row.get("espn_slug") if isinstance(row.get("espn_slug"), str) else lg.espn_slug
            try:
                s, prov = espn.fetch_soccer_summary(slug, espn_id)
                if any(s["lineups"].values()):
                    extra["lineups"] = {**s["lineups"], "source": prov["source"], "retrieved_at": prov["retrieved_at"]}
                    extra["formations"] = s["formation"]
            except SourceUnavailable as exc:
                extra["limitations"].append(f"ESPN lineup lookup failed: {exc}")
        if self.api_football.enabled and lg.api_football_id:
            try:
                d = pd.Timestamp(row["date"]).date()
                season = d.year if d.month >= 7 or lg_code in ("MLS", "INTL") else d.year - 1
                fid = self.api_football.find_fixture_id(d, lg.api_football_id, season, row["home"], row["away"])
                if fid:
                    inj, prov = self.api_football.injuries(fid)
                    extra["injuries"] = {"players": inj, "source": prov["source"], "retrieved_at": prov["retrieved_at"]}
                    lu, prov = self.api_football.lineups(fid)
                    if lu:
                        extra["lineups"] = {**lu, "source": prov["source"], "retrieved_at": prov["retrieved_at"]}
                else:
                    extra["limitations"].append("API-Football: fixture not matched")
            except SourceUnavailable as exc:
                extra["limitations"].append(f"API-Football unavailable: {exc}")
        city = row.get("venue_city")
        if isinstance(city, str) and city:
            try:
                w, prov = self.weather.forecast(city, pd.Timestamp(row["date"]).isoformat())
                extra["weather"] = {**w, "source": prov["source"], "retrieved_at": prov["retrieved_at"]}
            except (SourceUnavailable, KeyError, ValueError) as exc:
                extra["limitations"].append(f"weather unavailable: {exc}")
        return extra

    # ----------------------------------------------------------- basketball
    def _basketball(self, day: date, as_of, res: ScanResult) -> None:
        for lg_code in self.settings.basketball_leagues:
            lg = config.BASKETBALL_LEAGUES[lg_code]
            self._step(res, "1-fixtures", f"{lg_code}: looking for games on {day}")
            hist = self._bb_hist.get(lg_code)
            if hist is None and lg.source == "euroleague":
                hb = repository.load_basketball_history(lg_code)
                res.limitations += [f"{lg_code}: {l}" for l in hb.limitations]
                hist = self._bb_hist[lg_code] = hb.data
            fx = repository.get_basketball_fixtures(day, lg_code, hist)
            res.limitations += fx.limitations
            res.sources += fx.sources
            fixtures = fx.data
            if fixtures.empty:
                self._step(res, "1-fixtures", f"{lg_code}: no games")
                continue
            fixtures = fixtures[fixtures["status"] != "postponed"]
            self._step(res, "1-fixtures", f"{lg_code}: {len(fixtures)} games")
            if hist is None:
                self._step(res, "2/3-history", f"{lg_code}: loading game history")
                hb = repository.load_basketball_history(lg_code)
                res.limitations += [f"{lg_code}: {l}" for l in hb.limitations]
                hist = self._bb_hist[lg_code] = hb.data
            if hist.empty:
                res.limitations.append(f"{lg_code}: no historical data")
                continue
            injuries, inj_prov = None, None
            if lg.source == "espn" and lg_code in ("NBA", "WNBA"):
                try:
                    injuries, inj_prov = espn.fetch_basketball_injuries(lg.espn_path)
                    self._step(res, "4-injuries", f"{lg_code}: injury report with {len(injuries)} entries "
                               f"(retrieved {inj_prov['retrieved_at'][:16]} UTC)")
                except SourceUnavailable as exc:
                    res.limitations.append(f"{lg_code}: injury report unavailable: {exc}")
            else:
                res.limitations.append(f"{lg_code}: no injury feed configured – availability unverified, no player props")
            t0 = time.time()
            self._step(res, "5/6-form+strength", f"{lg_code}: fitting Elo, efficiency/pace" + (" and ML models" if self.use_ml else ""))
            try:
                eng = BasketballEngine(lg_code, hist, use_ml=self.use_ml)
                preds = eng.predict(fixtures, as_of)
            except Exception as exc:
                log.exception("basketball engine failed")
                res.limitations.append(f"{lg_code}: prediction engine failed: {exc}")
                continue
            self._step(res, "7/8/9-models", f"{lg_code}: {len(preds)} games priced in {time.time() - t0:.0f}s")
            exact_share = float(eng.history["poss_exact"].mean()) if "poss_exact" in eng.history else 0.0
            for p, (_, row) in zip(preds, fixtures.iterrows()):
                p.research = D.basketball_dossier(eng.history, row, lg_code, injuries, inj_prov)
                p.data_quality = D.basketball_quality(p.research, p.model_outputs, p.market_prices, exact_share)
                if self.settings.include_player_props and injuries is not None and lg.source == "espn":
                    p.player_props = self._player_props(lg, eng.history, row, injuries, inj_prov, res)
                res.predictions.append(p)

    def _player_props(self, lg, hist: pd.DataFrame, row: pd.Series, injuries, inj_prov, res: ScanResult) -> list[dict]:
        out = []
        tip = pd.Timestamp(row["date"])
        for side in ("home", "away"):
            team = row[side]
            g = hist[((hist["home"] == team) | (hist["away"] == team)) & (hist["status"] == "final") & (hist["date"] < tip)].tail(10)
            logs = []
            for gid in g["game_id"]:
                try:
                    s, _ = espn.fetch_basketball_summary(lg.espn_path, gid.replace("espn-", ""))
                except SourceUnavailable as exc:
                    res.limitations.append(f"player logs: {exc}")
                    continue
                d = pd.DataFrame(s["players"])
                if not d.empty:
                    logs.append(d[d["team"] == team])
            if not logs:
                res.limitations.append(f"{team}: no player box scores – props not produced")
                continue
            team_logs = pd.concat(logs, ignore_index=True)
            team_inj = injuries[injuries["team"] == team]
            for pp in project_team(team_logs, team_inj, inj_prov["retrieved_at"] if inj_prov else None):
                d = pp.to_dict()
                d["side"] = side
                out.append(d)
        return out
