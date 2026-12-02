# Backtest – football / UCL

* Generated: 2026-12-02T18:28:42.909185+00:00
* Predicted period: 2025-09-01 → 2026-12-31 (276 matches)
* Validation (weights/calibration learned): 2025-09-16 → 2026-01-28
* Test (reported below): 2026-01-28 → 2026-11-25
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| poisson | 12.0 | 1768.0 | 0.1890 | 0.5621 | 0.7172 |
| dixon_coles | 12.0 | 1768.0 | 0.1893 | 0.5629 | 0.7172 |
| ensemble_weighted | 12.0 | 1768.0 | 0.1904 | 0.5654 | 0.7149 |
| ensemble_calibrated | 12.0 | 1768.0 | 0.1904 | 0.5654 | 0.7149 |
| ensemble_equal | 12.0 | 1768.0 | 0.1925 | 0.5707 | 0.7161 |
| lightgbm | 12.0 | 1768.0 | 0.1964 | 0.5815 | 0.7115 |
| xgboost | 12.0 | 1768.0 | 0.1968 | 0.5811 | 0.7081 |
| random_forest | 12.0 | 1768.0 | 0.1981 | 0.5841 | 0.6991 |
| elo | 12.0 | 1768.0 | 0.1982 | 0.5843 | 0.7048 |
| logistic | 12.0 | 1768.0 | 0.1983 | 0.5908 | 0.7183 |
| xg | 12.0 | 1768.0 | 0.2006 | 0.5878 | 0.6912 |
| base_rate | 12.0 | 1768.0 | 0.2169 | 0.6222 | 0.6516 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 151 | 0.1863 | 0.1863 | 0.1920 | 0.1852 | 0.1931 | 0.1880 | 0.1856 | 0.1887 |  |  |  |  |
| 1X2:away | brier (lower=better) | 151 | 0.1767 | 0.1767 | 0.2242 | 0.1716 | 0.1772 | 0.1793 | 0.1716 | 0.1984 | 0.1855 | 0.1875 | 0.1850 | 0.1835 |
| 1X2:draw | brier (lower=better) | 151 | 0.1279 | 0.1279 | 0.1248 | 0.1281 | 0.1347 | 0.1289 | 0.1279 | 0.1269 | 0.1285 | 0.1331 | 0.1313 | 0.1285 |
| 1X2:home | brier (lower=better) | 151 | 0.2054 | 0.2054 | 0.2503 | 0.2008 | 0.2187 | 0.2099 | 0.2004 | 0.2202 | 0.2187 | 0.2187 | 0.2249 | 0.2190 |
| BTTS:yes | brier (lower=better) | 151 | 0.2454 | 0.2454 | 0.2413 | 0.2521 | 0.2535 | 0.2441 | 0.2513 | 0.2449 | 0.2414 | 0.2392 | 0.2379 | 0.2435 |
| DC:1X | brier (lower=better) | 151 | 0.1767 | 0.1767 | 0.2242 | 0.1716 | 0.1772 | 0.1793 | 0.1716 | 0.1984 | 0.1855 | 0.1875 | 0.1850 | 0.1835 |
| DC:X2 | brier (lower=better) | 151 | 0.2054 | 0.2054 | 0.2503 | 0.2008 | 0.2187 | 0.2099 | 0.2004 | 0.2202 | 0.2187 | 0.2187 | 0.2249 | 0.2190 |
| OU:over_1.5 | brier (lower=better) | 151 | 0.1269 | 0.1269 | 0.1304 | 0.1291 | 0.1298 | 0.1269 | 0.1282 | 0.1262 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 151 | 0.2119 | 0.2119 | 0.2243 | 0.2139 | 0.2243 | 0.2138 | 0.2137 | 0.2135 | 0.2152 | 0.2234 | 0.2185 | 0.2178 |
| OU:over_3.5 | brier (lower=better) | 151 | 0.2405 | 0.2405 | 0.2517 | 0.2465 | 0.2519 | 0.2404 | 0.2458 | 0.2390 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 151 | 0.1341 | 0.1341 | 0.1432 | 0.1360 | 0.1369 | 0.1343 | 0.1349 | 0.1374 |  |  |  |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 251 | 0.6254 | 0.6813 | 0.6312 | 0.7275 | True |
| 0.65-0.75 | 488 | 0.6995 | 0.6639 | 0.6279 | 0.6981 | False |
| 0.75-0.85 | 678 | 0.7996 | 0.8083 | 0.7822 | 0.8319 | True |
| 0.85-1.00 | 662 | 0.9129 | 0.9320 | 0.9141 | 0.9464 | True |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 693 | 0.2039 | 0.5945 | 0.6797 | 0.0190 | 0.5647 | 0.5729 |
| 2025 | ensemble_calibrated | 693 | 0.1865 | 0.5529 | 0.7128 | 0.0445 | 0.5820 | 0.5729 |
| 2025 | ensemble_weighted | 693 | 0.1865 | 0.5529 | 0.7128 | 0.0445 | 0.5820 | 0.5729 |
| 2026 | base_rate | 968 | 0.2060 | 0.5982 | 0.6684 | 0.0175 | 0.5686 | 0.5754 |
| 2026 | ensemble_calibrated | 968 | 0.1843 | 0.5494 | 0.7190 | 0.0331 | 0.5942 | 0.5754 |
| 2026 | ensemble_weighted | 968 | 0.1843 | 0.5494 | 0.7190 | 0.0331 | 0.5942 | 0.5754 |
