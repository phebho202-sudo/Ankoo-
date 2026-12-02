# Backtest – football / INTL

* Generated: 2026-12-02T18:21:43.055270+00:00
* Predicted period: 2024-06-01 → 2026-11-18 (2886 matches)
* Validation (weights/calibration learned): 2024-06-01 → 2025-06-10
* Test (reported below): 2025-06-10 → 2026-11-17
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 19228.0 | 0.1896 | 0.5548 | 0.7010 |
| ensemble_weighted | 12.0 | 19228.0 | 0.1899 | 0.5562 | 0.7005 |
| dixon_coles | 12.0 | 19084.0 | 0.1908 | 0.5576 | 0.7005 |
| ensemble_equal | 12.0 | 19228.0 | 0.1910 | 0.5592 | 0.6976 |
| poisson | 12.0 | 19084.0 | 0.1924 | 0.5620 | 0.6973 |
| lightgbm | 12.0 | 19228.0 | 0.1936 | 0.5661 | 0.6914 |
| xgboost | 12.0 | 19228.0 | 0.1939 | 0.5668 | 0.6914 |
| logistic | 12.0 | 19228.0 | 0.1950 | 0.5688 | 0.6909 |
| random_forest | 12.0 | 19228.0 | 0.1972 | 0.5757 | 0.6855 |
| elo | 12.0 | 19216.0 | 0.1979 | 0.5750 | 0.6758 |
| base_rate | 12.0 | 19228.0 | 0.2270 | 0.6452 | 0.6177 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | dixon_coles | elo | ensemble_equal | lightgbm | logistic | poisson | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1X2:away | brier (lower=better) | 1663 | 0.1513 | 0.1516 | 0.2090 | 0.1495 | 0.1598 | 0.1536 | 0.1563 | 0.1566 | 0.1523 | 0.1619 | 0.1568 |
| 1X2:draw | brier (lower=better) | 1663 | 0.1651 | 0.1651 | 0.1714 | 0.1657 | 0.1679 | 0.1656 | 0.1661 | 0.1686 | 0.1660 | 0.1677 | 0.1663 |
| 1X2:home | brier (lower=better) | 1663 | 0.1851 | 0.1856 | 0.2500 | 0.1832 | 0.1945 | 0.1881 | 0.1927 | 0.1930 | 0.1863 | 0.1991 | 0.1931 |
| BTTS:yes | brier (lower=better) | 1663 | 0.2433 | 0.2433 | 0.2478 | 0.2487 | 0.2500 | 0.2421 | 0.2427 | 0.2455 | 0.2487 | 0.2429 | 0.2434 |
| DC:1X | brier (lower=better) | 1663 | 0.1516 | 0.1516 | 0.2090 | 0.1495 | 0.1598 | 0.1536 | 0.1563 | 0.1566 | 0.1523 | 0.1619 | 0.1568 |
| DC:X2 | brier (lower=better) | 1663 | 0.1845 | 0.1856 | 0.2500 | 0.1832 | 0.1945 | 0.1881 | 0.1927 | 0.1930 | 0.1863 | 0.1991 | 0.1931 |
| OU:over_1.5 | brier (lower=better) | 1662 | 0.1794 | 0.1800 | 0.1827 | 0.1853 | 0.1829 | 0.1786 |  |  | 0.1842 |  |  |
| OU:over_2.5 | brier (lower=better) | 1663 | 0.2380 | 0.2380 | 0.2494 | 0.2440 | 0.2485 | 0.2382 | 0.2410 | 0.2436 | 0.2432 | 0.2418 | 0.2404 |
| OU:over_3.5 | brier (lower=better) | 1662 | 0.2109 | 0.2117 | 0.2219 | 0.2134 | 0.2210 | 0.2119 |  |  | 0.2136 |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 1662 | 0.1636 | 0.1636 | 0.1920 | 0.1659 | 0.1666 | 0.1630 |  |  | 0.1670 |  |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 2210 | 0.6248 | 0.6199 | 0.6028 | 0.6367 | True |
| 0.65-0.75 | 5193 | 0.7023 | 0.7050 | 0.6945 | 0.7153 | True |
| 0.75-0.85 | 4631 | 0.7971 | 0.8020 | 0.7922 | 0.8114 | True |
| 0.85-1.00 | 5763 | 0.9234 | 0.9328 | 0.9272 | 0.9381 | True |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 6840 | 0.2200 | 0.6309 | 0.6477 | 0.0090 | 0.4942 | 0.4953 |
| 2025 | ensemble_calibrated | 6840 | 0.1843 | 0.5433 | 0.7187 | 0.0184 | 0.4924 | 0.4953 |
| 2025 | ensemble_weighted | 6840 | 0.1846 | 0.5442 | 0.7174 | 0.0131 | 0.4934 | 0.4953 |
| 2026 | base_rate | 9787 | 0.2171 | 0.6245 | 0.6472 | 0.0092 | 0.5036 | 0.5082 |
| 2026 | ensemble_calibrated | 9787 | 0.1893 | 0.5573 | 0.7093 | 0.0170 | 0.4987 | 0.5082 |
| 2026 | ensemble_weighted | 9787 | 0.1896 | 0.5582 | 0.7081 | 0.0151 | 0.5001 | 0.5082 |
