# Validation summary (walk-forward backtests on real data)

All numbers are from the TEST part of each walk-forward backtest (weights and calibration were learned on the
earlier VALIDATION part). Brier score: lower is better. `bookmaker` = opening prices with margin removed.

## Overview

| Run | Test period | Matches | Ensemble Brier* | Base-rate Brier* | Bookmaker Brier (1X2/ML home)** | Bands supported |
|---|---|---|---|---|---|---|
| basketball_NBA | 2026-01-24 → 2026-12-02 | 1629 | 0.1969 | 0.2181 | n/a | 3/4 |
| basketball_NCAAM | 2026-02-02 → 2026-12-02 | 6094 | 0.1914 | 0.2176 | n/a | 4/4 |
| basketball_WNBA | 2025-09-08 → 2026-11-01 | 662 | 0.1972 | 0.2165 | n/a | 3/4 |
| football_BUNDES | 2025-05-04 → 2026-11-29 | 711 | 0.1846 | 0.1973 | 0.2012 (ensemble 0.2050) | 4/4 |
| football_CHAMP | 2025-04-12 → 2026-11-29 | 1316 | 0.1938 | 0.1961 | 0.2307 (ensemble 0.2377) | 4/4 |
| football_EPL | 2025-05-16 → 2026-11-29 | 880 | 0.1917 | 0.2001 | 0.2178 (ensemble 0.2236) | 4/4 |
| football_EREDIV | 2025-05-10 → 2026-11-29 | 733 | 0.1800 | 0.1930 | 0.2120 (ensemble 0.2133) | 3/4 |
| football_INTL | 2025-06-10 → 2026-11-17 | 2886 | 0.1736 | 0.2050 | n/a | 4/4 |
| football_LALIGA | 2025-05-13 → 2026-11-30 | 899 | 0.1826 | 0.1962 | 0.2086 (ensemble 0.2157) | 4/4 |
| football_LIGUE1 | 2025-04-19 → 2026-11-29 | 720 | 0.1935 | 0.2024 | 0.2184 (ensemble 0.2271) | 3/4 |
| football_MLS | 2025-09-17 → 2026-11-29 | 1055 | 0.1885 | 0.1945 | n/a | 4/4 |
| football_PRIMEIRA | 2025-04-29 → 2026-11-30 | 713 | 0.1801 | 0.2005 | 0.1860 (ensemble 0.1876) | 3/4 |
| football_SAUDI | 2025-12-29 → 2026-11-28 | 521 | 0.1802 | 0.2027 | n/a | 3/4 |
| football_SERIEA | 2025-05-09 → 2026-11-30 | 890 | 0.1875 | 0.2011 | 0.1997 (ensemble 0.2067) | 4/4 |
| football_UCL | 2026-01-28 → 2026-11-25 | 276 | 0.1790 | 0.1969 | n/a | 3/4 |
| football_UEL | 2026-02-19 → 2026-11-26 | 272 | 0.1941 | 0.2031 | n/a | 4/4 |

\* pooled over markets with both ensemble and base-rate predictions. \*\* bookmaker baseline exists only where historical prices are available (football-data.co.uk leagues).

## Player projections – NBA (walk-forward, each game predicted from earlier games)

Line = the projection's median − 0.5 for each player-game.

| Stat | n | Mean predicted P(over) | Observed hit rate | Brier | MAE of mean |
|---|---|---|---|---|---|
| ast | 2827 | 0.602 | 0.631 | 0.2306 | 1.44 |
| pts | 2827 | 0.543 | 0.571 | 0.2451 | 4.84 |
| reb | 2827 | 0.595 | 0.612 | 0.2303 | 1.95 |

Interpretation: points and rebounds are close to calibrated but slightly conservative (players go over a little more often than predicted); for low-assist players the over-probability is clearly too low. Treat player probabilities as indicative only.

## Backtest – basketball / NBA

* Generated: 2026-12-02T18:12:02.826022+00:00
* Predicted period: 2025-10-20 → 2027-01-02 (1629 matches)
* Validation (weights/calibration learned): 2025-10-21 → 2026-01-24
* Test (reported below): 2026-01-24 → 2026-12-02
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 905 | 0.6239 | 0.6398 | 0.6131 | 0.6656 | True |
| 0.65-0.75 | 1012 | 0.6934 | 0.7263 | 0.7026 | 0.7487 | True |
| 0.75-0.85 | 316 | 0.7883 | 0.8133 | 0.7746 | 0.8466 | True |
| 0.85-1.00 | 24 | 0.8655 | 0.8750 | 0.7251 | 0.9489 | False |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025-26 | base_rate | 6534 | 0.2503 | 0.6937 | 0.5162 | 0.0152 | 0.5004 | 0.4972 |
| 2025-26 | ensemble_calibrated | 6534 | 0.2168 | 0.6237 | 0.6618 | 0.0555 | 0.4985 | 0.4972 |
| 2025-26 | ensemble_weighted | 6534 | 0.2164 | 0.6230 | 0.6619 | 0.0551 | 0.4973 | 0.4972 |
| 2026-27 | base_rate | 3110 | 0.2507 | 0.6947 | 0.5154 | 0.0304 | 0.4893 | 0.4807 |
| 2026-27 | ensemble_calibrated | 3110 | 0.2385 | 0.6691 | 0.5904 | 0.0406 | 0.5018 | 0.4807 |
| 2026-27 | ensemble_weighted | 3110 | 0.2381 | 0.6681 | 0.5936 | 0.0398 | 0.5006 | 0.4807 |

## Backtest – basketball / NCAAM

* Generated: 2026-12-02T18:17:47.590187+00:00
* Predicted period: 2025-12-01 → 2026-12-05 (6094 matches)
* Validation (weights/calibration learned): 2025-12-01 → 2026-02-02
* Test (reported below): 2026-02-02 → 2026-12-02
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | base_rate | efficiency | ensemble_equal | logistic | random_forest | xgboost | elo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_ML:away | brier (lower=better) | 3448 | 0.1990 | 0.1997 | 0.2234 | 0.2158 | 0.2019 | 0.1988 | 0.2022 | 0.1981 |  |
| 1H_ML:home | brier (lower=better) | 3448 | 0.2073 | 0.2076 | 0.2322 | 0.2245 | 0.2102 | 0.2066 | 0.2109 | 0.2055 |  |
| 1H_TOTAL:over_ref | brier (lower=better) | 3448 | 0.2293 | 0.2293 | 0.2503 | 0.2302 | 0.2287 | 0.2331 | 0.2318 | 0.2333 |  |
| ML:away | brier (lower=better) | 3448 | 0.1896 | 0.1896 | 0.2184 | 0.2050 | 0.1901 | 0.1844 | 0.1925 | 0.1874 | 0.1962 |
| ML:home | brier (lower=better) | 3448 | 0.1896 | 0.1896 | 0.2184 | 0.2050 | 0.1901 | 0.1844 | 0.1925 | 0.1874 | 0.1962 |
| SPREAD:home_ref | brier (lower=better) | 3448 | 0.2058 | 0.2058 | 0.2467 | 0.2266 | 0.2100 | 0.2005 | 0.2127 | 0.1946 | 0.2201 |
| TEAM_TOTAL:home_over_ref | brier (lower=better) | 3448 | 0.2108 | 0.2108 | 0.2498 | 0.2278 | 0.2148 | 0.2145 | 0.2230 | 0.2102 |  |
| TOTAL:over_ref | brier (lower=better) | 3448 | 0.2241 | 0.2241 | 0.2509 | 0.2258 | 0.2226 | 0.2272 | 0.2256 | 0.2304 |  |
| TOTAL:under_ref | brier (lower=better) | 3448 | 0.2241 | 0.2241 | 0.2508 | 0.2258 | 0.2226 | 0.2272 | 0.2256 | 0.2304 |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 2601 | 0.6243 | 0.6432 | 0.6276 | 0.6585 | True |
| 0.65-0.75 | 3941 | 0.6964 | 0.7133 | 0.7013 | 0.7250 | True |
| 0.75-0.85 | 2080 | 0.7913 | 0.8370 | 0.8233 | 0.8499 | True |
| 0.85-1.00 | 556 | 0.8826 | 0.9550 | 0.9382 | 0.9674 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025-26 | base_rate | 16902 | 0.2476 | 0.6882 | 0.5367 | 0.0073 | 0.4952 | 0.4953 |
| 2025-26 | ensemble_calibrated | 16902 | 0.2156 | 0.6193 | 0.6496 | 0.0178 | 0.5009 | 0.4953 |
| 2025-26 | ensemble_weighted | 16902 | 0.2157 | 0.6196 | 0.6490 | 0.0199 | 0.5015 | 0.4953 |
| 2026-27 | base_rate | 14130 | 0.2263 | 0.6441 | 0.6154 | 0.0203 | 0.4850 | 0.4833 |
| 2026-27 | ensemble_calibrated | 14130 | 0.2008 | 0.5859 | 0.6885 | 0.0212 | 0.4729 | 0.4833 |
| 2026-27 | ensemble_weighted | 14130 | 0.2009 | 0.5862 | 0.6892 | 0.0227 | 0.4734 | 0.4833 |

## Backtest – basketball / WNBA

* Generated: 2026-12-02T18:13:12.982784+00:00
* Predicted period: 2025-05-15 → 2026-11-02 (662 matches)
* Validation (weights/calibration learned): 2025-05-16 → 2025-09-08
* Test (reported below): 2025-09-08 → 2026-11-01
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 383 | 0.6235 | 0.6684 | 0.6278 | 0.7067 | True |
| 0.65-0.75 | 417 | 0.6922 | 0.7650 | 0.7292 | 0.7974 | True |
| 0.75-0.85 | 88 | 0.7847 | 0.8295 | 0.7540 | 0.8854 | True |
| 0.85-1.00 | 4 | 0.8692 | 0.7500 | 0.3561 | 0.9421 | False |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 360 | 0.2471 | 0.6873 | 0.5083 | 0.0272 | 0.5022 | 0.5000 |
| 2025 | ensemble_calibrated | 360 | 0.2339 | 0.6586 | 0.5861 | 0.0426 | 0.4836 | 0.5000 |
| 2025 | ensemble_weighted | 360 | 0.2339 | 0.6586 | 0.5861 | 0.0426 | 0.4836 | 0.5000 |
| 2026 | base_rate | 3520 | 0.2486 | 0.6903 | 0.5443 | 0.0027 | 0.5073 | 0.5099 |
| 2026 | ensemble_calibrated | 3520 | 0.2234 | 0.6376 | 0.6273 | 0.0316 | 0.4995 | 0.5099 |
| 2026 | ensemble_weighted | 3520 | 0.2234 | 0.6376 | 0.6273 | 0.0316 | 0.4995 | 0.5099 |

## Backtest – football / BUNDES

* Generated: 2026-12-02T18:00:14.315653+00:00
* Predicted period: 2024-08-01 → 2026-11-30 (711 matches)
* Validation (weights/calibration learned): 2024-08-23 → 2025-05-04
* Test (reported below): 2025-05-04 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_equal | 12.0 | 4904.0 | 0.2069 | 0.6013 | 0.6847 |
| ensemble_calibrated | 12.0 | 4904.0 | 0.2070 | 0.6016 | 0.6823 |
| ensemble_weighted | 12.0 | 4904.0 | 0.2070 | 0.6016 | 0.6823 |
| dixon_coles | 12.0 | 4904.0 | 0.2082 | 0.6041 | 0.6697 |
| poisson | 12.0 | 4904.0 | 0.2084 | 0.6047 | 0.6701 |
| elo | 12.0 | 4904.0 | 0.2087 | 0.6056 | 0.6831 |
| random_forest | 12.0 | 4904.0 | 0.2097 | 0.6076 | 0.6762 |
| xg | 12.0 | 4904.0 | 0.2108 | 0.6102 | 0.6811 |
| xgboost | 12.0 | 4904.0 | 0.2131 | 0.6147 | 0.6623 |
| lightgbm | 12.0 | 4904.0 | 0.2148 | 0.6184 | 0.6521 |
| base_rate | 12.0 | 4904.0 | 0.2261 | 0.6440 | 0.6431 |
| logistic | 12.0 | 4904.0 | 0.2267 | 0.7548 | 0.6542 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 426 | 0.1761 | 0.1761 |  | 0.1761 | 0.1775 | 0.1763 | 0.1761 | 0.1774 | 0.1766 |  |  |  |  |
| 1X2:away | brier (lower=better) | 426 | 0.1932 | 0.1932 | 0.1892 | 0.2187 | 0.1936 | 0.1959 | 0.1934 | 0.1938 | 0.1961 | 0.2034 | 0.2087 | 0.1977 | 0.2002 |
| 1X2:draw | brier (lower=better) | 426 | 0.1845 | 0.1845 | 0.1828 | 0.1848 | 0.1846 | 0.1836 | 0.1851 | 0.1848 | 0.1847 | 0.1920 | 0.2255 | 0.1850 | 0.1913 |
| 1X2:home | brier (lower=better) | 426 | 0.2050 | 0.2050 | 0.2012 | 0.2463 | 0.2034 | 0.2047 | 0.2046 | 0.2036 | 0.2134 | 0.2140 | 0.2257 | 0.2103 | 0.2101 |
| BTTS:yes | brier (lower=better) | 426 | 0.2409 | 0.2409 |  | 0.2385 | 0.2444 | 0.2452 | 0.2408 | 0.2448 | 0.2419 | 0.2484 | 0.2504 | 0.2409 | 0.2487 |
| DC:1X | brier (lower=better) | 426 | 0.1932 | 0.1932 | 0.1892 | 0.2187 | 0.1936 | 0.1959 | 0.1934 | 0.1938 | 0.1961 | 0.2034 | 0.2087 | 0.1977 | 0.2002 |
| DC:X2 | brier (lower=better) | 426 | 0.2050 | 0.2050 | 0.2012 | 0.2463 | 0.2034 | 0.2047 | 0.2046 | 0.2036 | 0.2134 | 0.2140 | 0.2257 | 0.2103 | 0.2101 |
| OU:over_1.5 | brier (lower=better) | 426 | 0.1416 | 0.1416 |  | 0.1407 | 0.1437 | 0.1410 | 0.1414 | 0.1440 | 0.1425 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 426 | 0.2245 | 0.2245 | 0.2215 | 0.2275 | 0.2299 | 0.2272 | 0.2238 | 0.2296 | 0.2266 | 0.2280 | 0.2380 | 0.2240 | 0.2291 |
| OU:over_3.5 | brier (lower=better) | 426 | 0.2467 | 0.2467 |  | 0.2492 | 0.2497 | 0.2516 | 0.2469 | 0.2494 | 0.2480 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 426 | 0.1372 | 0.1372 |  | 0.1479 | 0.1380 | 0.1362 | 0.1368 | 0.1380 | 0.1405 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 785 | 0.6237 | 0.6420 | 0.6134 | 0.6697 | True |
| 0.65-0.75 | 1373 | 0.7054 | 0.7101 | 0.6896 | 0.7298 | True |
| 0.75-0.85 | 2227 | 0.7983 | 0.8172 | 0.8034 | 0.8303 | True |
| 0.85-1.00 | 1182 | 0.9149 | 0.9196 | 0.9056 | 0.9317 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 533 | -75.4 | -0.1414 | 0.2477 | 4.5229 | 0.0026 | 533 | [-0.269, -0.009] |
| ensemble_calibrated | 1X2 | 366 | -37.9 | -0.1034 | 0.2158 | 5.3072 | 0.0049 | 366 | [-0.283, 0.092] |
| ensemble_calibrated | OU | 167 | -37.5 | -0.2247 | 0.3174 | 2.8039 | -0.0026 | 167 | [-0.381, -0.076] |
| ensemble_weighted | all | 533 | -75.4 | -0.1414 | 0.2477 | 4.5229 | 0.0026 | 533 | [-0.269, -0.009] |
| ensemble_weighted | 1X2 | 366 | -37.9 | -0.1034 | 0.2158 | 5.3072 | 0.0049 | 366 | [-0.283, 0.092] |
| ensemble_weighted | OU | 167 | -37.5 | -0.2247 | 0.3174 | 2.8039 | -0.0026 | 167 | [-0.381, -0.076] |
| dixon_coles | all | 559 | -85.2 | -0.1523 | 0.3256 | 3.5279 | -0.0061 | 559 | [-0.250, -0.059] |
| dixon_coles | 1X2 | 342 | -47.0 | -0.1375 | 0.2807 | 4.2752 | -0.0054 | 342 | [-0.278, 0.001] |
| dixon_coles | OU | 217 | -38.1 | -0.1758 | 0.3963 | 2.3501 | -0.0072 | 217 | [-0.291, -0.053] |
| xgboost | all | 761 | -46.1 | -0.0606 | 0.3403 | 3.6238 | -0.0003 | 761 | [-0.159, 0.037] |
| xgboost | 1X2 | 470 | -18.9 | -0.0403 | 0.2872 | 4.3810 | 0.0041 | 470 | [-0.180, 0.110] |
| xgboost | OU | 291 | -27.2 | -0.0934 | 0.4261 | 2.4008 | -0.0073 | 291 | [-0.200, 0.015] |
| elo | all | 637 | -72.0 | -0.1131 | 0.3187 | 3.6886 | -0.0033 | 637 | [-0.209, -0.007] |
| elo | 1X2 | 386 | -52.2 | -0.1352 | 0.2617 | 4.3770 | -0.0029 | 386 | [-0.279, 0.019] |
| elo | OU | 251 | -19.9 | -0.0792 | 0.4064 | 2.6299 | -0.0039 | 251 | [-0.203, 0.055] |
| base_rate | all | 779 | -106.0 | -0.1361 | 0.2580 | 4.3694 | 0.0016 | 779 | [-0.239, -0.027] |
| base_rate | 1X2 | 530 | -80.7 | -0.1522 | 0.1943 | 5.1738 | 0.0045 | 530 | [-0.288, -0.010] |
| base_rate | OU | 249 | -25.3 | -0.1018 | 0.3936 | 2.6571 | -0.0046 | 249 | [-0.219, 0.025] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 231 | 0.2093 | 0.6059 | 0.6970 | 0.0876 | 0.5704 | 0.6190 |
| 2425 | bookmaker | 126 | 0.2187 | 0.6235 | 0.6746 | 0.1329 | 0.4762 | 0.5079 |
| 2425 | ensemble_calibrated | 231 | 0.2024 | 0.5893 | 0.7056 | 0.0719 | 0.5596 | 0.6190 |
| 2425 | ensemble_weighted | 231 | 0.2024 | 0.5893 | 0.7056 | 0.0719 | 0.5596 | 0.6190 |
| 2526 | base_rate | 3366 | 0.2082 | 0.6046 | 0.6818 | 0.0127 | 0.5692 | 0.5778 |
| 2526 | bookmaker | 1836 | 0.1948 | 0.5738 | 0.7108 | 0.0324 | 0.4721 | 0.4804 |
| 2526 | ensemble_calibrated | 3366 | 0.1938 | 0.5716 | 0.7086 | 0.0236 | 0.5621 | 0.5778 |
| 2526 | ensemble_weighted | 3366 | 0.1938 | 0.5716 | 0.7086 | 0.0236 | 0.5621 | 0.5778 |
| 2627 | base_rate | 1089 | 0.2098 | 0.6085 | 0.6713 | 0.0367 | 0.5732 | 0.5831 |
| 2627 | bookmaker | 594 | 0.2016 | 0.5901 | 0.6852 | 0.0706 | 0.4802 | 0.4882 |
| 2627 | ensemble_calibrated | 1089 | 0.1982 | 0.5810 | 0.6942 | 0.0319 | 0.5768 | 0.5831 |
| 2627 | ensemble_weighted | 1089 | 0.1982 | 0.5810 | 0.6942 | 0.0319 | 0.5768 | 0.5831 |

## Backtest – football / CHAMP

* Generated: 2026-12-02T18:04:12.186333+00:00
* Predicted period: 2024-08-01 → 2026-11-30 (1316 matches)
* Validation (weights/calibration learned): 2024-08-09 → 2025-04-12
* Test (reported below): 2025-04-12 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| random_forest | 12.0 | 9472.0 | 0.2280 | 0.6471 | 0.6168 |
| ensemble_equal | 12.0 | 9472.0 | 0.2282 | 0.6473 | 0.6128 |
| ensemble_weighted | 12.0 | 9472.0 | 0.2284 | 0.6477 | 0.6111 |
| ensemble_calibrated | 12.0 | 9472.0 | 0.2288 | 0.6486 | 0.6090 |
| xg | 12.0 | 9472.0 | 0.2294 | 0.6497 | 0.6077 |
| elo | 12.0 | 9472.0 | 0.2296 | 0.6502 | 0.5971 |
| poisson | 12.0 | 9472.0 | 0.2312 | 0.6544 | 0.6064 |
| xgboost | 12.0 | 9472.0 | 0.2315 | 0.6551 | 0.6090 |
| dixon_coles | 12.0 | 9472.0 | 0.2316 | 0.6556 | 0.6058 |
| base_rate | 12.0 | 9472.0 | 0.2322 | 0.6565 | 0.6042 |
| lightgbm | 12.0 | 9472.0 | 0.2324 | 0.6575 | 0.6119 |
| logistic | 12.0 | 9472.0 | 0.2393 | 0.7002 | 0.6068 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 825 | 0.2023 | 0.2023 |  | 0.2006 | 0.2041 | 0.2018 | 0.2022 | 0.2040 | 0.2026 |  |  |  |  |
| 1X2:away | brier (lower=better) | 825 | 0.2090 | 0.2088 | 0.2035 | 0.2157 | 0.2106 | 0.2103 | 0.2089 | 0.2102 | 0.2098 | 0.2150 | 0.2203 | 0.2090 | 0.2133 |
| 1X2:draw | brier (lower=better) | 825 | 0.1928 | 0.1928 | 0.1925 | 0.1925 | 0.1938 | 0.1922 | 0.1928 | 0.1937 | 0.1924 | 0.1974 | 0.2010 | 0.1930 | 0.1967 |
| 1X2:home | brier (lower=better) | 825 | 0.2377 | 0.2372 | 0.2307 | 0.2454 | 0.2416 | 0.2389 | 0.2372 | 0.2410 | 0.2376 | 0.2408 | 0.2517 | 0.2377 | 0.2396 |
| BTTS:yes | brier (lower=better) | 825 | 0.2488 | 0.2488 |  | 0.2472 | 0.2508 | 0.2506 | 0.2482 | 0.2504 | 0.2510 | 0.2512 | 0.2554 | 0.2472 | 0.2517 |
| DC:1X | brier (lower=better) | 825 | 0.2088 | 0.2088 | 0.2035 | 0.2157 | 0.2106 | 0.2103 | 0.2089 | 0.2102 | 0.2098 | 0.2150 | 0.2203 | 0.2090 | 0.2133 |
| DC:X2 | brier (lower=better) | 825 | 0.2381 | 0.2372 | 0.2307 | 0.2454 | 0.2416 | 0.2389 | 0.2372 | 0.2410 | 0.2376 | 0.2408 | 0.2517 | 0.2377 | 0.2396 |
| OU:over_1.5 | brier (lower=better) | 825 | 0.1842 | 0.1842 |  | 0.1841 | 0.1876 | 0.1841 | 0.1841 | 0.1872 | 0.1841 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 825 | 0.2535 | 0.2519 | 0.2479 | 0.2512 | 0.2580 | 0.2521 | 0.2512 | 0.2578 | 0.2532 | 0.2531 | 0.2613 | 0.2504 | 0.2523 |
| OU:over_3.5 | brier (lower=better) | 825 | 0.1994 | 0.1978 |  | 0.1992 | 0.2012 | 0.1983 | 0.1976 | 0.2008 | 0.1984 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 825 | 0.1680 | 0.1682 |  | 0.1687 | 0.1703 | 0.1670 | 0.1679 | 0.1699 | 0.1697 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 975 | 0.6267 | 0.6441 | 0.6185 | 0.6689 | True |
| 0.65-0.75 | 4137 | 0.7080 | 0.7266 | 0.7151 | 0.7379 | True |
| 0.75-0.85 | 3184 | 0.7884 | 0.7817 | 0.7694 | 0.7935 | True |
| 0.85-1.00 | 1865 | 0.9163 | 0.9105 | 0.8990 | 0.9207 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 902 | -128.5 | -0.1424 | 0.2971 | 3.4403 | -0.0041 | 902 | [-0.225, -0.066] |
| ensemble_calibrated | 1X2 | 629 | -81.4 | -0.1294 | 0.2480 | 4.0536 | -0.0067 | 629 | [-0.236, -0.020] |
| ensemble_calibrated | OU | 273 | -47.1 | -0.1724 | 0.4103 | 2.0273 | 0.0020 | 273 | [-0.273, -0.073] |
| ensemble_weighted | all | 837 | -107.3 | -0.1282 | 0.2772 | 3.7067 | -0.0046 | 837 | [-0.211, -0.043] |
| ensemble_weighted | 1X2 | 643 | -71.4 | -0.1110 | 0.2442 | 4.1881 | -0.0082 | 643 | [-0.217, -0.001] |
| ensemble_weighted | OU | 194 | -35.9 | -0.1852 | 0.3866 | 2.1112 | 0.0073 | 194 | [-0.309, -0.059] |
| dixon_coles | all | 1098 | -231.3 | -0.2106 | 0.3242 | 3.1131 | -0.0031 | 1098 | [-0.271, -0.146] |
| dixon_coles | 1X2 | 659 | -176.9 | -0.2685 | 0.2276 | 3.9215 | -0.0053 | 659 | [-0.364, -0.178] |
| dixon_coles | OU | 439 | -54.3 | -0.1238 | 0.4692 | 1.8996 | 0.0002 | 439 | [-0.198, -0.048] |
| xgboost | all | 1358 | -78.2 | -0.0576 | 0.3733 | 3.0251 | -0.0022 | 1358 | [-0.119, 0.004] |
| xgboost | 1X2 | 830 | -78.7 | -0.0948 | 0.2831 | 3.7001 | -0.0047 | 830 | [-0.179, -0.005] |
| xgboost | OU | 528 | 0.5000 | 0.0009 | 0.5152 | 1.9640 | 0.0018 | 528 | [-0.069, 0.072] |
| elo | all | 1044 | -114.9 | -0.1101 | 0.3170 | 3.3179 | -0.0081 | 1044 | [-0.186, -0.036] |
| elo | 1X2 | 695 | -86.0 | -0.1237 | 0.2619 | 3.8971 | -0.0095 | 695 | [-0.222, -0.018] |
| elo | OU | 349 | -28.9 | -0.0829 | 0.4269 | 2.1645 | -0.0054 | 349 | [-0.176, 0.013] |
| base_rate | all | 1189 | -31.6 | -0.0266 | 0.3196 | 3.5863 | -0.0061 | 1189 | [-0.101, 0.050] |
| base_rate | 1X2 | 852 | -27.6 | -0.0324 | 0.2664 | 4.1377 | -0.0067 | 852 | [-0.126, 0.065] |
| base_rate | OU | 337 | -4.0100 | -0.0119 | 0.4540 | 2.1921 | -0.0048 | 337 | [-0.112, 0.087] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 649 | 0.2170 | 0.6246 | 0.6456 | 0.0176 | 0.5090 | 0.5193 |
| 2425 | bookmaker | 354 | 0.2235 | 0.6379 | 0.6299 | 0.0367 | 0.4558 | 0.4520 |
| 2425 | ensemble_calibrated | 649 | 0.2179 | 0.6269 | 0.6471 | 0.0395 | 0.4933 | 0.5193 |
| 2425 | ensemble_weighted | 649 | 0.2172 | 0.6252 | 0.6564 | 0.0248 | 0.4966 | 0.5193 |
| 2526 | base_rate | 6072 | 0.2149 | 0.6202 | 0.6645 | 0.0177 | 0.5148 | 0.5321 |
| 2526 | bookmaker | 3312 | 0.2183 | 0.6255 | 0.6404 | 0.0176 | 0.4586 | 0.4620 |
| 2526 | ensemble_calibrated | 6072 | 0.2121 | 0.6137 | 0.6677 | 0.0250 | 0.5092 | 0.5321 |
| 2526 | ensemble_weighted | 6072 | 0.2118 | 0.6130 | 0.6680 | 0.0216 | 0.5122 | 0.5321 |
| 2627 | base_rate | 2354 | 0.2150 | 0.6204 | 0.6657 | 0.0194 | 0.5340 | 0.5510 |
| 2627 | bookmaker | 1284 | 0.2161 | 0.6216 | 0.6480 | 0.0303 | 0.4648 | 0.4720 |
| 2627 | ensemble_calibrated | 2354 | 0.2139 | 0.6173 | 0.6657 | 0.0302 | 0.5267 | 0.5510 |
| 2627 | ensemble_weighted | 2354 | 0.2131 | 0.6157 | 0.6657 | 0.0236 | 0.5299 | 0.5510 |

## Backtest – football / EPL

* Generated: 2026-12-02T17:52:39.183527+00:00
* Predicted period: 2024-08-01 → 2026-11-30 (880 matches)
* Validation (weights/calibration learned): 2024-08-16 → 2025-05-16
* Test (reported below): 2025-05-16 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 5962.0 | 0.2206 | 0.6306 | 0.6387 |
| ensemble_weighted | 12.0 | 5962.0 | 0.2206 | 0.6306 | 0.6387 |
| ensemble_equal | 12.0 | 5962.0 | 0.2207 | 0.6308 | 0.6370 |
| random_forest | 12.0 | 5962.0 | 0.2225 | 0.6349 | 0.6250 |
| poisson | 12.0 | 5962.0 | 0.2227 | 0.6351 | 0.6407 |
| elo | 12.0 | 5962.0 | 0.2227 | 0.6353 | 0.6273 |
| dixon_coles | 12.0 | 5962.0 | 0.2229 | 0.6356 | 0.6414 |
| xg | 12.0 | 5962.0 | 0.2234 | 0.6373 | 0.6317 |
| xgboost | 12.0 | 5962.0 | 0.2251 | 0.6405 | 0.6149 |
| lightgbm | 12.0 | 5962.0 | 0.2256 | 0.6417 | 0.6112 |
| logistic | 12.0 | 5962.0 | 0.2289 | 0.6527 | 0.6246 |
| base_rate | 12.0 | 5962.0 | 0.2328 | 0.6577 | 0.6105 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 520 | 0.2083 | 0.2083 |  | 0.2107 | 0.2089 | 0.2091 | 0.2083 | 0.2088 | 0.2082 |  |  |  |  |
| 1X2:away | brier (lower=better) | 520 | 0.1955 | 0.1955 | 0.1956 | 0.2132 | 0.1998 | 0.1973 | 0.1953 | 0.1993 | 0.1996 | 0.1971 | 0.2031 | 0.1965 | 0.1956 |
| 1X2:draw | brier (lower=better) | 520 | 0.1954 | 0.1954 | 0.1957 | 0.1960 | 0.1954 | 0.1958 | 0.1954 | 0.1958 | 0.1965 | 0.1985 | 0.2009 | 0.1944 | 0.1966 |
| 1X2:home | brier (lower=better) | 520 | 0.2236 | 0.2236 | 0.2178 | 0.2446 | 0.2264 | 0.2275 | 0.2236 | 0.2262 | 0.2283 | 0.2266 | 0.2330 | 0.2261 | 0.2267 |
| BTTS:yes | brier (lower=better) | 520 | 0.2472 | 0.2472 |  | 0.2494 | 0.2479 | 0.2490 | 0.2475 | 0.2478 | 0.2475 | 0.2559 | 0.2543 | 0.2496 | 0.2545 |
| DC:1X | brier (lower=better) | 520 | 0.1955 | 0.1955 | 0.1956 | 0.2132 | 0.1998 | 0.1973 | 0.1953 | 0.1993 | 0.1996 | 0.1971 | 0.2031 | 0.1965 | 0.1956 |
| DC:X2 | brier (lower=better) | 520 | 0.2236 | 0.2236 | 0.2178 | 0.2446 | 0.2264 | 0.2275 | 0.2236 | 0.2262 | 0.2283 | 0.2266 | 0.2330 | 0.2261 | 0.2267 |
| OU:over_1.5 | brier (lower=better) | 520 | 0.1673 | 0.1673 |  | 0.1690 | 0.1688 | 0.1681 | 0.1672 | 0.1687 | 0.1674 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 520 | 0.2486 | 0.2486 | 0.2498 | 0.2518 | 0.2495 | 0.2500 | 0.2490 | 0.2493 | 0.2495 | 0.2584 | 0.2585 | 0.2520 | 0.2607 |
| OU:over_3.5 | brier (lower=better) | 520 | 0.2098 | 0.2098 |  | 0.2135 | 0.2146 | 0.2105 | 0.2091 | 0.2143 | 0.2067 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 520 | 0.1717 | 0.1717 |  | 0.1788 | 0.1719 | 0.1735 | 0.1720 | 0.1718 | 0.1744 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 598 | 0.6250 | 0.6371 | 0.6042 | 0.6688 | True |
| 0.65-0.75 | 2318 | 0.7092 | 0.7049 | 0.6891 | 0.7203 | True |
| 0.75-0.85 | 2410 | 0.7899 | 0.7963 | 0.7824 | 0.8094 | True |
| 0.85-1.00 | 1107 | 0.9141 | 0.9223 | 0.9080 | 0.9345 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 707 | -11.3 | -0.0160 | 0.3027 | 4.2154 | 0.0088 | 707 | [-0.120, 0.092] |
| ensemble_calibrated | 1X2 | 506 | -21.5 | -0.0425 | 0.2451 | 4.9634 | 0.0121 | 506 | [-0.171, 0.100] |
| ensemble_calibrated | OU | 201 | 10.2 | 0.0506 | 0.4478 | 2.3324 | 0.0008 | 201 | [-0.080, 0.194] |
| ensemble_weighted | all | 707 | -11.3 | -0.0160 | 0.3027 | 4.2154 | 0.0088 | 707 | [-0.120, 0.092] |
| ensemble_weighted | 1X2 | 506 | -21.5 | -0.0425 | 0.2451 | 4.9634 | 0.0121 | 506 | [-0.171, 0.100] |
| ensemble_weighted | OU | 201 | 10.2 | 0.0506 | 0.4478 | 2.3324 | 0.0008 | 201 | [-0.080, 0.194] |
| dixon_coles | all | 737 | -33.8 | -0.0459 | 0.3528 | 3.5738 | 0.0033 | 737 | [-0.139, 0.042] |
| dixon_coles | 1X2 | 471 | -42.7 | -0.0907 | 0.2611 | 4.4374 | 0.0066 | 471 | [-0.211, 0.045] |
| dixon_coles | OU | 266 | 8.9100 | 0.0335 | 0.5150 | 2.0447 | -0.0026 | 266 | [-0.072, 0.133] |
| xgboost | all | 915 | -10.3 | -0.0113 | 0.3432 | 3.5106 | 0.0064 | 915 | [-0.096, 0.075] |
| xgboost | 1X2 | 599 | 9.3700 | 0.0156 | 0.2871 | 4.2652 | 0.0080 | 599 | [-0.103, 0.136] |
| xgboost | OU | 316 | -19.7 | -0.0623 | 0.4494 | 2.0803 | 0.0035 | 316 | [-0.163, 0.039] |
| elo | all | 803 | 26.6 | 0.0332 | 0.3450 | 3.7340 | 0.0060 | 803 | [-0.060, 0.121] |
| elo | 1X2 | 521 | 14.1 | 0.0270 | 0.2860 | 4.5122 | 0.0094 | 521 | [-0.104, 0.163] |
| elo | OU | 282 | 12.6 | 0.0446 | 0.4539 | 2.2962 | -0.0002 | 282 | [-0.073, 0.153] |
| base_rate | all | 919 | -9.7900 | -0.0107 | 0.3112 | 3.9832 | 0.0044 | 919 | [-0.098, 0.081] |
| base_rate | 1X2 | 628 | -6.6000 | -0.0105 | 0.2436 | 4.8369 | 0.0060 | 628 | [-0.126, 0.108] |
| base_rate | OU | 291 | -3.1900 | -0.0110 | 0.4570 | 2.1407 | 0.0011 | 291 | [-0.121, 0.096] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 220 | 0.2184 | 0.6256 | 0.6364 | 0.0677 | 0.5651 | 0.5091 |
| 2425 | bookmaker | 120 | 0.2011 | 0.5882 | 0.6500 | 0.1101 | 0.4721 | 0.4167 |
| 2425 | ensemble_calibrated | 220 | 0.1977 | 0.5785 | 0.6727 | 0.0651 | 0.5494 | 0.5091 |
| 2425 | ensemble_weighted | 220 | 0.1977 | 0.5785 | 0.6727 | 0.0651 | 0.5494 | 0.5091 |
| 2526 | base_rate | 4180 | 0.2151 | 0.6208 | 0.6708 | 0.0240 | 0.5561 | 0.5407 |
| 2526 | bookmaker | 2280 | 0.2113 | 0.6092 | 0.6596 | 0.0206 | 0.4646 | 0.4706 |
| 2526 | ensemble_calibrated | 4180 | 0.2064 | 0.6004 | 0.6883 | 0.0194 | 0.5356 | 0.5407 |
| 2526 | ensemble_weighted | 4180 | 0.2064 | 0.6004 | 0.6883 | 0.0194 | 0.5356 | 0.5407 |
| 2627 | base_rate | 1320 | 0.2221 | 0.6357 | 0.6455 | 0.0252 | 0.5437 | 0.5258 |
| 2627 | bookmaker | 720 | 0.2163 | 0.6214 | 0.6486 | 0.0219 | 0.4679 | 0.4611 |
| 2627 | ensemble_calibrated | 1320 | 0.2143 | 0.6178 | 0.6500 | 0.0313 | 0.5379 | 0.5258 |
| 2627 | ensemble_weighted | 1320 | 0.2143 | 0.6178 | 0.6500 | 0.0313 | 0.5379 | 0.5258 |

## Backtest – football / EREDIV

* Generated: 2026-12-02T18:07:46.795615+00:00
* Predicted period: 2024-08-01 → 2026-11-30 (733 matches)
* Validation (weights/calibration learned): 2024-08-10 → 2025-05-10
* Test (reported below): 2025-05-10 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 5206.0 | 0.2086 | 0.6049 | 0.6823 |
| ensemble_weighted | 12.0 | 5206.0 | 0.2086 | 0.6049 | 0.6823 |
| ensemble_equal | 12.0 | 5206.0 | 0.2088 | 0.6054 | 0.6831 |
| dixon_coles | 12.0 | 5206.0 | 0.2093 | 0.6078 | 0.6761 |
| poisson | 12.0 | 5206.0 | 0.2094 | 0.6076 | 0.6750 |
| xg | 12.0 | 5206.0 | 0.2103 | 0.6093 | 0.6796 |
| elo | 12.0 | 5206.0 | 0.2126 | 0.6152 | 0.6658 |
| random_forest | 12.0 | 5206.0 | 0.2135 | 0.6163 | 0.6681 |
| xgboost | 12.0 | 5206.0 | 0.2204 | 0.6336 | 0.6569 |
| lightgbm | 12.0 | 5206.0 | 0.2238 | 0.6435 | 0.6496 |
| base_rate | 12.0 | 5206.0 | 0.2275 | 0.6471 | 0.6446 |
| logistic | 12.0 | 5206.0 | 0.2287 | 0.6887 | 0.6481 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 454 | 0.1570 | 0.1570 |  | 0.1586 | 0.1587 | 0.1590 | 0.1572 | 0.1584 | 0.1566 |  |  |  |  |
| 1X2:away | brier (lower=better) | 454 | 0.1871 | 0.1871 | 0.1835 | 0.2195 | 0.1865 | 0.1899 | 0.1870 | 0.1861 | 0.1905 | 0.1994 | 0.2114 | 0.1917 | 0.1954 |
| 1X2:draw | brier (lower=better) | 454 | 0.1953 | 0.1953 | 0.1953 | 0.1958 | 0.1965 | 0.1946 | 0.1950 | 0.1972 | 0.1972 | 0.2031 | 0.2122 | 0.1945 | 0.1983 |
| 1X2:home | brier (lower=better) | 454 | 0.2133 | 0.2133 | 0.2120 | 0.2430 | 0.2139 | 0.2146 | 0.2131 | 0.2146 | 0.2174 | 0.2306 | 0.2297 | 0.2183 | 0.2282 |
| BTTS:yes | brier (lower=better) | 454 | 0.2312 | 0.2312 |  | 0.2325 | 0.2329 | 0.2440 | 0.2325 | 0.2324 | 0.2280 | 0.2492 | 0.2494 | 0.2375 | 0.2455 |
| DC:1X | brier (lower=better) | 454 | 0.1871 | 0.1871 | 0.1835 | 0.2195 | 0.1865 | 0.1899 | 0.1870 | 0.1861 | 0.1905 | 0.1994 | 0.2114 | 0.1917 | 0.1954 |
| DC:X2 | brier (lower=better) | 454 | 0.2133 | 0.2133 | 0.2120 | 0.2430 | 0.2139 | 0.2146 | 0.2131 | 0.2146 | 0.2174 | 0.2306 | 0.2297 | 0.2183 | 0.2282 |
| OU:over_1.5 | brier (lower=better) | 454 | 0.1137 | 0.1137 |  | 0.1143 | 0.1148 | 0.1156 | 0.1138 | 0.1150 | 0.1138 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 454 | 0.2271 | 0.2271 | 0.2255 | 0.2325 | 0.2297 | 0.2313 | 0.2278 | 0.2292 | 0.2268 | 0.2434 | 0.2495 | 0.2344 | 0.2414 |
| OU:over_3.5 | brier (lower=better) | 454 | 0.2403 | 0.2403 |  | 0.2477 | 0.2427 | 0.2458 | 0.2401 | 0.2423 | 0.2413 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 454 | 0.1221 | 0.1221 |  | 0.1296 | 0.1232 | 0.1257 | 0.1223 | 0.1227 | 0.1224 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 871 | 0.6233 | 0.6246 | 0.5972 | 0.6511 | False |
| 0.65-0.75 | 1388 | 0.7057 | 0.7378 | 0.7179 | 0.7567 | True |
| 0.75-0.85 | 2225 | 0.8007 | 0.8211 | 0.8074 | 0.8341 | True |
| 0.85-1.00 | 1400 | 0.9135 | 0.9350 | 0.9233 | 0.9450 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 496 | -48.2 | -0.0971 | 0.2500 | 4.6234 | 0.0106 | 496 | [-0.231, 0.056] |
| ensemble_calibrated | 1X2 | 337 | -38.9 | -0.1153 | 0.2047 | 5.4449 | 0.0066 | 337 | [-0.294, 0.084] |
| ensemble_calibrated | OU | 159 | -9.3000 | -0.0585 | 0.3459 | 2.8823 | 0.0191 | 159 | [-0.240, 0.116] |
| ensemble_weighted | all | 496 | -48.2 | -0.0971 | 0.2500 | 4.6234 | 0.0106 | 496 | [-0.231, 0.056] |
| ensemble_weighted | 1X2 | 337 | -38.9 | -0.1153 | 0.2047 | 5.4449 | 0.0066 | 337 | [-0.294, 0.084] |
| ensemble_weighted | OU | 159 | -9.3000 | -0.0585 | 0.3459 | 2.8823 | 0.0191 | 159 | [-0.240, 0.116] |
| dixon_coles | all | 627 | -35.6 | -0.0568 | 0.3684 | 3.2400 | -0.0002 | 627 | [-0.155, 0.042] |
| dixon_coles | 1X2 | 368 | -21.6 | -0.0587 | 0.3071 | 3.9118 | -0.0073 | 368 | [-0.199, 0.082] |
| dixon_coles | OU | 259 | -14.0 | -0.0541 | 0.4556 | 2.2853 | 0.0098 | 259 | [-0.162, 0.063] |
| xgboost | all | 796 | -32.4 | -0.0407 | 0.3593 | 3.2964 | 0.0031 | 796 | [-0.135, 0.062] |
| xgboost | 1X2 | 490 | 8.4600 | 0.0173 | 0.3224 | 3.9146 | 0.0013 | 490 | [-0.114, 0.158] |
| xgboost | OU | 306 | -40.9 | -0.1336 | 0.4183 | 2.3066 | 0.0059 | 306 | [-0.235, -0.034] |
| elo | all | 718 | -12.8 | -0.0178 | 0.3078 | 3.7083 | -0.0020 | 718 | [-0.116, 0.084] |
| elo | 1X2 | 494 | 15.5 | 0.0315 | 0.2955 | 4.1132 | -0.0055 | 494 | [-0.097, 0.168] |
| elo | OU | 224 | -28.3 | -0.1264 | 0.3348 | 2.8154 | 0.0057 | 224 | [-0.260, 0.025] |
| base_rate | all | 856 | -52.5 | -0.0613 | 0.2488 | 4.5777 | -0.0010 | 856 | [-0.169, 0.047] |
| base_rate | 1X2 | 608 | -17.7 | -0.0291 | 0.2188 | 5.2929 | -0.0035 | 608 | [-0.167, 0.109] |
| base_rate | OU | 248 | -34.8 | -0.1404 | 0.3226 | 2.8245 | 0.0053 | 248 | [-0.274, -0.006] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 275 | 0.2021 | 0.5903 | 0.6873 | 0.0489 | 0.5620 | 0.5491 |
| 2425 | bookmaker | 150 | 0.2123 | 0.6097 | 0.6733 | 0.0554 | 0.4731 | 0.4600 |
| 2425 | ensemble_calibrated | 275 | 0.1922 | 0.5674 | 0.6982 | 0.0574 | 0.5497 | 0.5491 |
| 2425 | ensemble_weighted | 275 | 0.1922 | 0.5674 | 0.6982 | 0.0574 | 0.5497 | 0.5491 |
| 2526 | base_rate | 3355 | 0.2025 | 0.5917 | 0.6945 | 0.0205 | 0.5659 | 0.5818 |
| 2526 | bookmaker | 1830 | 0.1998 | 0.5850 | 0.6907 | 0.0256 | 0.4735 | 0.4803 |
| 2526 | ensemble_calibrated | 3355 | 0.1895 | 0.5609 | 0.7189 | 0.0318 | 0.5641 | 0.5818 |
| 2526 | ensemble_weighted | 3355 | 0.1895 | 0.5609 | 0.7189 | 0.0318 | 0.5641 | 0.5818 |
| 2627 | base_rate | 1364 | 0.2053 | 0.5968 | 0.6972 | 0.0659 | 0.5732 | 0.6254 |
| 2627 | bookmaker | 743 | 0.2050 | 0.5980 | 0.7052 | 0.0423 | 0.4797 | 0.4980 |
| 2627 | ensemble_calibrated | 1364 | 0.1900 | 0.5616 | 0.7141 | 0.0493 | 0.5761 | 0.6254 |
| 2627 | ensemble_weighted | 1364 | 0.1900 | 0.5616 | 0.7141 | 0.0493 | 0.5761 | 0.6254 |

## Backtest – football / INTL

* Generated: 2026-12-02T18:21:43.055270+00:00
* Predicted period: 2024-06-01 → 2026-11-18 (2886 matches)
* Validation (weights/calibration learned): 2024-06-01 → 2025-06-10
* Test (reported below): 2025-06-10 → 2026-11-17
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 2210 | 0.6248 | 0.6199 | 0.6028 | 0.6367 | True |
| 0.65-0.75 | 5193 | 0.7023 | 0.7050 | 0.6945 | 0.7153 | True |
| 0.75-0.85 | 4631 | 0.7971 | 0.8020 | 0.7922 | 0.8114 | True |
| 0.85-1.00 | 5763 | 0.9234 | 0.9328 | 0.9272 | 0.9381 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 6840 | 0.2200 | 0.6309 | 0.6477 | 0.0090 | 0.4942 | 0.4953 |
| 2025 | ensemble_calibrated | 6840 | 0.1843 | 0.5433 | 0.7187 | 0.0184 | 0.4924 | 0.4953 |
| 2025 | ensemble_weighted | 6840 | 0.1846 | 0.5442 | 0.7174 | 0.0131 | 0.4934 | 0.4953 |
| 2026 | base_rate | 9787 | 0.2171 | 0.6245 | 0.6472 | 0.0092 | 0.5036 | 0.5082 |
| 2026 | ensemble_calibrated | 9787 | 0.1893 | 0.5573 | 0.7093 | 0.0170 | 0.4987 | 0.5082 |
| 2026 | ensemble_weighted | 9787 | 0.1896 | 0.5582 | 0.7081 | 0.0151 | 0.5001 | 0.5082 |

## Backtest – football / LALIGA

* Generated: 2026-12-02T17:56:18.306673+00:00
* Predicted period: 2024-08-01 → 2026-12-01 (899 matches)
* Validation (weights/calibration learned): 2024-08-15 → 2025-05-13
* Test (reported below): 2025-05-13 → 2026-11-30
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| dixon_coles | 12.0 | 6300.0 | 0.2101 | 0.6066 | 0.6622 |
| poisson | 12.0 | 6300.0 | 0.2101 | 0.6068 | 0.6613 |
| ensemble_equal | 12.0 | 6300.0 | 0.2103 | 0.6078 | 0.6727 |
| ensemble_weighted | 12.0 | 6300.0 | 0.2105 | 0.6082 | 0.6673 |
| ensemble_calibrated | 12.0 | 6300.0 | 0.2105 | 0.6082 | 0.6673 |
| random_forest | 12.0 | 6300.0 | 0.2114 | 0.6100 | 0.6590 |
| xgboost | 12.0 | 6300.0 | 0.2130 | 0.6138 | 0.6584 |
| lightgbm | 12.0 | 6300.0 | 0.2141 | 0.6165 | 0.6571 |
| xg | 12.0 | 6300.0 | 0.2147 | 0.6179 | 0.6527 |
| elo | 12.0 | 6300.0 | 0.2163 | 0.6213 | 0.6381 |
| logistic | 12.0 | 6300.0 | 0.2191 | 0.6330 | 0.6521 |
| base_rate | 12.0 | 6300.0 | 0.2290 | 0.6495 | 0.6110 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 547 | 0.2118 | 0.2118 |  | 0.2164 | 0.2113 | 0.2161 | 0.2120 | 0.2113 | 0.2117 |  |  |  |  |
| 1X2:away | brier (lower=better) | 547 | 0.1848 | 0.1848 | 0.1781 | 0.2073 | 0.1838 | 0.1885 | 0.1849 | 0.1839 | 0.1885 | 0.1894 | 0.1941 | 0.1887 | 0.1884 |
| 1X2:draw | brier (lower=better) | 547 | 0.1771 | 0.1771 | 0.1758 | 0.1837 | 0.1770 | 0.1785 | 0.1765 | 0.1770 | 0.1806 | 0.1755 | 0.1811 | 0.1750 | 0.1759 |
| 1X2:home | brier (lower=better) | 547 | 0.2157 | 0.2157 | 0.2086 | 0.2495 | 0.2133 | 0.2195 | 0.2154 | 0.2136 | 0.2256 | 0.2171 | 0.2227 | 0.2161 | 0.2155 |
| BTTS:yes | brier (lower=better) | 547 | 0.2440 | 0.2440 |  | 0.2468 | 0.2464 | 0.2530 | 0.2437 | 0.2463 | 0.2436 | 0.2474 | 0.2588 | 0.2427 | 0.2478 |
| DC:1X | brier (lower=better) | 547 | 0.1848 | 0.1848 | 0.1781 | 0.2073 | 0.1838 | 0.1885 | 0.1849 | 0.1839 | 0.1885 | 0.1894 | 0.1941 | 0.1887 | 0.1884 |
| DC:X2 | brier (lower=better) | 547 | 0.2157 | 0.2157 | 0.2086 | 0.2495 | 0.2133 | 0.2195 | 0.2154 | 0.2136 | 0.2256 | 0.2171 | 0.2227 | 0.2161 | 0.2155 |
| OU:over_1.5 | brier (lower=better) | 547 | 0.1695 | 0.1695 |  | 0.1762 | 0.1695 | 0.1759 | 0.1697 | 0.1695 | 0.1695 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 547 | 0.2398 | 0.2398 | 0.2344 | 0.2504 | 0.2402 | 0.2499 | 0.2396 | 0.2400 | 0.2420 | 0.2460 | 0.2449 | 0.2403 | 0.2438 |
| OU:over_3.5 | brier (lower=better) | 547 | 0.1903 | 0.1903 |  | 0.1988 | 0.1876 | 0.1980 | 0.1909 | 0.1877 | 0.1951 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 547 | 0.1551 | 0.1551 |  | 0.1621 | 0.1571 | 0.1562 | 0.1551 | 0.1571 | 0.1565 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 778 | 0.6254 | 0.6414 | 0.6127 | 0.6691 | True |
| 0.65-0.75 | 2599 | 0.7061 | 0.7330 | 0.7185 | 0.7470 | True |
| 0.75-0.85 | 2060 | 0.7910 | 0.8238 | 0.8096 | 0.8372 | True |
| 0.85-1.00 | 1356 | 0.9108 | 0.9381 | 0.9264 | 0.9480 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 692 | -174.4 | -0.2520 | 0.2500 | 4.2445 | -0.0034 | 692 | [-0.346, -0.155] |
| ensemble_calibrated | 1X2 | 451 | -134.2 | -0.2975 | 0.2040 | 5.1043 | -0.0002 | 451 | [-0.419, -0.168] |
| ensemble_calibrated | OU | 241 | -40.2 | -0.1669 | 0.3361 | 2.6354 | -0.0094 | 241 | [-0.295, -0.038] |
| ensemble_weighted | all | 692 | -174.4 | -0.2520 | 0.2500 | 4.2445 | -0.0034 | 692 | [-0.346, -0.155] |
| ensemble_weighted | 1X2 | 451 | -134.2 | -0.2975 | 0.2040 | 5.1043 | -0.0002 | 451 | [-0.419, -0.168] |
| ensemble_weighted | OU | 241 | -40.2 | -0.1669 | 0.3361 | 2.6354 | -0.0094 | 241 | [-0.295, -0.038] |
| dixon_coles | all | 705 | -122.9 | -0.1744 | 0.3291 | 3.6818 | -0.0002 | 705 | [-0.258, -0.087] |
| dixon_coles | 1X2 | 419 | -101.9 | -0.2431 | 0.2315 | 4.7696 | 0.0014 | 419 | [-0.371, -0.101] |
| dixon_coles | OU | 286 | -21.1 | -0.0737 | 0.4720 | 2.0882 | -0.0027 | 286 | [-0.170, 0.030] |
| xgboost | all | 964 | -86.3 | -0.0895 | 0.3693 | 3.3179 | -0.0024 | 964 | [-0.165, -0.011] |
| xgboost | 1X2 | 611 | -60.8 | -0.0996 | 0.3224 | 3.9476 | -0.0020 | 611 | [-0.198, 0.009] |
| xgboost | OU | 353 | -25.4 | -0.0721 | 0.4504 | 2.2279 | -0.0032 | 353 | [-0.164, 0.020] |
| elo | all | 946 | -203.2 | -0.2148 | 0.2960 | 3.4872 | -0.0077 | 946 | [-0.281, -0.145] |
| elo | 1X2 | 571 | -154.4 | -0.2705 | 0.2539 | 4.1277 | -0.0029 | 571 | [-0.362, -0.169] |
| elo | OU | 375 | -48.8 | -0.1302 | 0.3600 | 2.5119 | -0.0150 | 375 | [-0.233, -0.027] |
| base_rate | all | 1009 | -158.9 | -0.1575 | 0.2696 | 4.1886 | -0.0086 | 1009 | [-0.238, -0.072] |
| base_rate | 1X2 | 649 | -128.5 | -0.1980 | 0.2080 | 5.1101 | -0.0038 | 649 | [-0.312, -0.078] |
| base_rate | OU | 360 | -30.4 | -0.0845 | 0.3806 | 2.5274 | -0.0172 | 360 | [-0.185, 0.018] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 308 | 0.2257 | 0.6434 | 0.6299 | 0.0376 | 0.5181 | 0.4805 |
| 2425 | bookmaker | 168 | 0.1799 | 0.5382 | 0.7381 | 0.0588 | 0.4618 | 0.4345 |
| 2425 | ensemble_calibrated | 308 | 0.1950 | 0.5737 | 0.6883 | 0.0635 | 0.5124 | 0.4805 |
| 2425 | ensemble_weighted | 308 | 0.1950 | 0.5737 | 0.6883 | 0.0635 | 0.5124 | 0.4805 |
| 2526 | base_rate | 4180 | 0.2092 | 0.6075 | 0.6682 | 0.0190 | 0.5208 | 0.5333 |
| 2526 | bookmaker | 2280 | 0.2007 | 0.5858 | 0.6829 | 0.0178 | 0.4592 | 0.4575 |
| 2526 | ensemble_calibrated | 4180 | 0.1975 | 0.5803 | 0.7057 | 0.0313 | 0.5164 | 0.5333 |
| 2526 | ensemble_weighted | 4180 | 0.1975 | 0.5803 | 0.7057 | 0.0313 | 0.5164 | 0.5333 |
| 2627 | base_rate | 1529 | 0.2226 | 0.6370 | 0.6494 | 0.0328 | 0.5281 | 0.5356 |
| 2627 | bookmaker | 834 | 0.1913 | 0.5648 | 0.7146 | 0.0293 | 0.4637 | 0.4688 |
| 2627 | ensemble_calibrated | 1529 | 0.2038 | 0.5942 | 0.6848 | 0.0195 | 0.5357 | 0.5356 |
| 2627 | ensemble_weighted | 1529 | 0.2038 | 0.5942 | 0.6848 | 0.0195 | 0.5357 | 0.5356 |

## Backtest – football / LIGUE1

* Generated: 2026-12-02T18:02:02.005621+00:00
* Predicted period: 2024-08-01 → 2026-11-30 (720 matches)
* Validation (weights/calibration learned): 2024-08-16 → 2025-04-19
* Test (reported below): 2025-04-19 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_equal | 12.0 | 5274.0 | 0.2157 | 0.6198 | 0.6416 |
| ensemble_calibrated | 12.0 | 5274.0 | 0.2158 | 0.6199 | 0.6439 |
| ensemble_weighted | 12.0 | 5274.0 | 0.2158 | 0.6199 | 0.6439 |
| xg | 12.0 | 5274.0 | 0.2163 | 0.6218 | 0.6523 |
| poisson | 12.0 | 5274.0 | 0.2167 | 0.6217 | 0.6583 |
| dixon_coles | 12.0 | 5274.0 | 0.2168 | 0.6218 | 0.6572 |
| elo | 12.0 | 5274.0 | 0.2190 | 0.6268 | 0.6405 |
| random_forest | 12.0 | 5274.0 | 0.2196 | 0.6291 | 0.6325 |
| xgboost | 12.0 | 5274.0 | 0.2238 | 0.6389 | 0.6253 |
| lightgbm | 12.0 | 5274.0 | 0.2240 | 0.6403 | 0.6272 |
| logistic | 12.0 | 5274.0 | 0.2292 | 0.6658 | 0.6174 |
| base_rate | 12.0 | 5274.0 | 0.2294 | 0.6504 | 0.6151 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 457 | 0.2009 | 0.2009 |  | 0.2008 | 0.2033 | 0.2010 | 0.2004 | 0.2033 | 0.1988 |  |  |  |  |
| 1X2:away | brier (lower=better) | 457 | 0.1919 | 0.1919 | 0.1857 | 0.2128 | 0.1922 | 0.1943 | 0.1919 | 0.1920 | 0.1941 | 0.1992 | 0.2027 | 0.1985 | 0.1998 |
| 1X2:draw | brier (lower=better) | 457 | 0.1755 | 0.1755 | 0.1734 | 0.1776 | 0.1759 | 0.1762 | 0.1755 | 0.1758 | 0.1748 | 0.1788 | 0.1872 | 0.1755 | 0.1776 |
| 1X2:home | brier (lower=better) | 457 | 0.2271 | 0.2271 | 0.2184 | 0.2504 | 0.2280 | 0.2311 | 0.2264 | 0.2280 | 0.2305 | 0.2344 | 0.2366 | 0.2298 | 0.2329 |
| BTTS:yes | brier (lower=better) | 457 | 0.2478 | 0.2478 |  | 0.2482 | 0.2490 | 0.2499 | 0.2486 | 0.2491 | 0.2459 | 0.2618 | 0.2685 | 0.2523 | 0.2628 |
| DC:1X | brier (lower=better) | 457 | 0.1919 | 0.1919 | 0.1857 | 0.2128 | 0.1922 | 0.1943 | 0.1919 | 0.1920 | 0.1941 | 0.1992 | 0.2027 | 0.1985 | 0.1998 |
| DC:X2 | brier (lower=better) | 457 | 0.2271 | 0.2271 | 0.2184 | 0.2504 | 0.2280 | 0.2311 | 0.2264 | 0.2280 | 0.2305 | 0.2344 | 0.2366 | 0.2298 | 0.2329 |
| OU:over_1.5 | brier (lower=better) | 457 | 0.1834 | 0.1834 |  | 0.1842 | 0.1848 | 0.1857 | 0.1831 | 0.1850 | 0.1819 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 457 | 0.2438 | 0.2438 | 0.2379 | 0.2484 | 0.2462 | 0.2493 | 0.2434 | 0.2462 | 0.2404 | 0.2499 | 0.2597 | 0.2457 | 0.2503 |
| OU:over_3.5 | brier (lower=better) | 457 | 0.2210 | 0.2210 |  | 0.2254 | 0.2226 | 0.2254 | 0.2208 | 0.2225 | 0.2200 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 457 | 0.1606 | 0.1606 |  | 0.1689 | 0.1604 | 0.1629 | 0.1607 | 0.1604 | 0.1620 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 604 | 0.6250 | 0.6275 | 0.5946 | 0.6592 | False |
| 0.65-0.75 | 1797 | 0.7071 | 0.7023 | 0.6842 | 0.7197 | True |
| 0.75-0.85 | 2224 | 0.7928 | 0.7855 | 0.7709 | 0.7995 | True |
| 0.85-1.00 | 1056 | 0.9165 | 0.9186 | 0.9036 | 0.9314 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 583 | -148.9 | -0.2554 | 0.2281 | 4.2262 | -0.0143 | 583 | [-0.361, -0.147] |
| ensemble_calibrated | 1X2 | 412 | -117.9 | -0.2862 | 0.1796 | 4.9903 | -0.0169 | 412 | [-0.418, -0.145] |
| ensemble_calibrated | OU | 171 | -31.0 | -0.1813 | 0.3450 | 2.3851 | -0.0082 | 171 | [-0.327, -0.037] |
| ensemble_weighted | all | 583 | -148.9 | -0.2554 | 0.2281 | 4.2262 | -0.0143 | 583 | [-0.361, -0.147] |
| ensemble_weighted | 1X2 | 412 | -117.9 | -0.2862 | 0.1796 | 4.9903 | -0.0169 | 412 | [-0.418, -0.145] |
| ensemble_weighted | OU | 171 | -31.0 | -0.1813 | 0.3450 | 2.3851 | -0.0082 | 171 | [-0.327, -0.037] |
| dixon_coles | all | 631 | -119.8 | -0.1899 | 0.3138 | 3.5884 | -0.0124 | 631 | [-0.286, -0.097] |
| dixon_coles | 1X2 | 388 | -105.5 | -0.2720 | 0.2139 | 4.5576 | -0.0147 | 388 | [-0.401, -0.135] |
| dixon_coles | OU | 243 | -14.3 | -0.0589 | 0.4733 | 2.0409 | -0.0089 | 243 | [-0.169, 0.052] |
| xgboost | all | 780 | -83.6 | -0.1071 | 0.3513 | 3.3954 | -0.0069 | 780 | [-0.183, -0.024] |
| xgboost | 1X2 | 490 | -49.4 | -0.1008 | 0.3020 | 4.1641 | -0.0101 | 490 | [-0.214, 0.020] |
| xgboost | OU | 290 | -34.2 | -0.1178 | 0.4345 | 2.0967 | -0.0016 | 290 | [-0.212, -0.012] |
| elo | all | 692 | -102.1 | -0.1476 | 0.2890 | 3.8064 | -0.0101 | 692 | [-0.236, -0.050] |
| elo | 1X2 | 420 | -70.6 | -0.1681 | 0.2214 | 4.7802 | -0.0145 | 420 | [-0.304, -0.025] |
| elo | OU | 272 | -31.5 | -0.1160 | 0.3934 | 2.3027 | -0.0032 | 272 | [-0.232, 0.003] |
| base_rate | all | 782 | -109.0 | -0.1393 | 0.2647 | 4.1490 | -0.0106 | 782 | [-0.233, -0.043] |
| base_rate | 1X2 | 537 | -60.4 | -0.1125 | 0.2309 | 4.9577 | -0.0133 | 537 | [-0.237, 0.016] |
| base_rate | OU | 245 | -48.5 | -0.1981 | 0.3388 | 2.3764 | -0.0046 | 245 | [-0.312, -0.074] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 473 | 0.2041 | 0.5952 | 0.6829 | 0.0485 | 0.5381 | 0.5729 |
| 2425 | bookmaker | 258 | 0.2046 | 0.5934 | 0.7016 | 0.0780 | 0.4689 | 0.4612 |
| 2425 | ensemble_calibrated | 473 | 0.1965 | 0.5768 | 0.7125 | 0.0525 | 0.5390 | 0.5729 |
| 2425 | ensemble_weighted | 473 | 0.1965 | 0.5768 | 0.7125 | 0.0525 | 0.5390 | 0.5729 |
| 2526 | base_rate | 3366 | 0.2197 | 0.6306 | 0.6494 | 0.0223 | 0.5366 | 0.5270 |
| 2526 | bookmaker | 1836 | 0.2032 | 0.5912 | 0.6857 | 0.0178 | 0.4647 | 0.4619 |
| 2526 | ensemble_calibrated | 3366 | 0.2101 | 0.6083 | 0.6652 | 0.0195 | 0.5410 | 0.5270 |
| 2526 | ensemble_weighted | 3366 | 0.2101 | 0.6083 | 0.6652 | 0.0195 | 0.5410 | 0.5270 |
| 2627 | base_rate | 1188 | 0.2117 | 0.6126 | 0.6717 | 0.0178 | 0.5415 | 0.5556 |
| 2627 | bookmaker | 648 | 0.2030 | 0.5909 | 0.6744 | 0.0314 | 0.4684 | 0.4630 |
| 2627 | ensemble_calibrated | 1188 | 0.2002 | 0.5863 | 0.6953 | 0.0230 | 0.5403 | 0.5556 |
| 2627 | ensemble_weighted | 1188 | 0.2002 | 0.5863 | 0.6953 | 0.0230 | 0.5403 | 0.5556 |

## Backtest – football / MLS

* Generated: 2026-12-02T18:09:30.670742+00:00
* Predicted period: 2025-03-01 → 2026-12-07 (1055 matches)
* Validation (weights/calibration learned): 2025-03-01 → 2025-09-17
* Test (reported below): 2025-09-17 → 2026-11-29
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 1219 | 0.6246 | 0.6423 | 0.6195 | 0.6646 | True |
| 0.65-0.75 | 2122 | 0.7054 | 0.7149 | 0.6985 | 0.7307 | True |
| 0.75-0.85 | 3420 | 0.7972 | 0.8102 | 0.7990 | 0.8210 | True |
| 0.85-1.00 | 1431 | 0.9138 | 0.9315 | 0.9197 | 0.9417 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 1111 | 0.2039 | 0.5950 | 0.6841 | 0.0295 | 0.5606 | 0.5887 |
| 2025 | ensemble_calibrated | 1111 | 0.1926 | 0.5693 | 0.7102 | 0.0364 | 0.5594 | 0.5887 |
| 2025 | ensemble_weighted | 1111 | 0.1926 | 0.5693 | 0.7102 | 0.0364 | 0.5594 | 0.5887 |
| 2026 | base_rate | 5819 | 0.2060 | 0.6001 | 0.6853 | 0.0104 | 0.5677 | 0.5781 |
| 2026 | ensemble_calibrated | 5819 | 0.2013 | 0.5893 | 0.6955 | 0.0162 | 0.5687 | 0.5781 |
| 2026 | ensemble_weighted | 5819 | 0.2013 | 0.5893 | 0.6955 | 0.0162 | 0.5687 | 0.5781 |

## Backtest – football / PRIMEIRA

* Generated: 2026-12-02T18:06:10.575808+00:00
* Predicted period: 2024-08-01 → 2026-12-01 (713 matches)
* Validation (weights/calibration learned): 2024-08-09 → 2025-04-29
* Test (reported below): 2025-04-29 → 2026-11-30
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 5018.0 | 0.2034 | 0.5895 | 0.6608 |
| ensemble_weighted | 12.0 | 5018.0 | 0.2034 | 0.5895 | 0.6608 |
| ensemble_equal | 12.0 | 5018.0 | 0.2036 | 0.5897 | 0.6604 |
| poisson | 12.0 | 5018.0 | 0.2040 | 0.5903 | 0.6664 |
| dixon_coles | 12.0 | 5018.0 | 0.2044 | 0.5912 | 0.6672 |
| random_forest | 12.0 | 5018.0 | 0.2061 | 0.5958 | 0.6604 |
| xg | 12.0 | 5018.0 | 0.2076 | 0.6014 | 0.6580 |
| elo | 12.0 | 5018.0 | 0.2088 | 0.6028 | 0.6517 |
| xgboost | 12.0 | 5018.0 | 0.2147 | 0.6179 | 0.6501 |
| lightgbm | 12.0 | 5018.0 | 0.2149 | 0.6198 | 0.6469 |
| base_rate | 12.0 | 5018.0 | 0.2337 | 0.6596 | 0.5988 |
| logistic | 12.0 | 5018.0 | 0.2366 | 0.7880 | 0.6305 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 437 | 0.2094 | 0.2094 |  | 0.2112 | 0.2096 | 0.2116 | 0.2096 | 0.2095 | 0.2105 |  |  |  |  |
| 1X2:away | brier (lower=better) | 437 | 0.1747 | 0.1747 | 0.1748 | 0.2245 | 0.1744 | 0.1774 | 0.1744 | 0.1744 | 0.1824 | 0.1806 | 0.1985 | 0.1770 | 0.1798 |
| 1X2:draw | brier (lower=better) | 437 | 0.1874 | 0.1874 | 0.1859 | 0.1921 | 0.1872 | 0.1878 | 0.1876 | 0.1873 | 0.1889 | 0.1947 | 0.2357 | 0.1900 | 0.1963 |
| 1X2:home | brier (lower=better) | 437 | 0.1876 | 0.1876 | 0.1860 | 0.2415 | 0.1871 | 0.1920 | 0.1873 | 0.1871 | 0.1946 | 0.1995 | 0.2170 | 0.1904 | 0.1993 |
| BTTS:yes | brier (lower=better) | 437 | 0.2496 | 0.2496 |  | 0.2504 | 0.2523 | 0.2645 | 0.2506 | 0.2513 | 0.2497 | 0.2623 | 0.2838 | 0.2511 | 0.2625 |
| DC:1X | brier (lower=better) | 437 | 0.1747 | 0.1747 | 0.1748 | 0.2245 | 0.1744 | 0.1774 | 0.1744 | 0.1744 | 0.1824 | 0.1806 | 0.1985 | 0.1770 | 0.1798 |
| DC:X2 | brier (lower=better) | 437 | 0.1876 | 0.1876 | 0.1860 | 0.2415 | 0.1871 | 0.1920 | 0.1873 | 0.1871 | 0.1946 | 0.1995 | 0.2170 | 0.1904 | 0.1993 |
| OU:over_1.5 | brier (lower=better) | 437 | 0.1822 | 0.1822 |  | 0.1854 | 0.1842 | 0.1850 | 0.1823 | 0.1834 | 0.1836 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 437 | 0.2454 | 0.2454 | 0.2442 | 0.2490 | 0.2490 | 0.2501 | 0.2473 | 0.2480 | 0.2463 | 0.2677 | 0.2888 | 0.2502 | 0.2661 |
| OU:over_3.5 | brier (lower=better) | 437 | 0.2080 | 0.2080 |  | 0.2103 | 0.2112 | 0.2102 | 0.2079 | 0.2104 | 0.2101 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 437 | 0.1737 | 0.1737 |  | 0.1911 | 0.1738 | 0.1830 | 0.1741 | 0.1733 | 0.1760 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 521 | 0.6254 | 0.6296 | 0.5942 | 0.6636 | False |
| 0.65-0.75 | 2056 | 0.7068 | 0.7237 | 0.7072 | 0.7397 | True |
| 0.75-0.85 | 1534 | 0.7914 | 0.8057 | 0.7886 | 0.8218 | True |
| 0.85-1.00 | 1292 | 0.9150 | 0.9450 | 0.9337 | 0.9546 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 421 | -59.4 | -0.1411 | 0.2874 | 4.8471 | -0.0100 | 421 | [-0.271, -0.015] |
| ensemble_calibrated | 1X2 | 304 | -56.8 | -0.1869 | 0.2270 | 5.8379 | -0.0094 | 304 | [-0.345, -0.016] |
| ensemble_calibrated | OU | 117 | -2.5900 | -0.0221 | 0.4444 | 2.2727 | -0.0118 | 117 | [-0.191, 0.145] |
| ensemble_weighted | all | 421 | -59.4 | -0.1411 | 0.2874 | 4.8471 | -0.0100 | 421 | [-0.271, -0.015] |
| ensemble_weighted | 1X2 | 304 | -56.8 | -0.1869 | 0.2270 | 5.8379 | -0.0094 | 304 | [-0.345, -0.016] |
| ensemble_weighted | OU | 117 | -2.5900 | -0.0221 | 0.4444 | 2.2727 | -0.0118 | 117 | [-0.191, 0.145] |
| dixon_coles | all | 549 | -28.2 | -0.0514 | 0.4117 | 3.2852 | -0.0075 | 549 | [-0.145, 0.042] |
| dixon_coles | 1X2 | 317 | -22.5 | -0.0710 | 0.3218 | 4.3279 | -0.0138 | 317 | [-0.216, 0.084] |
| dixon_coles | OU | 232 | -5.6900 | -0.0245 | 0.5345 | 1.8603 | 0.0011 | 232 | [-0.126, 0.078] |
| xgboost | all | 746 | -70.4 | -0.0944 | 0.4075 | 2.9153 | 0.0005 | 746 | [-0.167, -0.017] |
| xgboost | 1X2 | 444 | -24.8 | -0.0558 | 0.3694 | 3.6102 | 0.0009 | 444 | [-0.166, 0.055] |
| xgboost | OU | 302 | -45.7 | -0.1512 | 0.4636 | 1.8937 | -0.0002 | 302 | [-0.236, -0.060] |
| elo | all | 577 | -49.1 | -0.0851 | 0.3899 | 2.7941 | -0.0094 | 577 | [-0.172, 0.001] |
| elo | 1X2 | 322 | -33.6 | -0.1044 | 0.3727 | 3.1699 | -0.0063 | 322 | [-0.238, 0.019] |
| elo | OU | 255 | -15.5 | -0.0607 | 0.4118 | 2.3195 | -0.0134 | 255 | [-0.179, 0.052] |
| base_rate | all | 837 | -131.0 | -0.1565 | 0.2724 | 4.6984 | -0.0183 | 837 | [-0.246, -0.065] |
| base_rate | 1X2 | 546 | -129.4 | -0.2369 | 0.1795 | 5.9884 | -0.0209 | 546 | [-0.359, -0.108] |
| base_rate | OU | 291 | -1.6500 | -0.0057 | 0.4467 | 2.2781 | -0.0135 | 291 | [-0.113, 0.098] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 308 | 0.1986 | 0.5849 | 0.7370 | 0.0939 | 0.5244 | 0.5942 |
| 2425 | bookmaker | 168 | 0.2108 | 0.6060 | 0.6607 | 0.0626 | 0.4575 | 0.4940 |
| 2425 | ensemble_calibrated | 308 | 0.1877 | 0.5578 | 0.7078 | 0.1029 | 0.5077 | 0.5942 |
| 2425 | ensemble_weighted | 308 | 0.1877 | 0.5578 | 0.7078 | 0.1029 | 0.5077 | 0.5942 |
| 2526 | base_rate | 3344 | 0.2210 | 0.6334 | 0.6486 | 0.0069 | 0.5243 | 0.5242 |
| 2526 | bookmaker | 1824 | 0.1889 | 0.5566 | 0.7083 | 0.0266 | 0.4559 | 0.4682 |
| 2526 | ensemble_calibrated | 3344 | 0.1977 | 0.5783 | 0.6920 | 0.0225 | 0.5124 | 0.5242 |
| 2526 | ensemble_weighted | 3344 | 0.1977 | 0.5783 | 0.6920 | 0.0225 | 0.5124 | 0.5242 |
| 2627 | base_rate | 1155 | 0.2234 | 0.6382 | 0.6468 | 0.0269 | 0.5227 | 0.5160 |
| 2627 | bookmaker | 630 | 0.1956 | 0.5711 | 0.6810 | 0.0479 | 0.4575 | 0.4556 |
| 2627 | ensemble_calibrated | 1155 | 0.2027 | 0.5896 | 0.6719 | 0.0262 | 0.5165 | 0.5160 |
| 2627 | ensemble_weighted | 1155 | 0.2027 | 0.5896 | 0.6719 | 0.0262 | 0.5165 | 0.5160 |

## Backtest – football / SAUDI

* Generated: 2026-12-02T18:23:35.609144+00:00
* Predicted period: 2025-03-01 → 2027-01-01 (521 matches)
* Validation (weights/calibration learned): 2025-03-01 → 2025-12-29
* Test (reported below): 2025-12-29 → 2026-11-28
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 512 | 0.6241 | 0.6074 | 0.5714 | 0.6423 | False |
| 0.65-0.75 | 1087 | 0.7059 | 0.7240 | 0.7012 | 0.7457 | True |
| 0.75-0.85 | 1441 | 0.7986 | 0.8015 | 0.7837 | 0.8182 | True |
| 0.85-1.00 | 1068 | 0.9190 | 0.9419 | 0.9290 | 0.9526 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 2365 | 0.2126 | 0.6144 | 0.6668 | 0.0187 | 0.5439 | 0.5552 |
| 2025 | ensemble_calibrated | 2365 | 0.1899 | 0.5601 | 0.7112 | 0.0259 | 0.5387 | 0.5552 |
| 2025 | ensemble_weighted | 2365 | 0.1899 | 0.5601 | 0.7112 | 0.0259 | 0.5387 | 0.5552 |
| 2026 | base_rate | 1232 | 0.2220 | 0.6355 | 0.6518 | 0.0153 | 0.5450 | 0.5398 |
| 2026 | ensemble_calibrated | 1232 | 0.1976 | 0.5789 | 0.7029 | 0.0316 | 0.5415 | 0.5398 |
| 2026 | ensemble_weighted | 1232 | 0.1976 | 0.5789 | 0.7029 | 0.0316 | 0.5415 | 0.5398 |

## Backtest – football / SERIEA

* Generated: 2026-12-02T17:58:19.368351+00:00
* Predicted period: 2024-08-01 → 2026-12-01 (890 matches)
* Validation (weights/calibration learned): 2024-08-17 → 2025-05-09
* Test (reported below): 2025-05-09 → 2026-11-30
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

| model | markets | n | brier | log_loss | accuracy |
|---|---|---|---|---|---|
| ensemble_calibrated | 12.0 | 6224.0 | 0.2139 | 0.6157 | 0.6407 |
| ensemble_weighted | 12.0 | 6224.0 | 0.2139 | 0.6157 | 0.6407 |
| ensemble_equal | 12.0 | 6224.0 | 0.2141 | 0.6161 | 0.6382 |
| poisson | 12.0 | 6224.0 | 0.2141 | 0.6161 | 0.6472 |
| dixon_coles | 12.0 | 6224.0 | 0.2141 | 0.6161 | 0.6456 |
| elo | 12.0 | 6224.0 | 0.2159 | 0.6210 | 0.6411 |
| random_forest | 12.0 | 6224.0 | 0.2169 | 0.6222 | 0.6250 |
| xg | 12.0 | 6224.0 | 0.2194 | 0.6284 | 0.6356 |
| xgboost | 12.0 | 6224.0 | 0.2217 | 0.6328 | 0.6276 |
| lightgbm | 12.0 | 6224.0 | 0.2227 | 0.6349 | 0.6285 |
| logistic | 12.0 | 6224.0 | 0.2287 | 0.6595 | 0.6295 |
| base_rate | 12.0 | 6224.0 | 0.2337 | 0.6593 | 0.5893 |

### Key markets (TEST period)

| market | metric | n | ensemble_calibrated | ensemble_weighted | bookmaker | base_rate | dixon_coles | elo | ensemble_equal | poisson | xg | lightgbm | logistic | random_forest | xgboost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1H_OU:over_0.5 | brier (lower=better) | 540 | 0.2208 | 0.2208 |  | 0.2217 | 0.2222 | 0.2214 | 0.2207 | 0.2222 | 0.2204 |  |  |  |  |
| 1X2:away | brier (lower=better) | 540 | 0.1974 | 0.1974 | 0.1877 | 0.2293 | 0.1940 | 0.1997 | 0.1978 | 0.1942 | 0.2068 | 0.2081 | 0.2080 | 0.2028 | 0.2069 |
| 1X2:draw | brier (lower=better) | 540 | 0.1803 | 0.1803 | 0.1782 | 0.1825 | 0.1801 | 0.1814 | 0.1803 | 0.1796 | 0.1804 | 0.1889 | 0.1964 | 0.1827 | 0.1865 |
| 1X2:home | brier (lower=better) | 540 | 0.2067 | 0.2067 | 0.1997 | 0.2427 | 0.2077 | 0.2084 | 0.2066 | 0.2077 | 0.2144 | 0.2116 | 0.2130 | 0.2089 | 0.2112 |
| BTTS:yes | brier (lower=better) | 540 | 0.2484 | 0.2484 |  | 0.2508 | 0.2493 | 0.2500 | 0.2490 | 0.2494 | 0.2523 | 0.2611 | 0.2732 | 0.2524 | 0.2600 |
| DC:1X | brier (lower=better) | 540 | 0.1974 | 0.1974 | 0.1877 | 0.2293 | 0.1940 | 0.1997 | 0.1978 | 0.1942 | 0.2068 | 0.2081 | 0.2080 | 0.2028 | 0.2069 |
| DC:X2 | brier (lower=better) | 540 | 0.2067 | 0.2067 | 0.1997 | 0.2427 | 0.2077 | 0.2084 | 0.2066 | 0.2077 | 0.2144 | 0.2116 | 0.2130 | 0.2089 | 0.2112 |
| OU:over_1.5 | brier (lower=better) | 540 | 0.1899 | 0.1899 |  | 0.1909 | 0.1914 | 0.1912 | 0.1898 | 0.1916 | 0.1902 |  |  |  |  |
| OU:over_2.5 | brier (lower=better) | 540 | 0.2513 | 0.2513 | 0.2501 | 0.2513 | 0.2555 | 0.2526 | 0.2512 | 0.2553 | 0.2526 | 0.2577 | 0.2692 | 0.2511 | 0.2576 |
| OU:over_3.5 | brier (lower=better) | 540 | 0.1879 | 0.1879 |  | 0.1897 | 0.1898 | 0.1894 | 0.1879 | 0.1896 | 0.1889 |  |  |  |  |
| TEAM_OU:home_over_0.5 | brier (lower=better) | 540 | 0.1851 | 0.1851 |  | 0.2017 | 0.1851 | 0.1861 | 0.1853 | 0.1854 | 0.1893 |  |  |  |  |

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 612 | 0.6284 | 0.6667 | 0.6346 | 0.6972 | True |
| 0.65-0.75 | 2814 | 0.7041 | 0.7129 | 0.6986 | 0.7267 | True |
| 0.75-0.85 | 1832 | 0.7886 | 0.8057 | 0.7900 | 0.8204 | True |
| 0.85-1.00 | 1330 | 0.9090 | 0.9331 | 0.9209 | 0.9435 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

| model | markets | bets | profit | roi | hit_rate | avg_odds | clv | clv_n | roi_ci90 |
|---|---|---|---|---|---|---|---|---|---|
| ensemble_calibrated | all | 766 | -78.6 | -0.1026 | 0.2768 | 4.1458 | -0.0032 | 766 | [-0.203, -0.004] |
| ensemble_calibrated | 1X2 | 543 | -81.2 | -0.1496 | 0.2063 | 4.9250 | 0.0021 | 543 | [-0.280, -0.021] |
| ensemble_calibrated | OU | 223 | 2.5900 | 0.0116 | 0.4484 | 2.2484 | -0.0160 | 223 | [-0.111, 0.140] |
| ensemble_weighted | all | 766 | -78.6 | -0.1026 | 0.2768 | 4.1458 | -0.0032 | 766 | [-0.203, -0.004] |
| ensemble_weighted | 1X2 | 543 | -81.2 | -0.1496 | 0.2063 | 4.9250 | 0.0021 | 543 | [-0.280, -0.021] |
| ensemble_weighted | OU | 223 | 2.5900 | 0.0116 | 0.4484 | 2.2484 | -0.0160 | 223 | [-0.111, 0.140] |
| dixon_coles | all | 799 | -83.4 | -0.1044 | 0.3191 | 3.6557 | -0.0046 | 799 | [-0.196, -0.013] |
| dixon_coles | 1X2 | 503 | -71.6 | -0.1424 | 0.2286 | 4.6135 | -0.0031 | 503 | [-0.268, -0.007] |
| dixon_coles | OU | 296 | -11.8 | -0.0400 | 0.4730 | 2.0280 | -0.0073 | 296 | [-0.137, 0.063] |
| xgboost | all | 1029 | -84.2 | -0.0818 | 0.3401 | 3.4441 | 0.0033 | 1029 | [-0.155, -0.003] |
| xgboost | 1X2 | 653 | -79.8 | -0.1222 | 0.2649 | 4.2187 | 0.0087 | 653 | [-0.234, -0.013] |
| xgboost | OU | 376 | -4.3600 | -0.0116 | 0.4707 | 2.0988 | -0.0060 | 376 | [-0.103, 0.078] |
| elo | all | 912 | -112.5 | -0.1234 | 0.3180 | 3.3749 | -0.0054 | 912 | [-0.196, -0.050] |
| elo | 1X2 | 607 | -120.1 | -0.1979 | 0.2438 | 3.9634 | 0.0006 | 607 | [-0.298, -0.091] |
| elo | OU | 305 | 7.5800 | 0.0249 | 0.4656 | 2.2036 | -0.0173 | 305 | [-0.079, 0.130] |
| base_rate | all | 1058 | -134.3 | -0.1270 | 0.2609 | 4.1784 | -0.0055 | 1058 | [-0.209, -0.037] |
| base_rate | 1X2 | 730 | -132.8 | -0.1820 | 0.1836 | 5.0305 | -0.0010 | 730 | [-0.292, -0.070] |
| base_rate | OU | 328 | -1.4900 | -0.0045 | 0.4329 | 2.2819 | -0.0155 | 328 | [-0.106, 0.102] |

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2425 | base_rate | 330 | 0.2154 | 0.6212 | 0.6667 | 0.0545 | 0.5212 | 0.5758 |
| 2425 | bookmaker | 180 | 0.2146 | 0.6191 | 0.6611 | 0.0780 | 0.4583 | 0.4667 |
| 2425 | ensemble_calibrated | 330 | 0.2143 | 0.6216 | 0.6667 | 0.0773 | 0.5085 | 0.5758 |
| 2425 | ensemble_weighted | 330 | 0.2143 | 0.6216 | 0.6667 | 0.0773 | 0.5085 | 0.5758 |
| 2526 | base_rate | 4180 | 0.2234 | 0.6384 | 0.6457 | 0.0269 | 0.5155 | 0.4940 |
| 2526 | bookmaker | 2280 | 0.2048 | 0.5955 | 0.6737 | 0.0169 | 0.4541 | 0.4531 |
| 2526 | ensemble_calibrated | 4180 | 0.2100 | 0.6079 | 0.6675 | 0.0135 | 0.5030 | 0.4940 |
| 2526 | ensemble_weighted | 4180 | 0.2100 | 0.6079 | 0.6675 | 0.0135 | 0.5030 | 0.4940 |
| 2627 | base_rate | 1430 | 0.2160 | 0.6221 | 0.6420 | 0.0464 | 0.5060 | 0.5427 |
| 2627 | bookmaker | 780 | 0.1848 | 0.5499 | 0.7205 | 0.0541 | 0.4631 | 0.4628 |
| 2627 | ensemble_calibrated | 1430 | 0.1946 | 0.5736 | 0.6923 | 0.0514 | 0.5152 | 0.5427 |
| 2627 | ensemble_weighted | 1430 | 0.1946 | 0.5736 | 0.6923 | 0.0514 | 0.5152 | 0.5427 |

## Backtest – football / UCL

* Generated: 2026-12-02T18:28:42.909185+00:00
* Predicted period: 2025-09-01 → 2026-12-31 (276 matches)
* Validation (weights/calibration learned): 2025-09-16 → 2026-01-28
* Test (reported below): 2026-01-28 → 2026-11-25
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 251 | 0.6254 | 0.6813 | 0.6312 | 0.7275 | True |
| 0.65-0.75 | 488 | 0.6995 | 0.6639 | 0.6279 | 0.6981 | False |
| 0.75-0.85 | 678 | 0.7996 | 0.8083 | 0.7822 | 0.8319 | True |
| 0.85-1.00 | 662 | 0.9129 | 0.9320 | 0.9141 | 0.9464 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 693 | 0.2039 | 0.5945 | 0.6797 | 0.0190 | 0.5647 | 0.5729 |
| 2025 | ensemble_calibrated | 693 | 0.1865 | 0.5529 | 0.7128 | 0.0445 | 0.5820 | 0.5729 |
| 2025 | ensemble_weighted | 693 | 0.1865 | 0.5529 | 0.7128 | 0.0445 | 0.5820 | 0.5729 |
| 2026 | base_rate | 968 | 0.2060 | 0.5982 | 0.6684 | 0.0175 | 0.5686 | 0.5754 |
| 2026 | ensemble_calibrated | 968 | 0.1843 | 0.5494 | 0.7190 | 0.0331 | 0.5942 | 0.5754 |
| 2026 | ensemble_weighted | 968 | 0.1843 | 0.5494 | 0.7190 | 0.0331 | 0.5942 | 0.5754 |

## Backtest – football / UEL

* Generated: 2026-12-02T18:30:30.815679+00:00
* Predicted period: 2025-09-01 → 2026-12-31 (272 matches)
* Validation (weights/calibration learned): 2025-09-24 → 2026-02-19
* Test (reported below): 2026-02-19 → 2026-11-26
* Refit every 7 days (ML every 28 days); no look-ahead.

### Headline (TEST period; markets produced by every model, pooled)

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

### Key markets (TEST period)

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

### Confidence buckets – calibrated ensemble (TEST period)

Hit rate within each probability band. A label is only supported when the lower bound of the 90% interval
is at or above the band's lower edge.

| bucket | n | mean_pred | hit_rate | hit_lo90 | hit_hi90 | supported |
|---|---|---|---|---|---|---|
| 0.60-0.65 | 166 | 0.6240 | 0.6807 | 0.6187 | 0.7369 | True |
| 0.65-0.75 | 589 | 0.7068 | 0.7182 | 0.6867 | 0.7476 | True |
| 0.75-0.85 | 559 | 0.7913 | 0.8104 | 0.7816 | 0.8361 | True |
| 0.85-1.00 | 298 | 0.9125 | 0.9060 | 0.8745 | 0.9303 | True |

### Betting simulation (opening prices, flat 1-unit stakes, edge ≥ 2%)

_no data_

### By period (calibrated ensemble vs baselines)

| period | model | n | brier | log_loss | accuracy | ece | mean_pred | hit_rate |
|---|---|---|---|---|---|---|---|---|
| 2025 | base_rate | 495 | 0.2187 | 0.6272 | 0.6242 | 0.0596 | 0.5374 | 0.5273 |
| 2025 | ensemble_calibrated | 495 | 0.2172 | 0.6251 | 0.6505 | 0.0196 | 0.5259 | 0.5273 |
| 2025 | ensemble_weighted | 495 | 0.2172 | 0.6251 | 0.6505 | 0.0196 | 0.5259 | 0.5273 |
| 2026 | base_rate | 935 | 0.2172 | 0.6239 | 0.6545 | 0.0462 | 0.5378 | 0.5561 |
| 2026 | ensemble_calibrated | 935 | 0.2015 | 0.5896 | 0.6845 | 0.0419 | 0.5363 | 0.5561 |
| 2026 | ensemble_weighted | 935 | 0.2015 | 0.5896 | 0.6845 | 0.0419 | 0.5363 | 0.5561 |
