# Backtest – basketball / NBA

* Generated: 2026-12-02T16:55:27.929484+00:00
* Predicted period: 2025-10-20 → 2027-01-02 (1629 matches)
* Validation (weights/calibration learned): 2025-10-21 → 2026-01-24
* Test (reported below): 2026-01-24 → 2026-12-02
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| elo | 3.0000 | 2892.0 | 0.2026 | 0.5910 | 0.6898 |
| ensemble_weighted | 3.0000 | 2895.0 | 0.2043 | 0.5957 | 0.6912 |
| ensemble_calibrated | 3.0000 | 2895.0 | 0.2052 | 0.5980 | 0.6891 |
| ensemble_equal | 3.0000 | 2895.0 | 0.2052 | 0.5980 | 0.6891 |
| random_forest | 3.0000 | 2895.0 | 0.2053 | 0.5974 | 0.6691 |
| xgboost | 3.0000 | 2895.0 | 0.2075 | 0.6025 | 0.6729 |
| logistic | 3.0000 | 2895.0 | 0.2091 | 0.6053 | 0.6718 |
| efficiency | 3.0000 | 2892.0 | 0.2179 | 0.6262 | 0.6670 |
| base_rate | 3.0000 | 2895.0 | 0.2500 | 0.6933 | 0.5320 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | efficiency | ensemble_equal | logistic | random_forest | xgboost | elo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_ML:away | brier (lower=better) | 963 | 0.2286 | 0.2286 | 0.2498 | 0.2340 | 0.2287 | 0.2267 | 0.2266 | 0.2287 |  |
| 1H_ML:home | brier (lower=better) | 963 | 0.2308 | 0.2301 | 0.2508 | 0.2349 | 0.2301 | 0.2286 | 0.2286 | 0.2305 |  |
| 1H_TOTAL:over_ref | brier (lower=better) | 963 | 0.2369 | 0.2369 | 0.2503 | 0.2382 | 0.2372 | 0.2419 | 0.2377 | 0.2391 |  |
| ML:away | brier (lower=better) | 965 | 0.2052 | 0.2038 | 0.2498 | 0.2179 | 0.2047 | 0.2088 | 0.2048 | 0.2065 | 0.2026 |
| ML:home | brier (lower=better) | 965 | 0.2052 | 0.2038 | 0.2498 | 0.2179 | 0.2047 | 0.2088 | 0.2048 | 0.2065 | 0.2026 |
| Q1_ML:home | brier (lower=better) | 965 | 0.2412 | 0.2412 | 0.2504 | 0.2434 | 0.2409 | 0.2397 | 0.2410 | 0.2406 |  |
| SPREAD:home_ref | brier (lower=better) | 965 | 0.2052 | 0.2052 | 0.2506 | 0.2179 | 0.2062 | 0.2096 | 0.2064 | 0.2096 | 0.2024 |
| TEAM_TOTAL:home_over_ref | brier (lower=better) | 965 | 0.2239 | 0.2239 | 0.2522 | 0.2265 | 0.2236 | 0.2269 | 0.2255 | 0.2273 |  |
| TOTAL:over_ref | brier (lower=better) | 965 | 0.2303 | 0.2303 | 0.2504 | 0.2296 | 0.2297 | 0.2353 | 0.2340 | 0.2358 |  |
| TOTAL:under_ref | brier (lower=better) | 965 | 0.2303 | 0.2303 | 0.2504 | 0.2296 | 0.2297 | 0.2353 | 0.2340 | 0.2358 |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 903 | 0.6239 | 0.6368 | 0.6101 | 0.6626 | True |
| 0.65-0.75 | 1016 | 0.6934 | 0.7274 | 0.7038 | 0.7497 | True |
| 0.75-0.85 | 316 | 0.7883 | 0.8133 | 0.7746 | 0.8466 | True |
| 0.85-1.00 | 24 | 0.8655 | 0.8750 | 0.7251 | 0.9489 | False |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025-26 | base_rate | 6534 | 0.2503 | 0.6937 | 0.5162 | 0.0152 | 0.5004 | 0.4972 |
| 2025-26 | ensemble_calibrated | 6534 | 0.2168 | 0.6237 | 0.6618 | 0.0555 | 0.4987 | 0.4972 |
| 2025-26 | ensemble_weighted | 6534 | 0.2164 | 0.6230 | 0.6619 | 0.0551 | 0.4973 | 0.4972 |
| 2026-27 | base_rate | 3110 | 0.2507 | 0.6947 | 0.5154 | 0.0304 | 0.4893 | 0.4807 |
| 2026-27 | ensemble_calibrated | 3110 | 0.2385 | 0.6691 | 0.5904 | 0.0406 | 0.5019 | 0.4807 |
| 2026-27 | ensemble_weighted | 3110 | 0.2381 | 0.6681 | 0.5936 | 0.0398 | 0.5006 | 0.4807 |
