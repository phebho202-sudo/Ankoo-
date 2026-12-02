# Backtest – basketball / NCAAM

* Generated: 2026-12-02T17:16:56.109143+00:00
* Predicted period: 2025-12-01 → 2026-12-05 (6094 matches)
* Validation (weights/calibration learned): 2025-12-01 → 2026-02-02
* Test (reported below): 2026-02-02 → 2026-12-02
* Refit every 7 days (ML every 28 days); no look-ahead.

## Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| xgboost | 3.0000 | 10344.0 | 0.1898 | 0.5578 | 0.7036 |
| logistic | 3.0000 | 10344.0 | 0.1898 | 0.5575 | 0.7011 |
| ensemble_weighted | 3.0000 | 10344.0 | 0.1950 | 0.5724 | 0.6957 |
| ensemble_calibrated | 3.0000 | 10344.0 | 0.1950 | 0.5724 | 0.6957 |
| ensemble_equal | 3.0000 | 10344.0 | 0.1967 | 0.5771 | 0.6939 |
| random_forest | 3.0000 | 10344.0 | 0.1992 | 0.5838 | 0.6950 |
| elo | 3.0000 | 10326.0 | 0.2042 | 0.5940 | 0.6783 |
| efficiency | 3.0000 | 10215.0 | 0.2122 | 0.6146 | 0.6734 |
| base_rate | 3.0000 | 10344.0 | 0.2278 | 0.6472 | 0.6263 |

## Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | efficiency | ensemble_equal | logistic | random_forest | xgboost | elo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_ML:away | brier (lower=better) | 3448 | 0.1997 | 0.1997 | 0.2234 | 0.2158 | 0.2019 | 0.1988 | 0.2022 | 0.1981 |  |
| 1H_ML:home | brier (lower=better) | 3448 | 0.2062 | 0.2076 | 0.2322 | 0.2245 | 0.2102 | 0.2066 | 0.2109 | 0.2055 |  |
| 1H_TOTAL:over_ref | brier (lower=better) | 3448 | 0.2293 | 0.2293 | 0.2503 | 0.2302 | 0.2287 | 0.2331 | 0.2318 | 0.2333 |  |
| ML:away | brier (lower=better) | 3448 | 0.1896 | 0.1896 | 0.2184 | 0.2050 | 0.1901 | 0.1844 | 0.1925 | 0.1874 | 0.1962 |
| ML:home | brier (lower=better) | 3448 | 0.1896 | 0.1896 | 0.2184 | 0.2050 | 0.1901 | 0.1844 | 0.1925 | 0.1874 | 0.1962 |
| SPREAD:home_ref | brier (lower=better) | 3448 | 0.2058 | 0.2058 | 0.2467 | 0.2266 | 0.2100 | 0.2005 | 0.2127 | 0.1946 | 0.2201 |
| TEAM_TOTAL:home_over_ref | brier (lower=better) | 3448 | 0.2108 | 0.2108 | 0.2498 | 0.2278 | 0.2148 | 0.2145 | 0.2230 | 0.2102 |  |
| TOTAL:over_ref | brier (lower=better) | 3448 | 0.2241 | 0.2241 | 0.2509 | 0.2258 | 0.2226 | 0.2272 | 0.2256 | 0.2304 |  |
| TOTAL:under_ref | brier (lower=better) | 3448 | 0.2241 | 0.2241 | 0.2508 | 0.2258 | 0.2226 | 0.2272 | 0.2256 | 0.2304 |  |

## Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 2474 | 0.6244 | 0.6411 | 0.6251 | 0.6568 | True |
| 0.65-0.75 | 3809 | 0.6963 | 0.7078 | 0.6955 | 0.7198 | True |
| 0.75-0.85 | 2100 | 0.7921 | 0.8257 | 0.8117 | 0.8389 | True |
| 0.85-1.00 | 749 | 0.8888 | 0.9453 | 0.9299 | 0.9574 | True |

## Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

## By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025-26 | base_rate | 16902 | 0.2476 | 0.6882 | 0.5367 | 0.0073 | 0.4952 | 0.4953 |
| 2025-26 | ensemble_calibrated | 16902 | 0.2157 | 0.6195 | 0.6491 | 0.0153 | 0.5002 | 0.4953 |
| 2025-26 | ensemble_weighted | 16902 | 0.2157 | 0.6196 | 0.6490 | 0.0199 | 0.5015 | 0.4953 |
| 2026-27 | base_rate | 14130 | 0.2263 | 0.6441 | 0.6154 | 0.0203 | 0.4850 | 0.4833 |
| 2026-27 | ensemble_calibrated | 14130 | 0.2006 | 0.5851 | 0.6891 | 0.0191 | 0.4758 | 0.4833 |
| 2026-27 | ensemble_weighted | 14130 | 0.2009 | 0.5862 | 0.6892 | 0.0227 | 0.4734 | 0.4833 |
