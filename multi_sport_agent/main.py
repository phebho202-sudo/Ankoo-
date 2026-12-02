#!/usr/bin/env python3
"""Multi-Sport AI Prediction Agent – command line interface.

Examples
--------
  python main.py daily                          # settle results, scan today + tomorrow, write reports
  python main.py scan --date today --sport football --league EPL,LALIGA --min-prob 0.65
  python main.py scan --date 2026-12-05 --sport basketball --league NBA --market ML,TOTAL
  python main.py backtest --sport football --league EPL --start 2024-08-01
  python main.py backtest --sport basketball --league NBA --start 2025-10-20
  python main.py settle                         # fetch results & settle stored predictions
  python main.py performance                    # live tracking summary
  python main.py update-data --sport all        # refresh cached history
  python main.py sources                        # check which data sources are reachable
  python main.py dashboard                      # launch the Streamlit dashboard
"""
from __future__ import annotations

import argparse
import logging
import subprocess
import sys
import warnings
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config  # noqa: E402

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)


def parse_day(s: str) -> date:
    today = datetime.now(timezone.utc).date()
    if s in ("today", None):
        return today
    if s == "tomorrow":
        return today + timedelta(days=1)
    return date.fromisoformat(s)


def build_settings(a) -> config.ScanSettings:
    st = config.ScanSettings()
    if a.sport and a.sport != "all":
        st.sports = [a.sport]
    if a.league:
        codes = [c.strip().upper() for c in a.league.split(",")]
        st.football_leagues = [c for c in codes if c in config.FOOTBALL_LEAGUES]
        st.basketball_leagues = [c for c in codes if c in config.BASKETBALL_LEAGUES]
        unknown = [c for c in codes if c not in config.FOOTBALL_LEAGUES and c not in config.BASKETBALL_LEAGUES]
        if unknown:
            sys.exit(f"unknown league code(s): {unknown}. Football: {list(config.FOOTBALL_LEAGUES)}; "
                     f"basketball: {list(config.BASKETBALL_LEAGUES)}")
        st.sports = [s for s in st.sports if (s == "football" and st.football_leagues) or (s == "basketball" and st.basketball_leagues)]
    if a.market:
        st.markets = [m.strip().upper() for m in a.market.split(",")]
    th = st.thresholds
    if a.min_prob is not None:
        th.minimum = a.min_prob
    if a.min_quality is not None:
        th.min_data_quality = a.min_quality
    if a.max_disagreement is not None:
        th.max_model_disagreement = a.max_disagreement
    st.min_reliability = a.min_confidence or 0.0
    th.require_backtest = not a.include_unvalidated
    st.include_player_props = not a.no_props
    return st


def cmd_scan(a):
    from src.automation.daily_scanner import scan_day
    st = build_settings(a)
    res, info = scan_day(parse_day(a.date), st, use_ml=not a.no_ml, save=not a.no_save)
    print_opportunities(res)
    print("\nReports:", info["reports"])
    if info.get("db"):
        print("Prediction log:", info["db"])


def print_opportunities(res):
    print(f"\n=== BEST OPPORTUNITIES {res.target_date} ===")
    if not res.opportunities:
        print("No prediction met the reliability filters. None is forced.")
    if len(res.opportunities) > 30:
        print(f"{len(res.opportunities)} selections passed the filters; top 30 by reliability shown (all in the report/dashboard).")
    for i, o in enumerate(res.opportunities[:30], 1):
        iv = f" [{o.interval[0]:.0%}-{o.interval[1]:.0%}]" if o.interval and o.interval[0] is not None else ""
        price = f" | odds {o.odds:.2f} edge {o.edge:+.1%}" if o.odds else ""
        print(f"{i:>2}. {o.start_time[:16]} {o.league:<8} {o.home} v {o.away}: {o.description} "
              f"{o.probability:.1%}{iv} | {o.category} | reliability {o.reliability_score:.0f} | backtest {o.backtest_support}{price}")
        for w in o.warnings[:3]:
            print(f"      ! {w}")


def cmd_daily(a):
    from src.automation.daily_scanner import run_daily
    st = build_settings(a)
    for r in run_daily(st, use_ml=not a.no_ml, days_ahead=a.days_ahead):
        print(r)


def cmd_schedule(a):
    from src.automation.daily_scanner import schedule_loop
    schedule_loop(a.at, settings=build_settings(a), use_ml=not a.no_ml)


def cmd_backtest(a):
    from src.data_collection import repository
    from database.models import BacktestRun, get_session
    import json
    sport = a.sport if a.sport in ("football", "basketball") else None
    if not sport or not a.league:
        sys.exit("backtest needs --sport football|basketball and --league CODE")
    out_dir = config.REPORTS_DIR / "backtests"
    for lg in [c.strip().upper() for c in a.league.split(",")]:
        print(f"Backtesting {sport} {lg} from {a.start} ...", flush=True)
        if sport == "football":
            from src.football import backtest as B
            hist = repository.load_football_history(lg, a.seasons or None).data
        else:
            from src.basketball import backtest as B
            hist = repository.load_basketball_history(lg, a.seasons or None).data
        res = B.run(lg, hist, a.start, a.end, refit_days=a.refit_days, use_ml=not a.no_ml)
        res.save(out_dir)
        print(res.headline().to_string())
        print(res.by_group.to_string(index=False))
        print(res.buckets.to_string(index=False))
        if not res.betting.empty:
            print(res.betting.to_string(index=False))
        s = get_session()
        try:
            s.add(BacktestRun(sport=sport, league=lg, test_start=res.info.get("test_start"), test_end=res.info.get("test_end"),
                              headline=res.headline().reset_index().to_json(orient="records"),
                              info=json.dumps(res.info, default=str), report_path=str(out_dir / f"{sport}_{lg}_report.md")))
            s.commit()
        finally:
            s.close()
        print(f"Report: {out_dir / f'{sport}_{lg}_report.md'}")


def cmd_backtest_props(a):
    """Walk-forward check of the player projection model on recent box scores."""
    from src.basketball.player_models import evaluate_player_model
    from src.common import metrics as M
    from src.data_collection import espn, repository
    from src.data_collection.http_client import SourceUnavailable
    lg = config.BASKETBALL_LEAGUES[a.league.upper()]
    hist = repository.load_basketball_history(lg.code).data
    games = hist[hist["status"] == "final"].tail(a.games)
    logs = []
    for i, (gid, d) in enumerate(zip(games["game_id"], games["date"])):
        try:
            s, _ = espn.fetch_basketball_summary(lg.espn_path, gid.replace("espn-", ""))
        except SourceUnavailable as exc:
            print("skip", gid, exc)
            continue
        df = pd.DataFrame(s["players"])
        if not df.empty:
            logs.append(df.assign(date=d))
        if i % 50 == 0:
            print(f"{i}/{len(games)} box scores", flush=True)
    logs = pd.concat(logs, ignore_index=True)
    logs = logs[~logs["dnp"]]
    ev = evaluate_player_model(logs)
    out = config.REPORTS_DIR / "backtests" / f"basketball_{lg.code}_props_eval.csv"
    ev.to_csv(out, index=False)
    print(f"{len(ev)} player-game predictions from {logs['event_id'].nunique()} games")
    for stat, g in ev.groupby("stat"):
        s = M.summarise_binary(g["p_over"], g["outcome"])
        mae = float((g["mean"] - g["actual"]).abs().mean())
        print(f"{stat}: n={s['n']} brier={s['brier']:.4f} mean_pred={s['mean_pred']:.3f} hit_rate={s['hit_rate']:.3f} MAE={mae:.2f}")
        print(M.calibration_table(g["p_over"], g["outcome"], bins=(0, .4, .45, .5, .55, .6, 1.0001)).to_string(index=False))
    print(f"saved {out}")


def cmd_report(a):
    """Rebuild a day's report from saved analyses with the current thresholds
    (no new data is fetched and no model is re-run)."""
    import json
    from src.automation.report_generator import write_reports
    from src.common.opportunities import find_opportunities
    from src.common.types import MatchPrediction
    from src.research.agent import ScanResult, describe
    day = str(parse_day(a.date))
    files = sorted((config.ANALYSES_DIR / day).glob("*.json"))
    if not files:
        sys.exit(f"no saved analyses for {day} – run `python main.py scan --date {day}` first")
    fields = MatchPrediction.__dataclass_fields__
    preds = [MatchPrediction(**{k: v for k, v in json.loads(f.read_text()).items() if k in fields}) for f in files]
    old = config.REPORTS_DIR / day / "report.json"
    prev = json.loads(old.read_text()) if old.exists() else {}
    st = build_settings(a)
    res = ScanResult(day, predictions=[p for p in preds if p.sport in st.sports],
                     limitations=prev.get("limitations", []), steps=prev.get("steps", []),
                     started_at=prev.get("started_at", ""), finished_at=prev.get("finished_at", ""))
    res.opportunities = find_opportunities(res.predictions, st.thresholds, st.markets, st.min_reliability, describe)
    paths = write_reports(res)
    print_opportunities(res)
    print("Reports:", {k: str(v) for k, v in paths.items()})


def cmd_settle(a):
    from src.common import performance_tracker as PT
    print(PT.update())


def cmd_performance(a):
    from src.common import performance_tracker as PT
    df = PT.load_predictions()
    if df.empty:
        print("No stored predictions yet.")
        return
    print(df["status"].value_counts().to_string())
    print(PT.performance_summary(df, ["sport", "market_group"]).to_string(index=False))
    print(PT.performance_summary(df[df["is_opportunity"]], ["sport", "confidence_label"]).to_string(index=False))
    print(PT.deterioration_report(df).to_string(index=False))


def cmd_update(a):
    from src.data_collection import repository
    sports = ["football", "basketball"] if a.sport in (None, "all") else [a.sport]
    leagues = [c.strip().upper() for c in a.league.split(",")] if a.league else None
    if "football" in sports:
        for lg in leagues or config.FOOTBALL_LEAGUES:
            if lg in config.FOOTBALL_LEAGUES:
                b = repository.load_football_history(lg)
                print(f"football {lg}: {len(b.data)} matches; limitations: {b.limitations[:3]}")
    if "basketball" in sports:
        for lg in leagues or config.BASKETBALL_LEAGUES:
            if lg in config.BASKETBALL_LEAGUES:
                b = repository.load_basketball_history(lg)
                print(f"basketball {lg}: {len(b.data)} games; limitations: {b.limitations[:3]}")


def cmd_sources(a):
    from src.data_collection.http_client import HttpClient, SourceUnavailable
    from src.data_collection.optional_apis import ApiFootball, FootballDataOrg, OddsApi
    c = HttpClient(delay=0)
    checks = [
        ("football-data.co.uk (results, stats, odds)", "https://www.football-data.co.uk/fixtures.csv", {}),
        ("ESPN public API (fixtures, box scores, injuries)", "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard", {}),
        ("International results (GitHub)", "https://raw.githubusercontent.com/martj42/international_results/master/results.csv", {}),
        ("EuroLeague API", "https://api-live.euroleague.net/v2/competitions/E/seasons", {}),
        ("Open-Meteo weather", "https://api.open-meteo.com/v1/forecast?latitude=51.5&longitude=-0.1&hourly=temperature_2m", {}),
    ]
    for name, url, hdr in checks:
        try:
            r = c.get(url, name, headers=hdr, ttl_hours=0, retries=1)
            print(f"OK    {name}  ({len(r.content)} bytes)")
        except SourceUnavailable as exc:
            print(f"FAIL  {name}: {exc}")
    for name, api in (("API-Football", ApiFootball()), ("The Odds API", OddsApi()), ("football-data.org", FootballDataOrg())):
        print(f"{'KEY ' if api.enabled else 'n/a '}  {name}: {'key configured' if api.enabled else 'no key (optional)'}")


def cmd_validation_summary(a):
    """Compile every saved backtest into reports/VALIDATION.md."""
    import json
    base = config.REPORTS_DIR / "backtests"
    runs = sorted(p.name.replace("_info.json", "") for p in base.glob("*_info.json"))
    if not runs:
        sys.exit("no backtests found – run `python main.py backtest ...` first")
    L = ["# Validation summary (walk-forward backtests on real data)", "",
         "All numbers are from the TEST part of each walk-forward backtest (weights and calibration were learned on the",
         "earlier VALIDATION part). Brier score: lower is better. `bookmaker` = opening prices with margin removed.", "",
         "## Overview", "",
         "| Run | Test period | Matches | Ensemble Brier* | Base-rate Brier* | Bookmaker Brier (1X2/ML home)** | Bands supported |",
         "|---|---|---|---|---|---|---|"]
    details = []
    for r in runs:
        info = json.loads((base / f"{r}_info.json").read_text())["info"]
        summ = pd.read_csv(base / f"{r}_summary.csv")
        bg = pd.read_csv(base / f"{r}_by_group.csv") if (base / f"{r}_by_group.csv").stat().st_size > 5 else pd.DataFrame()
        bk = pd.read_csv(base / f"{r}_buckets.csv") if (base / f"{r}_buckets.csv").stat().st_size > 5 else pd.DataFrame()
        shared = [m for m, g in summ.groupby("market") if {"ensemble_calibrated", "base_rate"} <= set(g["model"])]
        def pooled(model):
            g = summ[(summ["model"] == model) & summ["market"].isin(shared)]
            return float(np.average(g["brier"], weights=g["n"])) if len(g) else float("nan")
        home_key = "1X2:home" if r.startswith("football") else "ML:home"
        bm = bg[bg["market"] == home_key]["bookmaker"].iloc[0] if not bg.empty and "bookmaker" in bg and (bg["market"] == home_key).any() else None
        ens_home = bg[bg["market"] == home_key]["ensemble_calibrated"].iloc[0] if not bg.empty and (bg["market"] == home_key).any() else None
        sup = f"{int(bk['supported'].fillna(False).astype(bool).sum())}/{int((bk['n'] > 0).sum())}" if not bk.empty and "supported" in bk else "–"
        bm_txt = f"{bm:.4f} (ensemble {ens_home:.4f})" if bm is not None and pd.notna(bm) else "n/a"
        L.append(f"| {r} | {info.get('test_start')} → {info.get('test_end')} | {info.get('n_matches')} | {pooled('ensemble_calibrated'):.4f} | "
                 f"{pooled('base_rate'):.4f} | {bm_txt} | {sup} |")
        md = (base / f"{r}_report.md")
        if md.exists():
            details.append(md.read_text().replace("# Backtest", "## Backtest", 1).replace("\n## ", "\n### "))
    L += ["", "\\* pooled over markets with both ensemble and base-rate predictions. "
          "\\*\\* bookmaker baseline exists only where historical prices are available (football-data.co.uk leagues).", ""]
    for pe in sorted(base.glob("basketball_*_props_eval.csv")):
        from src.common import metrics as M
        ev = pd.read_csv(pe)
        L += [f"## Player projections – {pe.name.split('_')[1]} (walk-forward, each game predicted from earlier games)", "",
              "Line = the projection's median − 0.5 for each player-game.", "",
              "| Stat | n | Mean predicted P(over) | Observed hit rate | Brier | MAE of mean |", "|---|---|---|---|---|---|"]
        for stat, g in ev.groupby("stat"):
            sm = M.summarise_binary(g["p_over"], g["outcome"])
            L.append(f"| {stat} | {sm['n']} | {sm['mean_pred']:.3f} | {sm['hit_rate']:.3f} | {sm['brier']:.4f} | "
                     f"{(g['mean'] - g['actual']).abs().mean():.2f} |")
        L += ["", "Interpretation: points and rebounds are close to calibrated but slightly conservative (players go over "
              "a little more often than predicted); for low-assist players the over-probability is clearly too low. "
              "Treat player probabilities as indicative only.", ""]
    out = config.REPORTS_DIR / "VALIDATION.md"
    out.write_text("\n".join(L + details))
    print(f"wrote {out}")


def cmd_dashboard(a):
    app = Path(__file__).resolve().parent / "dashboard" / "app.py"
    subprocess.call([sys.executable, "-m", "streamlit", "run", str(app)])


def main(argv=None):
    p = argparse.ArgumentParser(description="Multi-Sport AI Prediction Agent")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--sport", default="all", choices=["all", "football", "basketball"])
        sp.add_argument("--league", help="comma-separated league codes, e.g. EPL,LALIGA,NBA")
        sp.add_argument("--market", help="comma-separated market groups, e.g. 1X2,OU,BTTS,ML,SPREAD,TOTAL")
        sp.add_argument("--min-prob", type=float, help="minimum probability (default 0.60)")
        sp.add_argument("--min-quality", type=float, help="minimum data-quality score 0-1 (default 0.60)")
        sp.add_argument("--max-disagreement", type=float, help="max std-dev between model families (default 0.12)")
        sp.add_argument("--min-confidence", type=float, help="minimum reliability score 0-100")
        sp.add_argument("--no-ml", action="store_true", help="skip ML models (faster)")
        sp.add_argument("--no-props", action="store_true", help="skip player projections")
        sp.add_argument("--include-unvalidated", action="store_true",
                        help="also rank leagues that have no backtest yet (labels marked unverified)")

    s = sub.add_parser("scan", help="analyse one date")
    common(s)
    s.add_argument("--date", default="today", help="today | tomorrow | YYYY-MM-DD")
    s.add_argument("--no-save", action="store_true", help="do not store predictions in the tracker")
    s.set_defaults(func=cmd_scan)

    s = sub.add_parser("daily", help="settle + scan today and tomorrow")
    common(s)
    s.add_argument("--days-ahead", type=int, default=1)
    s.set_defaults(func=cmd_daily)

    s = sub.add_parser("schedule", help="run the daily job every day at a time (local)")
    common(s)
    s.add_argument("--at", default="08:00")
    s.set_defaults(func=cmd_schedule)

    s = sub.add_parser("backtest", help="walk-forward backtest")
    s.add_argument("--sport", required=True, choices=["football", "basketball"])
    s.add_argument("--league", required=True)
    s.add_argument("--start", required=True, help="first date of the predicted period (YYYY-MM-DD)")
    s.add_argument("--end", default=None)
    s.add_argument("--seasons", type=int, default=None, help="seasons of history to load")
    s.add_argument("--refit-days", type=int, default=7)
    s.add_argument("--no-ml", action="store_true")
    s.set_defaults(func=cmd_backtest)

    s = sub.add_parser("report", help="rebuild a day's report from saved analyses (current thresholds)")
    common(s)
    s.add_argument("--date", default="today")
    s.set_defaults(func=cmd_report)

    s = sub.add_parser("backtest-props", help="walk-forward check of player projections")
    s.add_argument("--league", default="NBA")
    s.add_argument("--games", type=int, default=300, help="most recent completed games to use")
    s.set_defaults(func=cmd_backtest_props)

    sub.add_parser("settle", help="fetch results and settle predictions").set_defaults(func=cmd_settle)
    sub.add_parser("performance", help="live performance summary").set_defaults(func=cmd_performance)
    s = sub.add_parser("update-data", help="download/refresh history")
    s.add_argument("--sport", default="all")
    s.add_argument("--league")
    s.set_defaults(func=cmd_update)
    sub.add_parser("sources", help="check data source availability").set_defaults(func=cmd_sources)
    sub.add_parser("dashboard", help="launch the Streamlit dashboard").set_defaults(func=cmd_dashboard)
    sub.add_parser("validation-summary", help="compile all backtests into reports/VALIDATION.md").set_defaults(func=cmd_validation_summary)

    a = p.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    a.func(a)


if __name__ == "__main__":
    main()
