# Backtest – football / UEL

* Generated: 2026-12-02T18:30:30.815679+00:00
* Predicted period: 2025-09-01 → 2026-12-31 (272 matches)
* Validation (weights/calibration learned): 2025-09-24 → 2026-02-19
* Test (reported below): 2026-02-19 → 2026-11-26
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 1516.0 | 0.2171 | 0.6230 | 0.6372 |
| ensemble_weighted | 12.0 | 1516.0 | 0.2171 | 0.6230 | 0.6372 |
| ensemble_equal | 12.0 | 1516.0 | 0.2178 | 0.6250 | 0.6385 |
| poisson | 12.0 | 1516.0 | 0.2185 | 0.6256 | 0.6346 |
| dixon_coles | 12.0 | 1516.0 | 0.2198 | 0.6290 | 0.6372 |
| elo | 12.0 | 1516.0 | 0.2198 | 0.6309 | 0.6425 |
| xgboost | 12.0 | 1516.0 | 0.2199 | 0.6326 | 0.6412 |
| lightgbm | 12.0 | 1516.0 | 0.2209 | 0.6354 | 0.6438 |
| logistic | 12.0 | 1516.0 | 0.2232 | 0.6383 | 0.6201 |
| random_forest | 12.0 | 1516.0 | 0.2242 | 0.6412 | 0.6438 |
| xg | 12.0 | 1516.0 | 0.2257 | 0.6422 | 0.6201 |
| base_rate | 12.0 | 1516.0 | 0.2327 | 0.6559 | 0.5910 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 130 | 0.1890 | 0.1890 | 0.1845 | 0.1961 | 0.1837 | 0.1878 | 0.1944 | 0.1886 |  |  |  |  |
| 1X2:away | brier (lower=better) | 130 | 0.2189 | 0.2189 | 0.2557 | 0.2186 | 0.2193 | 0.2200 | 0.2183 | 0.2338 | 0.2216 | 0.2207 | 0.2312 | 0.2200 |
| 1X2:draw | brier (lower=better) | 130 | 0.1499 | 0.1499 | 0.1414 | 0.1527 | 0.1497 | 0.1494 | 0.1513 | 0.1496 | 0.1486 | 0.1484 | 0.1504 | 0.1503 |
| 1X2:home | brier (lower=better) | 130 | 0.2254 | 0.2254 | 0.2509 | 0.2205 | 0.2327 | 0.2289 | 0.2210 | 0.2413 | 0.2408 | 0.2388 | 0.2432 | 0.2378 |
| BTTS:yes | brier (lower=better) | 130 | 0.2496 | 0.2496 | 0.2500 | 0.2527 | 0.2539 | 0.2501 | 0.2509 | 0.2531 | 0.2534 | 0.2581 | 0.2518 | 0.2541 |
| DC:1X | brier (lower=better) | 130 | 0.2189 | 0.2189 | 0.2557 | 0.2186 | 0.2193 | 0.2200 | 0.2183 | 0.2338 | 0.2216 | 0.2207 | 0.2312 | 0.2200 |
| DC:X2 | brier (lower=better) | 130 | 0.2254 | 0.2254 | 0.2509 | 0.2205 | 0.2327 | 0.2289 | 0.2210 | 0.2413 | 0.2408 | 0.2388 | 0.2432 | 0.2378 |
| OU:over_1.5 | brier (lower=better) | 130 | 0.1580 | 0.1580 | 0.1560 | 0.1661 | 0.1565 | 0.1572 | 0.1626 | 0.1579 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 130 | 0.2445 | 0.2445 | 0.2423 | 0.2617 | 0.2437 | 0.2415 | 0.2573 | 0.2413 | 0.2367 | 0.2493 | 0.2354 | 0.2362 |
| OU:over_3.5 | brier (lower=better) | 130 | 0.2260 | 0.2260 | 0.2337 | 0.2298 | 0.2328 | 0.2262 | 0.2295 | 0.2271 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 130 | 0.1708 | 0.1708 | 0.1743 | 0.1710 | 0.1736 | 0.1716 | 0.1701 | 0.1774 |  |  |  |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 166 | 0.6240 | 0.6807 | 0.6187 | 0.7369 | True |
| 0.65-0.75 | 589 | 0.7068 | 0.7182 | 0.6867 | 0.7476 | True |
| 0.75-0.85 | 559 | 0.7913 | 0.8104 | 0.7816 | 0.8361 | True |
| 0.85-1.00 | 298 | 0.9125 | 0.9060 | 0.8745 | 0.9303 | True |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 495 | 0.2187 | 0.6272 | 0.6242 | 0.0596 | 0.5374 | 0.5273 |
| 2025 | ensemble_calibrated | 495 | 0.2172 | 0.6251 | 0.6505 | 0.0196 | 0.5259 | 0.5273 |
| 2025 | ensemble_weighted | 495 | 0.2172 | 0.6251 | 0.6505 | 0.0196 | 0.5259 | 0.5273 |
| 2026 | base_rate | 935 | 0.2172 | 0.6239 | 0.6545 | 0.0462 | 0.5378 | 0.5561 |
| 2026 | ensemble_calibrated | 935 | 0.2015 | 0.5896 | 0.6845 | 0.0419 | 0.5363 | 0.5561 |
| 2026 | ensemble_weighted | 935 | 0.2015 | 0.5896 | 0.6845 | 0.0419 | 0.5363 | 0.5561 |
