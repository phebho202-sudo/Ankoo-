# API configuration guide

The system works **without any API key**. Keys only add data the free sources
lack. Keys are read from environment variables, optionally from a `.env` file in
the project folder (never commit it; it is git-ignored).

```bash
cp .env.example .env      # then edit .env
python main.py sources    # shows which sources are reachable and which keys are set
```

## API-Football (recommended for football team news)

1. Create an account at <https://dashboard.api-football.com/register> (free plan: 100 requests/day).
2. Copy the key from the dashboard into `.env`: `API_FOOTBALL_KEY=...`
3. Effect: for each fixture the agent looks up the API-Football fixture id, then
   fetches **injuries/suspensions** and, close to kick-off, **confirmed lineups and
   formations**. The dossier shows them with source and retrieval time, and the
   data-quality score rises (team news component).
4. Budget: about 3 requests per fixture (fixtures list per league-day, injuries,
   lineups). With the free plan, restrict scans to the leagues you care about
   (`--league EPL,LALIGA`).

## The Odds API (live prices for edge / value)

1. Get a key at <https://the-odds-api.com> (free: 500 credits/month; one region and
   market set per call costs 1 credit per market).
2. `.env`: `ODDS_API_KEY=...`
3. The client (`src/data_collection/optional_apis.py::OddsApi`) returns the median and
   best decimal price across bookmakers for h2h, spreads and totals. Sport keys are
   in `config.py` (`odds_api_key` per league).
   Football 1X2 and O/U 2.5 prices already come free from football-data.co.uk's
   fixtures file, and ESPN shows DraftKings lines for many basketball games.

## football-data.org (optional fixtures fallback)

1. Register at <https://www.football-data.org/client/register>.
2. `.env`: `FOOTBALL_DATA_ORG_KEY=...`

## Behaviour settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `MSA_MIN_PROB` | 0.60 | minimum probability for the opportunity list |
| `MSA_MIN_DATA_QUALITY` | 0.60 | minimum data-quality score |
| `MSA_FOOTBALL_SEASONS` | 4 | seasons of football history to load |
| `MSA_BASKETBALL_SEASONS` | 3 | seasons of basketball history |
| `MSA_REQUEST_DELAY` | 0.6 | seconds between requests to the same host |
| `MSA_MC_SIMS` | 20000 | Monte Carlo simulations per match |
| `MSA_DATA_DIR`, `MSA_REPORTS_DIR`, `MSA_DB_URL` | `./data`, `./reports`, SQLite | storage locations |

## Network / firewall

Hosts contacted: `www.football-data.co.uk` (redirects to `football-data.co.uk`),
`site.api.espn.com`, `raw.githubusercontent.com`, and – only if configured or
used – `v3.football.api-sports.io`, `api.the-odds-api.com`, `api.football-data.org`,
`api-live.euroleague.net`, `api.open-meteo.com`, `geocoding-api.open-meteo.com`.
