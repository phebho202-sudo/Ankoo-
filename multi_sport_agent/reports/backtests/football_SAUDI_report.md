# Backtest – football / SAUDI

* Generated: 2026-12-02T18:23:35.609144+00:00
* Predicted period: 2025-03-01 → 2027-01-01 (521 matches)
* Validation (weights/calibration learned): 2025-03-01 → 2025-12-29
* Test (reported below): 2025-12-29 → 2026-11-28
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 3772.0 | 0.1964 | 0.5726 | 0.6845 |
| ensemble_weighted | 12.0 | 3772.0 | 0.1964 | 0.5726 | 0.6845 |
| ensemble_equal | 12.0 | 3772.0 | 0.1965 | 0.5729 | 0.6898 |
| elo | 12.0 | 3772.0 | 0.1970 | 0.5717 | 0.6850 |
| random_forest | 12.0 | 3772.0 | 0.1979 | 0.5771 | 0.6888 |
| poisson | 12.0 | 3772.0 | 0.1986 | 0.5764 | 0.6691 |
| dixon_coles | 12.0 | 3772.0 | 0.1988 | 0.5766 | 0.6713 |
| xg | 12.0 | 3772.0 | 0.2038 | 0.5924 | 0.6739 |
| logistic | 12.0 | 3772.0 | 0.2040 | 0.5879 | 0.6691 |
| xgboost | 12.0 | 3772.0 | 0.2042 | 0.5929 | 0.6766 |
| lightgbm | 12.0 | 3772.0 | 0.2054 | 0.5946 | 0.6718 |
| base_rate | 12.0 | 3772.0 | 0.2304 | 0.6525 | 0.6166 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 327 | 0.1899 | 0.1899 | 0.1894 | 0.1923 | 0.1887 | 0.1900 | 0.1918 | 0.1922 |  |  |  |  |
| 1X2:away | brier (lower=better) | 327 | 0.1608 | 0.1608 | 0.2200 | 0.1600 | 0.1601 | 0.1611 | 0.1602 | 0.1721 | 0.1673 | 0.1686 | 0.1643 | 0.1679 |
| 1X2:draw | brier (lower=better) | 327 | 0.1742 | 0.1742 | 0.1787 | 0.1741 | 0.1741 | 0.1745 | 0.1741 | 0.1758 | 0.1864 | 0.1768 | 0.1741 | 0.1842 |
| 1X2:home | brier (lower=better) | 327 | 0.1882 | 0.1882 | 0.2472 | 0.1910 | 0.1897 | 0.1878 | 0.1906 | 0.1955 | 0.1982 | 0.1871 | 0.1883 | 0.1984 |
| BTTS:yes | brier (lower=better) | 327 | 0.2427 | 0.2427 | 0.2481 | 0.2466 | 0.2451 | 0.2439 | 0.2466 | 0.2489 | 0.2565 | 0.2666 | 0.2481 | 0.2542 |
| DC:1X | brier (lower=better) | 327 | 0.1608 | 0.1608 | 0.2200 | 0.1600 | 0.1601 | 0.1611 | 0.1602 | 0.1721 | 0.1673 | 0.1686 | 0.1643 | 0.1679 |
| DC:X2 | brier (lower=better) | 327 | 0.1882 | 0.1882 | 0.2472 | 0.1910 | 0.1897 | 0.1878 | 0.1906 | 0.1955 | 0.1982 | 0.1871 | 0.1883 | 0.1984 |
| OU:over_1.5 | brier (lower=better) | 327 | 0.1711 | 0.1711 | 0.1685 | 0.1757 | 0.1685 | 0.1712 | 0.1750 | 0.1744 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 327 | 0.2471 | 0.2471 | 0.2466 | 0.2538 | 0.2462 | 0.2464 | 0.2529 | 0.2544 | 0.2494 | 0.2555 | 0.2450 | 0.2458 |
| OU:over_3.5 | brier (lower=better) | 327 | 0.2368 | 0.2368 | 0.2381 | 0.2414 | 0.2377 | 0.2369 | 0.2409 | 0.2405 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 327 | 0.1580 | 0.1580 | 0.1703 | 0.1634 | 0.1574 | 0.1579 | 0.1628 | 0.1618 |  |  |  |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 512 | 0.6241 | 0.6074 | 0.5714 | 0.6423 | False |
| 0.65-0.75 | 1087 | 0.7059 | 0.7240 | 0.7012 | 0.7457 | True |
| 0.75-0.85 | 1441 | 0.7986 | 0.8015 | 0.7837 | 0.8182 | True |
| 0.85-1.00 | 1068 | 0.9190 | 0.9419 | 0.9290 | 0.9526 | True |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 2365 | 0.2126 | 0.6144 | 0.6668 | 0.0187 | 0.5439 | 0.5552 |
| 2025 | ensemble_calibrated | 2365 | 0.1899 | 0.5601 | 0.7112 | 0.0259 | 0.5387 | 0.5552 |
| 2025 | ensemble_weighted | 2365 | 0.1899 | 0.5601 | 0.7112 | 0.0259 | 0.5387 | 0.5552 |
| 2026 | base_rate | 1232 | 0.2220 | 0.6355 | 0.6518 | 0.0153 | 0.5450 | 0.5398 |
| 2026 | ensemble_calibrated | 1232 | 0.1976 | 0.5789 | 0.7029 | 0.0316 | 0.5415 | 0.5398 |
| 2026 | ensemble_weighted | 1232 | 0.1976 | 0.5789 | 0.7029 | 0.0316 | 0.5415 | 0.5398 |
