# Backtest – football / MLS

* Generated: 2026-12-02T18:09:30.670742+00:00
* Predicted period: 2025-03-01 → 2026-12-07 (1055 matches)
* Validation (weights/calibration learned): 2025-03-01 → 2025-09-17
* Test (reported below): 2025-09-17 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_equal | 12.0 | 7250.0 | 0.2160 | 0.6226 | 0.6684 |
| ensemble_calibrated | 12.0 | 7250.0 | 0.2160 | 0.6225 | 0.6679 |
| ensemble_weighted | 12.0 | 7250.0 | 0.2160 | 0.6225 | 0.6679 |
| xg | 12.0 | 7250.0 | 0.2169 | 0.6244 | 0.6623 |
| random_forest | 12.0 | 7250.0 | 0.2171 | 0.6250 | 0.6626 |
| elo | 12.0 | 7250.0 | 0.2176 | 0.6259 | 0.6668 |
| poisson | 12.0 | 7250.0 | 0.2189 | 0.6289 | 0.6521 |
| dixon_coles | 12.0 | 7250.0 | 0.2189 | 0.6290 | 0.6527 |
| xgboost | 12.0 | 7250.0 | 0.2205 | 0.6331 | 0.6568 |
| lightgbm | 12.0 | 7250.0 | 0.2222 | 0.6375 | 0.6527 |
| logistic | 12.0 | 7250.0 | 0.2228 | 0.6402 | 0.6524 |
| base_rate | 12.0 | 7250.0 | 0.2233 | 0.6380 | 0.6499 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 630 | 0.1689 | 0.1689 | 0.1703 | 0.1696 | 0.1699 | 0.1689 | 0.1696 | 0.1690 |  |  |  |  |
| 1X2:away | brier (lower=better) | 630 | 0.1977 | 0.1977 | 0.2048 | 0.2009 | 0.1991 | 0.1976 | 0.2009 | 0.1988 | 0.2019 | 0.2045 | 0.1977 | 0.1999 |
| 1X2:draw | brier (lower=better) | 630 | 0.1844 | 0.1844 | 0.1857 | 0.1844 | 0.1845 | 0.1846 | 0.1845 | 0.1849 | 0.1915 | 0.1911 | 0.1855 | 0.1884 |
| 1X2:home | brier (lower=better) | 630 | 0.2363 | 0.2363 | 0.2497 | 0.2404 | 0.2381 | 0.2363 | 0.2401 | 0.2378 | 0.2437 | 0.2427 | 0.2371 | 0.2410 |
| BTTS:yes | brier (lower=better) | 630 | 0.2307 | 0.2307 | 0.2337 | 0.2336 | 0.2313 | 0.2306 | 0.2338 | 0.2315 | 0.2350 | 0.2350 | 0.2322 | 0.2357 |
| DC:1X | brier (lower=better) | 630 | 0.1977 | 0.1977 | 0.2048 | 0.2009 | 0.1991 | 0.1976 | 0.2009 | 0.1988 | 0.2019 | 0.2045 | 0.1977 | 0.1999 |
| DC:X2 | brier (lower=better) | 630 | 0.2363 | 0.2363 | 0.2497 | 0.2404 | 0.2381 | 0.2363 | 0.2401 | 0.2378 | 0.2437 | 0.2427 | 0.2371 | 0.2410 |
| OU:over_1.5 | brier (lower=better) | 630 | 0.1429 | 0.1429 | 0.1458 | 0.1441 | 0.1452 | 0.1430 | 0.1442 | 0.1423 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 630 | 0.2276 | 0.2276 | 0.2313 | 0.2299 | 0.2307 | 0.2279 | 0.2299 | 0.2276 | 0.2361 | 0.2353 | 0.2307 | 0.2357 |
| OU:over_3.5 | brier (lower=better) | 630 | 0.2410 | 0.2410 | 0.2459 | 0.2417 | 0.2451 | 0.2409 | 0.2417 | 0.2426 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 630 | 0.1358 | 0.1358 | 0.1406 | 0.1365 | 0.1370 | 0.1358 | 0.1364 | 0.1362 |  |  |  |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 1219 | 0.6246 | 0.6423 | 0.6195 | 0.6646 | True |
| 0.65-0.75 | 2122 | 0.7054 | 0.7149 | 0.6985 | 0.7307 | True |
| 0.75-0.85 | 3420 | 0.7972 | 0.8102 | 0.7990 | 0.8210 | True |
| 0.85-1.00 | 1431 | 0.9138 | 0.9315 | 0.9197 | 0.9417 | True |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 1111 | 0.2039 | 0.5950 | 0.6841 | 0.0295 | 0.5606 | 0.5887 |
| 2025 | ensemble_calibrated | 1111 | 0.1926 | 0.5693 | 0.7102 | 0.0364 | 0.5594 | 0.5887 |
| 2025 | ensemble_weighted | 1111 | 0.1926 | 0.5693 | 0.7102 | 0.0364 | 0.5594 | 0.5887 |
| 2026 | base_rate | 5819 | 0.2060 | 0.6001 | 0.6853 | 0.0104 | 0.5677 | 0.5781 |
| 2026 | ensemble_calibrated | 5819 | 0.2013 | 0.5893 | 0.6955 | 0.0162 | 0.5687 | 0.5781 |
| 2026 | ensemble_weighted | 5819 | 0.2013 | 0.5893 | 0.6955 | 0.0162 | 0.5687 | 0.5781 |
