# Data sources – evaluation and integration

Every number the system uses carries its **source URL and UTC retrieval time**
(`data/cache/http/*.meta.json`, `source`/`source_url`/`retrieved_at` columns, and
the provenance fields in each match dossier). Missing data stays missing: a model
that lacks an input says so instead of inventing it.

## Integrated and verified (tested live while building)

| Source | Used for | Access | Terms / limits | History |
|---|---|---|---|---|
| **football-data.co.uk** | Results, half-time scores, shots, shots on target, corners, cards, **xG (2026/27 onward)**, opening **and closing** odds (1X2, O/U 2.5, Asian handicap) for EPL, Championship, La Liga, Serie A, Bundesliga, Ligue 1, Primeira Liga, Eredivisie (+ 2nd tiers as feeder data); upcoming fixtures with prices (`fixtures.csv`) | Free CSV download, no key | Free for personal use; please don't hammer it (default 0.6 s delay + permanent cache for finished seasons) | 1993→ (stats from ~2000, closing odds from 2019/20) |
| **ESPN public site API** (`site.api.espn.com`) | Soccer fixtures/results/shots/possession/goal timings/lineups (Saudi Pro League, MLS, UEFA competitions, domestic leagues for the European pool, internationals); basketball fixtures, scores, quarter line scores, team box scores, full player box scores, **injury reports**, DraftKings lines when shown | Undocumented public JSON, no key | Not an official/contracted API: it can change without notice and is for personal, non-commercial use. Cached and throttled. | Several seasons via month-range queries (`dates=YYYYMM`) |
| **martj42/international_results** (GitHub, CC0) | All senior men's international results since 1872 | Free | CC0 | 1872→ |

## Integrated, key required (optional – inert without a key)

| Source | Adds | Free tier | Notes |
|---|---|---|---|
| **API-Football** (api-sports.io) | Football injuries & suspensions, confirmed lineups, formations, coaches | 100 requests/day | Best value add for football team news. `API_FOOTBALL_KEY` |
| **The Odds API** | Live prices (h2h/spreads/totals) from many books, for value/edge calculation | 500 credits/month | Historical odds need a paid plan. `ODDS_API_KEY` |
| **football-data.org** | Fixtures fallback (top competitions) | 10 req/min | `FOOTBALL_DATA_ORG_KEY` |
| **EuroLeague live API** | EuroLeague schedule & results | No key | Implemented from the published endpoint layout; could not be reached from the build environment – it fails soft and reports the limitation. |
| **Open-Meteo** | Weather at the venue city | No key | Used when a fixture comes with a venue city (ESPN fixtures). |

## Evaluated but not integrated

| Source | Reason |
|---|---|
| **Understat** | Excellent xG, but no public API and its terms do not permit scraping. football-data.co.uk now provides xG, and a shots-based proxy is fitted where xG is missing. |
| **Basketball Reference / Sports Reference** | Terms of use prohibit automated scraping and rate-limit aggressively (bans after ~20 req/min). ESPN box scores give the same box-score fields. |
| **stats.nba.com / nba_api** | Blocks most non-browser clients (cloud IPs especially); unreliable for unattended runs. ESPN covers the needed fields. |
| **Sportmonks** | Good paid API (xG, lineups, odds); a client can be added like `ApiFootball` if you subscribe. |
| **FiveThirtyEight Elo data** | Discontinued. Elo is computed from results instead. |

## Data that cannot be sourced for free (reported as limitations)

* Football **injuries/suspensions and probable lineups** – need API-Football (or similar). ESPN publishes lineups only shortly before kick-off.
* **Managerial changes, motivation, pitch condition** – no structured free source. The dossier gives standings context (gap to top / relegation zone) instead.
* **Historical basketball odds** – needed for basketball ROI/CLV backtests; not free.
* **Turnovers / offensive rebounds** for every basketball game – only in per-game summaries. Possessions use the exact formula where available and a measured/declared approximation otherwise (flagged).
