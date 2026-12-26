# Preregistration: Two scoreboards for one war

Emil Fekete Davidsson, 26 December 2026. Written with Claude, an AI model made by Anthropic.

This file is committed before any script joins odds with oil returns. Later changes are limited to bug fixes, each logged in `docs/DECISIONS.md` with the numbers before and after.

## 1. What had been seen before this was written

- Checks on 26 December 2026 looked at contract coverage, price alignment and tanker visibility. The date 1 August 2026 was chosen from the visibility data.
- Monthly Brent averages and PortWatch counts for October and November 2026 had been compared before the design was written.
- The first run of the gate in `GATE.md` failed check G3, which asks for a Brent price at both ends of at least 90% of the 12-hour steps, with 87.9%. The check counted Friday evenings, when Brent is closed. Emil Fekete Davidsson corrected its calendar after seeing that number, with the threshold unchanged, and the check then gave 95.6%. **No odds had been compared with the real order of oil returns at that point**, and none have been since.
- Yahoo's Brent series was found to jump between contract months. Counting those steps as missing would give 87.0% and a failed gate (see `GATE.md`). The rule for them in section 4 uses oil prices only.
- The power simulation used the real odds with shuffled oil returns. It showed the spread of each arm's average odds change (0.173 and 0.174 in log-odds) and the correlation between the two arms (0.58). It did not show any relation with oil.
- Common knowledge of the war and of oil prices during 2026 was unavoidable.

## 2. Question and hypotheses

Does it matter what a prediction market settles on? One set of Polymarket contracts pays out on the ship count that IMF PortWatch publishes from AIS signals. Another set pays out on political events in the same war.

- **H1 (primary, two-sided).** Per unit of oil return, the odds of PortWatch-settled contracts move by a different amount than the odds of politically settled contracts.
- **H2 (primary, one-sided).** From 1 August 2026, when tracking had mostly lost the tankers, the PortWatch-settled response is weaker relative to the political one than before.
- **H3 (secondary).** In a Bayesian FAVAR, a surprise in the political odds explains more of Brent's forecast error variance than a surprise in the PortWatch-settled odds.
- **H4 (secondary).** Adding odds to market variables improves out-of-sample forecasts of Brent, and PortWatch-settled odds add nothing once political odds are included.

The two arms are about different events, not only different settlement sources. H1 alone cannot separate the two.

## 3. Contracts

Rules texts were read, classified and hashed in `config/contracts.yaml` and `config/contracts_extra.yaml`. The main test uses the contracts with a lifetime volume of at least USD 100,000 in the two arms: 15 PortWatch and 68 political. "Extra" contracts enter one robustness check only.

| Arm | Contracts | At least USD 100,000 | Number | Polymarket ids |
|---|---|---|---|---|
| political | US announces end of Iranian blockade | no | 2 | 2910486, 7780692 |
| political | US announces end of Iranian blockade | yes | 27 | 2910435, 2910436, 3128889, 3399409, 3399414, 3399415, 3399416, 3399417, 3399426, 3399427, 2910437, 3399428, 2910438, 3702025, 3702042, 3702045, 3128887, 4906127, 3128888, 6361051, 6282802, 4906128, 6907990, 3128886, 7155713, 7155711, 4906129 |
| political | US-Iran Final Nuclear Deal | yes | 9 | 2633426, 2633427, 2633428, 2633429, 2633430, 2696746, 3491459, 3491438, 2696747 |
| political | US-Iran Hormuz Agreement | yes | 10 | 3324624, 3324625, 3701629, 3701662, 5074918, 5074920, 5571194, 6612044, 5087226, 5087228 |
| political | US-Iran Hormuz Agreement | no | 5 | 5087227, 7370257, 7370256, 7394134, 7394133 |
| political | US-Iran nuclear deal | yes | 5 | 1402792, 1543487, 2111640, 957019, 2355359 |
| political | US-Iran nuclear deal | no | 4 | 7523883, 7523884, 7523885, 7523886 |
| political | US x Iran permanent peace deal | yes | 17 | 1919417, 2047426, 1919421, 2182248, 2182249, 2182250, 2099029, 2297854, 2324252, 1919425, 2334107, 2270330, 1962237, 2270338, 2413571, 2413572, 2155052 |
| portwatch | Strait of Hormuz traffic returns to normal | yes | 15 | 1540766, 2054133, 1809560, 2354976, 1971905, 2683710, 2535468, 2176262, 3128885, 2774056, 3501952, 2774057, 3501950, 3501951, 2176270 |
| portwatch | Strait of Hormuz traffic returns to normal | no | 5 | 7049746, 7029324, 7029325, 7029326, 7029327 |
| extra | US x Iran (Effective) Ceasefire | yes | 25 | 1466012, 1466015, 1706788, 1912494, 1569627, 1466016, 1896585, 1484894, 1484895, 2937523, 2937524, 2937525, 2937526, 2937527, 4095052, 4168072, 4095053, 4095054, 4095055, 6831493, 6831494, 6831495, 6831496, 1571566, 6831497 |
| extra | US x Iran (Effective) Ceasefire | no | 2 | 1466013, 1466014 |
| extra | Iran x Israel/US conflict ends | no | 2 | 1466148, 1466149 |
| extra | Iran x Israel/US conflict ends | yes | 7 | 1466150, 1706766, 1567746, 1567747, 1484914, 1484915, 1571571 |

Deadlines are read from the question text, at 23:59:59 New York time. "Will Strait of Hormuz traffic not return to normal in 2026?" is left out because it mirrors the contract for 31 December.

## 4. Main test: data

- **Unit and sample.** A contract at a 12-hour step, 10 March to 25 November 2026. Points are 00:00 and 12:00 UTC.
- **Odds.** The price of the YES token from Polymarket's price history with 12-hour buckets, which is the first price in the bucket. A price is usable when it is between 0.03 and 0.97 and the deadline is at least 3 days away. A contract enters a step when its price is usable at both ends.
- **`dy_it`.** Change in log-odds over the step. All contracts are worded so that a rise means de-escalation. Winsorised at the 1st and 99th percentiles of the pooled sample.
- **`r_t`.** Brent (`BZ=F`) log return over the step divided by the square root of its trailing EWMA variance (decay 0.94, past steps only, started on the first 20 steps from 3 February 2026). Hourly bars are stamped with their start, so the price at 00:00 is the close of the 23:00 bar and the price at 12:00 is the close of the 11:00 bar.
- **Closed market.** Points without a Brent price are dropped, so a closed period is merged into the next open step, and the odds change covers the same window.
- **Rolls.** ICE Brent expiries: 31 March, 30 April, 29 May, 30 June, 31 July, 28 August, 30 September and 30 October 2026 (last business day of the second month before delivery; 31 August is a bank holiday in England). Steps that overlap the 24 hours after 19:30 UTC on an expiry day have no return.
- **Jumps between contract months.** An hour is flagged when Brent moves by more than 2% and by more than 2% relative to WTI in the same direction. A step whose flagged hours sum to more than 2% in either direction has no return.
- **`PW_i`** is 1 for the PortWatch arm. **`Late_t`** is 1 for steps that start on or after 1 August 2026, 00:00 UTC.
- **`Z_it`** holds the absolute log-odds at the start of the step, log days to the deadline and log lifetime volume, each centred on its sample mean.
- Steps where only one arm has a contract are dropped. This leaves 264 steps, 126 before 1 August and 138 after, and 2,838 contract-steps.

## 5. Main test: equation and tests

`dy_it = a_i + d_t + c (PW_i x Late_t) + b1 (r_t x PW_i) + b2 (r_t x PW_i x Late_t) + h'Z_it + g'(r_t x Z_it) + k'(r_t x Z_it x Late_t) + e_it`

`a_i` and `d_t` are contract and step effects. The main effect of volume is absorbed by `a_i`. Weights give both arms the same total weight in every step and are equal within an arm.

- **H1:** `theta1 = b1 + b2 x mean(Late)` against zero, two-sided. The mean is over steps.
- **H2:** `b2 > 0`, one-sided. De-escalation odds should fall when oil rises, so a weaker PortWatch response is a positive coefficient.
- **Bootstrap.** Stationary block bootstrap over steps, mean block 10, 1,999 draws, seed 20261226. All contracts in a step stay together. The H1 p-value is the share of draws with `|theta* - theta| >= |theta|`; the H2 p-value is the share with `b2* - b2 >= b2`; both with one added to numerator and denominator. Intervals are the estimate plus and minus the 95% quantile of `|theta* - theta|`.
- **Cut-off for H2.** In the gate's simulations without an injected gap, a nominal 5% test of H2 rejected too often (8.1% in the first run, 6.6% on the final calendar). The cut-off is therefore taken from samples 1 to 2,000 without a gap: **H2 needs a bootstrap p-value of at most 0.038 for a 5% test** (0.018 for 2.5%). On samples 2,001 to 4,000 this cut-off gives 5.6% false alarms and 96.2% power against a fall in the PortWatch arm's correlation from 0.4 to 0.1. Power is above 80%, so H2 stays primary.
- **Holm correction** across H1 and H2. H2 enters with its calibrated p-value, which is the rank of its bootstrap p-value among the 2,000 simulated ones without a gap. A hypothesis passes when its Holm-adjusted p-value is below 0.05.
- **Yardstick, run first.** Political arm alone, without step effects: `dy_it = a_i + beta r_t + e_it`, same weights and bootstrap. If beta is not negative with a two-sided p-value below 0.05, the paper says that the comparison has no working yardstick.
- **Responses by arm and period**, for display: each arm alone, `dy_it = a_i + c Late_t + beta_early r_t (1 - Late_t) + beta_late r_t Late_t + e_it`, with intervals.

Power for H1 at the 5% level is 93.6% when the arms' indices have correlations of 0.4 and 0.2 with oil. False alarms are 5.4% (`results/gate/power.json`).

## 6. Matched version

Each PortWatch observation is paired with political observations from the same step whose log-odds differ by at most 0.5 and whose days to the deadline are within a factor of two. PortWatch observations without a match are dropped. Within a step every matched PortWatch observation has equal weight, and that weight is split equally over its political partners. The equation and bootstrap are the same. **If fewer than half of the PortWatch observations after 1 August find a match, H2 is exploratory whatever its p-value.** The matched version "agrees" when `theta1` and `b2` have the same signs as in the main test.

## 7. Robustness, all reported

1. WTI in place of Brent (`CL=F`, with the NYMEX expiry calendar and the same rule for jumps).
2. Daily steps, between 00:00 UTC points.
3. One lead and one lag of `r_t`, each interacted with `PW_i`.
4. Price limits of 0.05 and 0.95.
5. Ceasefire and "conflict ends" contracts added to the political arm.
6. One contract left out at a time.
7. The break moved to 1 July and to 1 September.
8. 200 random placebo dates for the break, drawn uniformly from the steps with at least 40 steps on each side: the share with a `b2` at least as large as the estimate.
9. The log visibility ratio in place of `Late_t`: minus the log of visible over estimated tankers, from the confirmed estimates in `config/dark_estimates.yaml`, averaged over estimates with the same window midpoint, linear in time between midpoints and constant outside them. Higher means darker, so H2 still predicts a positive coefficient.
10. Steps with a jump between contract months kept as they are.
11. The same steps kept, with the flagged hours given WTI's move.
12. Contracts that only need a usable price at the start of the step.

Items 10 to 12 follow from the fault in the price series and from the choice of usable prices. They are listed here because they were known before the freeze.

## 8. FAVAR (H3)

- **Days.** A day ends at 00:00 UTC on a weekday. Every variable stamped t is known at t. Brent returns are sums of hourly moves, where flagged hours get WTI's move.
- **Panel.** 37 daily series on energy futures, volatility indices, yields, currencies, metals, equity indices and tanker shares, listed in `src/fetch/daily_panel.py`. Log changes, or changes for yields, standardised. Brent is not in the panel, WTI is.
- **Odds indices.** Each usable price becomes a hazard, `-ln(1 - p) / days to deadline`. The plain average within an arm is expressed as the log-odds of the event within 60 days. Days without a usable contract carry the last value forward. This concerns 23 of 179 days, most of them between 30 March and 21 April. The sample ends on the last day when both indices are observed.
- **State.** 3 principal components, the political index, the PortWatch index and the Brent return, 5 lags.
- **Prior.** Normal-inverse-Wishart with Minnesota moments as in Giannone, Lenza and Primiceri: prior mean 1 on the first own lag of the odds indices and 0 for the other variables, variance falling with the squared lag, scales from univariate AR(1) residuals, a flat intercept, `d = n + 2`. The tightness `lambda` maximises the marginal likelihood under a flat hyperprior.
- **Shocks.** Cholesky, in the order factors, political, PortWatch, Brent, and with the two odds indices exchanged. A third and fourth version put the odds indices before the factors. The shocks are called surprises in the odds, never causes.
- **Output.** Impulse responses and variance decompositions up to 20 days with 68% and 90% bands from 5,000 posterior draws. Explosive draws are discarded and counted.
- **H3 is supported** when the posterior probability that the political share of Brent's variance at 10 days exceeds the PortWatch share is at least 0.95 under both main orderings.
- **Checks.** Local projections, 2 and 5 factors, and a sample that starts on 22 April 2026, after the last long gap.

## 9. Forecasts (H4)

- **Targets.** Brent log return over the next 1 and 5 trading days, and the absolute return over the next day, in per cent.
- **Information sets.** A: Brent's returns over 1, 5 and 20 days, its 20-day volatility, the levels of OVX and VIX, and the latest daily changes of the 37 panel series. B: A plus the level, 1-day and 5-day change of the political index. C: B plus the same three for the PortWatch index.
- **Models**, each in a Pipeline with a StandardScaler: Ridge (penalty 1, 10, 100, 1000), ElasticNet (penalty 0.01, 0.1, 1; L1 share 0.2, 0.8), RandomForestRegressor (300 trees, a third of the features per split, leaves of at least 5 or 20), HistGradientBoostingRegressor (depth 2, learning rate 0.05, 50 or 150 iterations, leaves of at least 10). Tuning by an inner TimeSeriesSplit with 3 folds and a gap as long as the horizon.
- **Scheme.** Expanding window, at least 90 trading days, refitted daily. A training row is used only if its target was known at the forecast date.
- **Benchmarks.** A zero return, and the mean absolute return of the training window.
- **Tests.** Out-of-sample R², Clark-West for nested sets, Diebold-Mariano with the small-sample correction of Harvey, Leybourne and Newbold. The family is B against A and C against B for 3 targets and 4 models, 24 Clark-West tests, with a Holm correction. Clark-West is derived for least squares, so for these models it is an approximation.
- **H4** has two parts. Odds improve forecasts if at least one B against A test passes after the correction. PortWatch odds add nothing if no C against B test passes.
- **Permutation importance** by group of features, on the test days, with 95% intervals from the block bootstrap.
- **Smallest detectable improvement.** The gain in out-of-sample R² that a one-sided 5% Diebold-Mariano test would find with 80% power, from the long-run variance of the loss difference.
- The contracts were chosen by lifetime volume, which uses later information. This is a retrospective comparison of information sets, not a forecast someone could have made at the time. A second version uses every contract in the two arms regardless of volume.

## 10. What the results may be called

- H1 and H2 both pass, the PortWatch-settled odds respond less, and the matched version agrees: "The odds that settled on ship tracking followed oil less closely, and the gap grew when tankers went dark. That is what a broken yardstick would produce, but other explanations remain."
- H1 passes and H2 does not: "The two kinds of contract follow oil differently. This study can't say that the settlement source is the reason."
- H2 passes and H1 does not: "There was no gap on average, but one opened after 1 August. The date fits the loss of tracking, and so would other changes in the war."
- The PortWatch-settled odds respond more: say first that the result goes against the idea behind the project.
- Neither passes: "No difference was found. The test would have found a gap of the size in G6 about 9 times out of 10."
- H2 was made exploratory by G6 or by the matching rule: report its estimate and interval without the word significant, and choose the sentence as if it had not passed.
- The yardstick fails: "The political odds did not follow oil either, so the comparison says nothing about settlement."

## 11. Order of work

The code is developed on simulated data. The primary analysis then runs once with `python -m src.analysis.main`, which writes the time and the hash of this file into its output.
