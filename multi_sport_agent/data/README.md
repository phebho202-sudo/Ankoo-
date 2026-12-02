Runtime data lives here (created automatically):

* `cache/http/` – raw downloads with retrieval timestamps (provenance)
* `football/`, `basketball/` – normalised history snapshots (CSV)
* `models/` – backtest-derived ensemble weights, calibrators, performance profiles
* `analyses/<date>/` – one JSON per analysed match (read by the dashboard)
* `predictions.db` – SQLite prediction log (immutable forecasts + settlements)
