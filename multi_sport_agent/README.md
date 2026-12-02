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
python -m pytest -q                                   # test suite (offline, ~20 s)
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

## Validation results (real data, walk-forward, TEST period only)

| Run | Test period | Matches | Ensemble Brier* | Base-rate Brier* | Bookmaker Brier (1X2/ML home)** | Bands supported |
|---|---|---|---|---|---|---|
| basketball_NBA | 2026-01-24 → 2026-12-02 | 1629 | 0.1969 | 0.2181 | n/a | 3/4 |
| basketball_NCAAM | 2026-02-02 → 2026-12-02 | 6094 | 0.1914 | 0.2176 | n/a | 4/4 |
| basketball_WNBA | 2025-09-08 → 2026-11-01 | 662 | 0.1972 | 0.2165 | n/a | 3/4 |
| football_BUNDES | 2025-05-04 → 2026-11-29 | 711 | 0.1846 | 0.1973 | 0.2012 (ensemble 0.2050) | 4/4 |
| football_CHAMP | 2025-04-12 → 2026-11-29 | 1316 | 0.1938 | 0.1961 | 0.2307 (ensemble 0.2377) | 4/4 |
| football_EPL | 2025-05-16 → 2026-11-29 | 880 | 0.1917 | 0.2001 | 0.2178 (ensemble 0.2236) | 4/4 |
| football_EREDIV | 2025-05-10 → 2026-11-29 | 733 | 0.1800 | 0.1930 | 0.2120 (ensemble 0.2133) | 3/4 |
| football_INTL | 2025-06-10 → 2026-11-17 | 2886 | 0.1736 | 0.2050 | n/a | 4/4 |
| football_LALIGA | 2025-05-13 → 2026-11-30 | 899 | 0.1826 | 0.1962 | 0.2086 (ensemble 0.2157) | 4/4 |
| football_LIGUE1 | 2025-04-19 → 2026-11-29 | 720 | 0.1935 | 0.2024 | 0.2184 (ensemble 0.2271) | 3/4 |
| football_MLS | 2025-09-17 → 2026-11-29 | 1055 | 0.1885 | 0.1945 | n/a | 4/4 |
| football_PRIMEIRA | 2025-04-29 → 2026-11-30 | 713 | 0.1801 | 0.2005 | 0.1860 (ensemble 0.1876) | 3/4 |
| football_SAUDI | 2025-12-29 → 2026-11-28 | 521 | 0.1802 | 0.2027 | n/a | 3/4 |
| football_SERIEA | 2025-05-09 → 2026-11-30 | 890 | 0.1875 | 0.2011 | 0.1997 (ensemble 0.2067) | 4/4 |
| football_UCL | 2026-01-28 → 2026-11-25 | 276 | 0.1790 | 0.1969 | n/a | 3/4 |
| football_UEL | 2026-02-19 → 2026-11-26 | 272 | 0.1941 | 0.2031 | n/a | 4/4 |

Brier score, lower is better (pooled across all evaluated markets for the ensemble/base-rate columns;
home-win market only for the bookmaker column).

What this shows – plainly:

* The ensemble **beats league base rates in all 16 competitions** tested. The smallest gains are in
  the English Championship (0.1938 vs 0.1961) and MLS (0.1885 vs 0.1945).
* Probability bands are generally well calibrated. Under the strict rule (the 90% lower bound of the
  hit rate must reach the band's floor) these bands fail and therefore carry a warning when used live:
  60–65% in Eredivisie, Ligue 1, Primeira Liga (hit rates ≈62.5–63%, intervals dip just below 60%)
  and Saudi Pro League (60.7%); 65–75% in the Champions League (66.4% observed vs 69.9% predicted –
  over-confident); 85%+ in NBA and WNBA (only 24 and 4 cases).
* **Bookmaker opening prices are better than the models on the home-win market in every league with
  price history** (by 0.001–0.009 Brier). The models do not "beat the market"; betting simulations
  give ROI confidence intervals that include zero. Treat any "edge" flag sceptically.
* Player projections (NBA, 8,481 player-games): points/rebounds close to calibrated but slightly
  conservative; assist over-probabilities for low-assist players are too low.

Full per-league reports: [reports/VALIDATION.md](reports/VALIDATION.md) and `reports/backtests/`.
Sample daily reports: `reports/<date>/report.html`.
