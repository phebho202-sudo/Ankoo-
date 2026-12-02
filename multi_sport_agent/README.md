# Multi-Sport AI Prediction Agent (football ⚽ + basketball 🏀)

An evidence-first research and prediction system that finds upcoming games,
collects real statistics with source + timestamp for every number, runs several
independent model families, compares them honestly, validates everything with
leak-free walk-forward backtests, logs every forecast immutably before kick-off
and tracks its own live performance.

> **Read this first.** Probabilities are estimates, not guarantees. In walk-forward
> tests the ensemble clearly beats naive base rates, but it only roughly *matches*
> bookmaker prices (opening prices, margin removed) and trails them on some markets, e.g. EPL home wins. No
> long-run betting profit is demonstrated – the ROI confidence intervals include
> zero. The software tells you when evidence is thin instead of hiding it.

## What it does

| Part | Implementation |
|---|---|
| Football engine | Poisson, Dixon-Coles, xG model, Elo, Logistic Regression, Random Forest, XGBoost, LightGBM, Monte Carlo, ensemble – `src/football/` |
| Football markets | 1X2, double chance, draw no bet, totals 0.5–4.5 / unders, BTTS, team goals, clean sheets, half-time result, 1st/2nd-half totals, correct score, Asian handicap (incl. pushes) |
| Basketball engine | Elo, opponent-adjusted efficiency + pace model, Logistic Regression, Random Forest, XGBoost, Monte Carlo, ensemble – `src/basketball/` |
| Basketball markets | winner, spread + alternative lines, totals, team totals, 1st-half winner/total, 1st-quarter winner, quarter totals |
| Player props | points, rebounds, assists, P+R+A – **only** after verifying availability on the live injury report, expected minutes and recent history |
| Research agent | `src/research/agent.py`: fixtures → stats → history → injuries → form → strength → models → comparison → probabilities → ranking → report |
| Multi-model agreement | family-level voting, between-family SD, **effective number of independent models** from historical correlations |
| Best opportunities | configurable 60/65/75/85% bands, data-quality / agreement / specificity filters, backtest-evidence check with explicit warnings, never forces picks |
| Backtesting | walk-forward, validation→test split, base-rate and bookmaker baselines, Brier, log loss, ECE, reliability bands, ROI (opening prices) and CLV (closing prices) |
| Performance tracker | SQLite log; triggers forbid late inserts and edits; versioned re-scans; automatic settlement; deterioration + calibration tests |
| Dashboard | Streamlit, 11 sections incl. a detailed page per match |
| Automation | `python main.py daily` (+ cron / Task Scheduler / built-in scheduler) |

Coverage: Premier League, Championship, La Liga, Serie A, Bundesliga, Ligue 1,
Primeira Liga, Eredivisie, Saudi Pro League, MLS, Champions/Europa/Conference
League, internationals; NBA, WNBA, NCAA men/women, EuroLeague.

## Quick start

```bash
cd multi_sport_agent
pip install -r requirements.txt
python -m pytest -q                                   # 63 tests
python main.py backtest --sport football --league EPL --start 2024-08-01
python main.py backtest --sport basketball --league NBA --start 2025-10-20
python main.py daily                                  # settle + scan today & tomorrow
python main.py dashboard
```

Full guides: [docs/INSTALL.md](docs/INSTALL.md) ·
[docs/API_CONFIGURATION.md](docs/API_CONFIGURATION.md) ·
[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) · [docs/METHODOLOGY.md](docs/METHODOLOGY.md)

## Data sources (no key needed)

* **football-data.co.uk** – results, half-time scores, shots, xG (2026/27+), opening & closing odds
* **ESPN public API** – fixtures, box scores, quarter scores, player lines, injury reports, lineups
* **martj42/international_results** – every international since 1872 (CC0)

Optional keys add football injuries/lineups (API-Football), live odds (The Odds
API) and a fixtures fallback (football-data.org). Understat, Basketball Reference
and stats.nba.com were evaluated and **not** scraped (terms / blocking) – see
[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

## Project layout

```
multi_sport_agent/
  main.py  config.py  requirements.txt  .env.example
  src/
    data_collection/   http_client (cache+provenance), football_data_uk, espn, international, optional_apis, repository
    data_validation/   validators
    feature_engineering/ football_features, basketball_features (leak-free, as-of kick-off)
    football/          poisson, dixon_coles, elo, xg_model, ml_models, markets, predictions, backtest
    basketball/        elo, efficiency, pace_model, player_models, ml_models, markets, predictions, backtest
    common/            ensemble, monte_carlo, backtesting, metrics, probability_calibration,
                       performance_tracker, opportunities, ml_models, types
    research/          agent, dossier
    automation/        daily_scanner, report_generator
  dashboard/app.py     database/models.py     tests/     docs/     reports/
```

## Validation results

See [reports/VALIDATION.md](reports/VALIDATION.md) for the backtests run while
building this (real data, walk-forward, test period only), and
`reports/<date>/report.html` for sample daily reports.
