# Methodology

## Football models

| Model | Family | What it does |
|---|---|---|
| Poisson (Maher) | goal-rate | Team attack/defence + per-league intercept & home advantage, penalised weighted MLE, time decay ξ=0.0019/day. Lower divisions are pooled in (own intercept) so promoted teams have history. |
| Dixon-Coles | goal-rate | Same strengths + low-score dependence ρ (fitted) correcting 0-0/1-0/0-1/1-1. |
| xG model | shot-quality | Exponentially-weighted xG for/against (real xG when the source has it; otherwise a shots-on-target proxy whose coefficients are fitted by NNLS on the training data), opponent/venue normalised, multiplicative. |
| Elo | rating | World-Football-Elo-style with goal-difference multiplier, season regression, promoted-team prior = mean rating of the teams they replaced. 1X2 by multinomial logistic mapping fitted on past data; goal markets from Elo-implied supremacy. |
| Logistic regression, Random Forest, XGBoost, LightGBM | machine-learning | ~150 leak-free pre-match features (form 5/10/15, venue form, shots, xG, rest, congestion, H2H, season PPG, Elo, league scoring environment). Targets: result, over 2.5, BTTS. |
| Monte Carlo | (derived) | 20,000 simulated matches by half from the ensemble's expected goals with log-normal uncertainty; parameter draws give the 90% interval of every probability. Not counted as an independent model. |

All goal-rate models produce a full score matrix, from which every market is
derived exactly: 1X2, double chance, draw no bet, totals 0.5–4.5, BTTS, team
goals, clean sheets, correct score, Asian handicap (with pushes), half-time result
and first/second-half totals (via the league's measured first-half goal share).

## Basketball models

| Model | Family | What it does |
|---|---|---|
| Elo | rating | FiveThirtyEight-style (K=20, home court 100, MOV multiplier with autocorrelation damping, 25% season reversion). Win probability and margin mapping fitted on past games; margin SD = residual SD. |
| Efficiency + pace | efficiency | Opponent-adjusted offensive/defensive points per 100 possessions (weighted ridge on a sparse team design) × predicted pace (additive ridge pace model) → expected points for each team; margin/total SDs from residuals (dof-inflated). |
| Logistic regression, Random Forest, XGBoost | machine-learning | Win classifier + margin and total regressors on ~120 features (net/off/def ratings 5/10/15, pace, shooting %, rest, back-to-back, games in 7 days, NBA travel km, H2H, Elo). Regressor uncertainty is measured on a chronological hold-out. |
| Player model | – | Exponentially-weighted per-minute rates × expected minutes; negative-binomial distribution with the player's measured dispersion. Only produced after verifying availability on the current injury report and ≥5 recent games with ≥10 minutes. |

Half / quarter markets use the measured share of scoring and the measured ratio of
period-to-game variability; ties in a half/quarter are priced explicitly.

## Ensemble and agreement

* Models are averaged **within a family first** (one vote per family), then across
  families with weights learned from validation log loss.
* Reported per market: consensus, each model's probability, **between-family SD**,
  range, and the **effective number of independent models**
  `n_eff = n² / Σ ρᵢⱼ` using the correlation of models' historical predictions
  (from the backtest). Five models usually amount to ~1.2–2 independent opinions –
  agreement between correlated models is *not* independent confirmation.
* Calibration: Platt scaling per market, learned on an earlier period and **only
  kept if it improves log loss on a later hold-out**.

## Backtesting protocol (no leakage)

1. Walk-forward: refit every 7 days (ML every 28) using only matches finished
   before the window; features computed as-of kick-off (`merge_asof`, exact
   timestamps excluded) – unit tests tamper with future results and assert the
   features do not change.
2. Chronological **validation** (first 40%) → weights, calibration, correlations;
   **test** (last 60%) → all reported metrics.
3. Baselines on identical matches: league base rate (trailing) and, for football,
   the **bookmaker** (opening prices, margin removed).
4. Metrics: accuracy, Brier, log loss, ECE, reliability tables with Wilson
   intervals, results by market / league / season, ROI with bootstrap CI at
   *opening* prices and **closing-line value** vs closing prices.
5. Basketball line markets are tested at reference lines known before tip-off
   (trailing league averages); historical basketball odds are not freely available,
   so basketball ROI/CLV is not computed.

## Best opportunities

Only leagues with a walk-forward backtest can produce opportunities (override with
`--include-unvalidated`; labels are then marked *unverified*). Other leagues are still
predicted and shown, and the report lists them as "not ranked".

Filters: probability ≥ 60% (configurable), data quality ≥ 0.6, between-family SD
≤ 0.12, market validated in the league's backtest, and probability at least 4
points away from the league base rate (otherwise the "prediction" is just "this
usually happens"). Score (0–100) = probability 20%, backtest evidence 20%, data
quality 15%, family agreement 15%, specificity 15%, injury certainty 10%,
interval width 5%, adjusted for price edge, bookmaker disagreement and contradicted
labels. A **warning** is shown whenever the backtest hit rate in that probability
band (90% Wilson lower bound) does not reach the band – or the band has fewer than
50 backtest cases. If nothing qualifies, the list is empty.

## Performance tracking

Every market of every analysed fixture is stored **before kick-off** (SQLite
triggers refuse later inserts and any change to stored forecasts; re-scans add a
new version and flag the old one). After games finish, results are fetched,
markets settled, and performance is tracked by sport, league, market group,
confidence label and model, with a deterioration check (recent Brier vs own
history, z-test) and Spiegelhalter's calibration test.
