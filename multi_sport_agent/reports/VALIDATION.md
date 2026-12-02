# Validation summary (walk-forward backtests on real data)

All numbers are from the TEST part of each walk-forward backtest (weights and calibration were learned on the
earlier VALIDATION part). Brier score: lower is better. `bookmaker` = opening prices with margin removed.

## Overview

| Run | Test period | Matches | Ensemble Brier* | Base-rate Brier* | Bookmaker Brier (1X2/ML home)** | Bands supported |
|---|---|---|---|---|---|---|
| basketball_NBA | 2026-01-24 → 2026-12-02 | 1629 | 0.1969 | 0.2182 | n/a | 3/4 |
| football_EPL | 2025-05-16 → 2026-11-29 | 880 | 0.1931 | 0.2001 | n/a | 4/4 |

\* pooled over markets with both ensemble and base-rate predictions. \*\* bookmaker baseline exists only where historical prices are available (football-data.co.uk leagues).

## Backtest – basketball / NBA

* Generated: 2026-12-02T16:29:09.253538+00:00
* Predicted period: 2025-10-20 → 2027-01-02 (1629 matches)
* Validation (weights/calibration learned): 2025-10-21 → 2026-01-24
* Test (reported below): 2026-01-24 → 2026-12-02
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| elo | 3.0000 | 2892.0 | 0.2026 | 0.5910 | 0.6895 |
| ensemble_weighted | 3.0000 | 2895.0 | 0.2045 | 0.5966 | 0.6908 |
| random_forest | 3.0000 | 2895.0 | 0.2050 | 0.5967 | 0.6729 |
| ensemble_equal | 3.0000 | 2895.0 | 0.2050 | 0.5978 | 0.6891 |
| ensemble_calibrated | 3.0000 | 2895.0 | 0.2051 | 0.5979 | 0.6905 |
| xgboost | 3.0000 | 2895.0 | 0.2075 | 0.6024 | 0.6753 |
| logistic | 3.0000 | 2895.0 | 0.2091 | 0.6053 | 0.6718 |
| efficiency | 3.0000 | 2892.0 | 0.2179 | 0.6265 | 0.6625 |
| base_rate | 3.0000 | 2895.0 | 0.2501 | 0.6933 | 0.5323 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | efficiency | ensemble_equal | logistic | random_forest | xgboost | elo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_ML:away | brier (lower=better) | 963 | 0.2295 | 0.2295 | 0.2498 | 0.2352 | 0.2292 | 0.2267 | 0.2262 | 0.2283 |  |
| 1H_ML:home | brier (lower=better) | 963 | 0.2311 | 0.2311 | 0.2508 | 0.2364 | 0.2307 | 0.2286 | 0.2283 | 0.2305 |  |
| 1H_TOTAL:over_ref | brier (lower=better) | 963 | 0.2373 | 0.2373 | 0.2503 | 0.2390 | 0.2377 | 0.2419 | 0.2372 | 0.2400 |  |
| ML:away | brier (lower=better) | 965 | 0.2053 | 0.2041 | 0.2498 | 0.2180 | 0.2046 | 0.2088 | 0.2043 | 0.2064 | 0.2026 |
| ML:home | brier (lower=better) | 965 | 0.2053 | 0.2041 | 0.2498 | 0.2180 | 0.2046 | 0.2088 | 0.2043 | 0.2064 | 0.2026 |
| Q1_ML:home | brier (lower=better) | 965 | 0.2418 | 0.2418 | 0.2504 | 0.2444 | 0.2414 | 0.2397 | 0.2408 | 0.2405 |  |
| SPREAD:home_ref | brier (lower=better) | 965 | 0.2047 | 0.2054 | 0.2506 | 0.2177 | 0.2060 | 0.2096 | 0.2063 | 0.2097 | 0.2025 |
| TEAM_TOTAL:home_over_ref | brier (lower=better) | 965 | 0.2241 | 0.2241 | 0.2522 | 0.2268 | 0.2238 | 0.2269 | 0.2251 | 0.2279 |  |
| TOTAL:over_ref | brier (lower=better) | 965 | 0.2294 | 0.2294 | 0.2504 | 0.2288 | 0.2291 | 0.2354 | 0.2333 | 0.2354 |  |
| TOTAL:under_ref | brier (lower=better) | 965 | 0.2294 | 0.2294 | 0.2504 | 0.2288 | 0.2291 | 0.2354 | 0.2333 | 0.2354 |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 877 | 0.6230 | 0.6705 | 0.6439 | 0.6960 | True |
| 0.65-0.75 | 987 | 0.6921 | 0.7173 | 0.6932 | 0.7403 | True |
| 0.75-0.85 | 309 | 0.7884 | 0.8091 | 0.7697 | 0.8431 | True |
| 0.85-1.00 | 33 | 0.8658 | 0.8788 | 0.7558 | 0.9444 | False |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025-26 | base_rate | 6534 | 0.2503 | 0.6938 | 0.5161 | 0.0153 | 0.5004 | 0.4972 |
| 2025-26 | ensemble_calibrated | 6534 | 0.2167 | 0.6235 | 0.6604 | 0.0529 | 0.4987 | 0.4972 |
| 2025-26 | ensemble_weighted | 6534 | 0.2166 | 0.6233 | 0.6596 | 0.0529 | 0.4972 | 0.4972 |
| 2026-27 | base_rate | 3110 | 0.2508 | 0.6947 | 0.5154 | 0.0304 | 0.4893 | 0.4807 |
| 2026-27 | ensemble_calibrated | 3110 | 0.2387 | 0.6697 | 0.5814 | 0.0312 | 0.5007 | 0.4807 |
| 2026-27 | ensemble_weighted | 3110 | 0.2384 | 0.6689 | 0.5833 | 0.0279 | 0.4992 | 0.4807 |
