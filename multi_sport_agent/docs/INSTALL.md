# Installation & running guide

## 1. Requirements

* Python **3.11 or newer** (tested with 3.13)
* ~1 GB free disk for caches; internet access to the hosts listed in
  [API_CONFIGURATION.md](API_CONFIGURATION.md#network--firewall)

## 2. Install

```bash
cd multi_sport_agent
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # optional: add API keys (see API_CONFIGURATION.md)
python main.py sources        # check connectivity
python -m pytest -q           # full test suite, ~20 s, no network needed
```

macOS: XGBoost/LightGBM need OpenMP – `brew install libomp` if import fails.

## 3. First run (builds the history cache – a few minutes)

```bash
python main.py update-data --sport football --league EPL,LALIGA,SERIEA,BUNDES,LIGUE1
python main.py update-data --sport basketball --league NBA
```

## 4. Validate before trusting anything: backtests

Backtests produce the evidence the opportunity ranker uses (weights, calibration,
reliability by probability band). Without them every label is marked *unverified*.

```bash
python main.py backtest --sport football --league EPL --start 2024-08-01
python main.py backtest --sport football --league LALIGA,SERIEA,BUNDES,LIGUE1 --start 2024-08-01
python main.py backtest --sport basketball --league NBA --start 2025-10-20
```

Each league takes roughly 3–8 minutes. Reports go to `reports/backtests/`.
Re-run monthly so weights and calibration stay current.

## 5. Daily use

```bash
python main.py daily                       # settle finished games, scan today + tomorrow, write reports
python main.py scan --date tomorrow --sport football --league EPL --market 1X2,OU,BTTS --min-prob 0.65
python main.py scan --date today --sport basketball --league NBA --no-props
python main.py performance                 # live track record
python main.py dashboard                   # http://localhost:8501
```

Options for `scan`/`daily`: `--sport`, `--league`, `--date`, `--market`,
`--min-prob`, `--min-quality`, `--max-disagreement`, `--min-confidence`
(reliability score), `--no-ml` (faster), `--no-props`, `--no-save`.

Reports: `reports/<date>/report.md|.html|.json`; per-match analyses for the
dashboard: `data/analyses/<date>/`.

## 6. Automate

**Linux/macOS (cron)** – every day at 08:10 and again at 17:10 (fresher team news):

```cron
10 8,17 * * * cd /path/to/multi_sport_agent && .venv/bin/python main.py daily >> reports/daily.log 2>&1
```

**Windows Task Scheduler** – action `C:\path\to\.venv\Scripts\python.exe`,
arguments `main.py daily`, start in `C:\path\to\multi_sport_agent`.

Or keep a terminal open: `python main.py schedule --at 08:10`.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| `FAIL football-data.co.uk` | Check connectivity; the site redirects `www.` to the bare domain – allow both. Cached data keeps working offline. |
| A fixture shows "team could not be matched" | Add the alias to `_FD_ALIASES` in `src/data_collection/repository.py`. |
| "no backtest for this league" warnings | Run the backtest for that league. |
| Slow first scan | First run downloads several seasons; later runs use the cache. Use `--no-ml` for quick looks. |
