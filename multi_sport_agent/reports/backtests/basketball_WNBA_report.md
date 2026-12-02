# Backtest – basketball / WNBA

* Generated: 2026-12-02T16:56:58.962252+00:00
* Predicted period: 2025-05-15 → 2026-11-02 (662 matches)
* Validation (weights/calibration learned): 2025-05-16 → 2025-09-08
* Test (reported below): 2025-09-08 → 2026-11-01
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| elo | 3.0000 | 1158.0 | 0.2092 | 0.6064 | 0.6710 |
| ensemble_calibrated | 3.0000 | 1164.0 | 0.2119 | 0.6126 | 0.6572 |
| ensemble_weighted | 3.0000 | 1164.0 | 0.2119 | 0.6126 | 0.6572 |
| ensemble_equal | 3.0000 | 1164.0 | 0.2136 | 0.6164 | 0.6521 |
| random_forest | 3.0000 | 1164.0 | 0.2140 | 0.6182 | 0.6787 |
| xgboost | 3.0000 | 1164.0 | 0.2202 | 0.6327 | 0.6684 |
| efficiency | 3.0000 | 1158.0 | 0.2279 | 0.6475 | 0.6192 |
| logistic | 3.0000 | 1164.0 | 0.2313 | 0.6646 | 0.6246 |
| base_rate | 3.0000 | 1164.0 | 0.2480 | 0.6891 | 0.5404 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | efficiency | ensemble_equal | logistic | random_forest | xgboost | elo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_ML:away | brier (lower=better) | 388 | 0.2268 | 0.2268 | 0.2416 | 0.2328 | 0.2268 | 0.2308 | 0.2240 | 0.2283 |  |
| 1H_ML:home | brier (lower=better) | 388 | 0.2316 | 0.2316 | 0.2471 | 0.2385 | 0.2315 | 0.2348 | 0.2283 | 0.2323 |  |
| 1H_TOTAL:over_ref | brier (lower=better) | 388 | 0.2270 | 0.2270 | 0.2521 | 0.2246 | 0.2276 | 0.2451 | 0.2330 | 0.2377 |  |
| ML:away | brier (lower=better) | 388 | 0.2106 | 0.2106 | 0.2466 | 0.2267 | 0.2125 | 0.2319 | 0.2134 | 0.2201 | 0.2076 |
| ML:home | brier (lower=better) | 388 | 0.2106 | 0.2106 | 0.2466 | 0.2267 | 0.2125 | 0.2319 | 0.2134 | 0.2201 | 0.2076 |
| Q1_ML:home | brier (lower=better) | 388 | 0.2412 | 0.2412 | 0.2509 | 0.2453 | 0.2410 | 0.2414 | 0.2392 | 0.2406 |  |
| SPREAD:home_ref | brier (lower=better) | 388 | 0.2145 | 0.2145 | 0.2507 | 0.2304 | 0.2158 | 0.2301 | 0.2151 | 0.2203 | 0.2123 |
| TEAM_TOTAL:home_over_ref | brier (lower=better) | 388 | 0.2307 | 0.2307 | 0.2490 | 0.2362 | 0.2314 | 0.2532 | 0.2298 | 0.2347 |  |
| TOTAL:over_ref | brier (lower=better) | 388 | 0.2252 | 0.2252 | 0.2499 | 0.2262 | 0.2257 | 0.2494 | 0.2302 | 0.2325 |  |
| TOTAL:under_ref | brier (lower=better) | 388 | 0.2252 | 0.2252 | 0.2499 | 0.2262 | 0.2257 | 0.2494 | 0.2302 | 0.2325 |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 383 | 0.6235 | 0.6684 | 0.6278 | 0.7067 | True |
| 0.65-0.75 | 417 | 0.6922 | 0.7650 | 0.7292 | 0.7974 | True |
| 0.75-0.85 | 88 | 0.7847 | 0.8295 | 0.7540 | 0.8854 | True |
| 0.85-1.00 | 4 | 0.8692 | 0.7500 | 0.3561 | 0.9421 | False |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 360 | 0.2471 | 0.6873 | 0.5083 | 0.0272 | 0.5022 | 0.5000 |
| 2025 | ensemble_calibrated | 360 | 0.2339 | 0.6586 | 0.5861 | 0.0426 | 0.4836 | 0.5000 |
| 2025 | ensemble_weighted | 360 | 0.2339 | 0.6586 | 0.5861 | 0.0426 | 0.4836 | 0.5000 |
| 2026 | base_rate | 3520 | 0.2486 | 0.6903 | 0.5443 | 0.0027 | 0.5073 | 0.5099 |
| 2026 | ensemble_calibrated | 3520 | 0.2234 | 0.6376 | 0.6273 | 0.0316 | 0.4995 | 0.5099 |
| 2026 | ensemble_weighted | 3520 | 0.2234 | 0.6376 | 0.6273 | 0.0316 | 0.4995 | 0.5099 |
