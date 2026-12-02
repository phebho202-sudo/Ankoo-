"""Automated daily scanner: today's and tomorrow's fixtures, refreshed
statistics and injuries, predictions logged before kick-off, settlement of
finished games and reports – in one command (`python main.py daily`)."""
from __future__ import annotations

import json
import logging
import time
from datetime import date, datetime, timedelta, timezone

import config
from database.models import ScanRun, get_session
from src.automation.report_generator import write_reports
from src.common import performance_tracker as PT
from src.research.agent import ResearchAgent, ScanResult

log = logging.getLogger(__name__)


def scan_day(day: date, settings: config.ScanSettings, use_ml: bool = True, save: bool = True,
             verbose: bool = True, agent: ResearchAgent | None = None) -> tuple[ScanResult, dict]:
    agent = agent or ResearchAgent(settings, use_ml=use_ml, verbose=verbose)
    result = agent.run(day)
    paths = write_reports(result)
    stored = {}
    if save:
        opp_map = {(o.match_id, o.market): {"description": o.description, "reliability_score": o.reliability_score,
                                             "edge": o.edge} for o in result.opportunities}
        stored = PT.save_predictions(result.predictions, opp_map)
        s = get_session()
        try:
            s.add(ScanRun(target_date=str(day), settings=json.dumps({
                "sports": settings.sports, "football_leagues": settings.football_leagues,
                "basketball_leagues": settings.basketball_leagues, "markets": settings.markets,
                "thresholds": settings.thresholds.__dict__}, default=str),
                n_fixtures=len(result.predictions), n_predictions=stored.get("stored", 0),
                n_opportunities=len(result.opportunities), limitations=json.dumps(sorted(set(result.limitations))),
                report_path=str(paths["markdown"])))
            s.commit()
        finally:
            s.close()
    return result, {"reports": {k: str(v) for k, v in paths.items()}, "db": stored}


def run_daily(settings: config.ScanSettings | None = None, use_ml: bool = True, days_ahead: int = 1,
              verbose: bool = True) -> list[dict]:
    """Settle finished games, then scan today (+ ``days_ahead`` days)."""
    settings = settings or config.ScanSettings()
    out = []
    try:
        upd = PT.update()
        if verbose:
            print(f"[settlement] {upd}", flush=True)
        out.append({"settlement": upd})
    except Exception as exc:  # never block the scan on settlement problems
        log.exception("settlement failed")
        out.append({"settlement_error": str(exc)})
    agent = ResearchAgent(settings, use_ml=use_ml, verbose=verbose)  # shares loaded histories across days
    today = datetime.now(timezone.utc).date()
    for k in range(days_ahead + 1):
        d = today + timedelta(days=k)
        res, info = scan_day(d, settings, use_ml, True, verbose, agent)
        out.append({"date": str(d), "fixtures": len(res.predictions), "opportunities": len(res.opportunities), **info})
    return out


def schedule_loop(at: str = "08:00", **kw) -> None:  # pragma: no cover - long running
    """Very small built-in scheduler (use cron / Task Scheduler in production)."""
    hh, mm = map(int, at.split(":"))
    while True:
        now = datetime.now()
        nxt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if nxt <= now:
            nxt += timedelta(days=1)
        print(f"next run at {nxt:%Y-%m-%d %H:%M}", flush=True)
        time.sleep((nxt - now).total_seconds())
        try:
            run_daily(**kw)
        except Exception:
            log.exception("daily run failed")
