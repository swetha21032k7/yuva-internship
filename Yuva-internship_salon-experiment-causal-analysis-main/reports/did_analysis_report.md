# Difference-in-Differences (DiD) Analysis

> **SYNTHETIC / SIMULATED DATA ONLY.** The assigned groups, records, outcomes, and findings are generated for practice and are not actual salon business evidence.

## Executive summary and metric

This analysis compares the simulated 2025-01-01 to 2025-06-30 pre-period with the 2025-07-01 to 2025-12-31 post/experiment period. The primary metric is total revenue divided by all appointment rows for each outlet-period. Cancelled and no-show rows remain in the denominator and have zero recorded revenue. The analysis retains outlet identity and gives outlets equal weight for its primary DiD estimand.

There are 22 outlets (11 treatment, 11 control) and 44 outlet-period observations. The estimated outlet-clustered DiD for revenue per appointment is INR -204.39 (95% CI INR -266.48 to INR -142.31; p=9.08448e-07). However, the pre-period test detects different linear trends (p=0.0189785), which weakens the parallel-trends assumption and makes a causal interpretation especially uncertain.

## Outlet-level pre/post outcomes and DiD arithmetic

Each outlet-period row includes appointment count, total revenue, revenue per appointment, estimated profit per appointment, and completion/cancellation/no-show rates. See `outputs/did/tables/outlet_period_metrics.csv` for all 44 outlet-period records.

| outcome | experiment_group | pre_period_mean | post_period_mean | change_post_minus_pre |
| --- | --- | --- | --- | --- |
| Average revenue per appointment | control | 2,672.162 | 2,664.394 | -7.768 |
| Average revenue per appointment | treatment | 2,686.281 | 2,474.118 | -212.163 |
| Estimated profit per appointment | control | 1,708.446 | 1,703.310 | -5.136 |
| Estimated profit per appointment | treatment | 1,718.029 | 1,580.540 | -137.488 |
| Completed appointment rate | control | 0.861 | 0.859 | -0.002 |
| Completed appointment rate | treatment | 0.860 | 0.861 | 0.001 |

DiD is calculated as (treatment post - treatment pre) - (control post - control pre).

### Outlet appointment volume

| experiment_group | period | mean_appointments_per_outlet | minimum_appointments | maximum_appointments |
| --- | --- | --- | --- | --- |
| control | post | 6,716.909 | 4,467 | 9,672 |
| control | pre | 6,708.091 | 4,333 | 9,658 |
| treatment | post | 6,919.455 | 5,226 | 8,707 |
| treatment | pre | 6,928.273 | 5,213 | 8,719 |

Outlet volumes are not equal. The outlet-level primary estimator gives each outlet equal weight; the appointment-weighted sensitivity below gives larger outlets more influence.

## Fixed-effects model and inference

For each outcome, the outlet-period model is `outcome ~ outlet fixed effects + post + treatment × post`. The coefficient on `treatment × post` is the DiD estimate. Standard errors use outlet-clustered CRV1 with finite-sample correction; t-based intervals and p-values use 21 cluster degrees of freedom. There are 44 outlet-period observations and 22 outlet clusters. With only 22 clusters, even corrected cluster-robust inference can remain unreliable.

| outcome | did_estimate | standard_error | ci_lower_95 | ci_upper_95 | p_value | inference_df | outlet_count | outlet_period_observations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Average revenue per appointment | -204.395 | 29.854 | -266.480 | -142.310 | 9.08e-07 | 21.000 | 22 | 44 |
| Estimated profit per appointment | -132.352 | 18.906 | -171.670 | -93.034 | 6.53e-07 | 21.000 | 22 | 44 |
| Completed appointment rate | 0.003 | 0.004 | -0.006 | 0.012 | 0.51 | 21.000 | 22 | 44 |

A second small-sample check compares the 11 outlet-level changes in each arm using Welch's t method and Satterthwaite degrees of freedom. The exact 11-of-22 balanced randomization test enumerates every possible assignment and tests the sharp null. Its p-value assumes the synthetic balanced assignment mechanism and no interference; it is not a confidence interval. All inference is conditional on the simulated assignment and strong assumptions.

| outcome | outlet_change_welch_estimate | outlet_change_welch_se | outlet_change_welch_ci_lower_95 | outlet_change_welch_ci_upper_95 | outlet_change_welch_p_value | outlet_change_welch_df | exact_randomization_p_value | exact_randomization_assignments |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Average revenue per appointment | -204.395 | 20.863 | -247.932 | -160.858 | 4.74e-09 | 19.875 | 2.84e-06 | 705,432 |
| Estimated profit per appointment | -132.352 | 13.212 | -159.915 | -104.789 | 3.11e-09 | 19.974 | 2.84e-06 | 705,432 |
| Completed appointment rate | 0.003 | 0.003 | -0.004 | 0.009 | 0.356 | 12.792 | 0.356 | 705,432 |

## Parallel trends assessment

Pre-period monthly revenue per appointment is first calculated for each outlet and month, then summarized as the equal-outlet mean within each group. The monthly chart and outlet-month data use only January through June 2025; no post-period observations enter this diagnostic.

| experiment_group | months | mean_monthly_outlet_revenue | min_monthly_outlet_revenue | max_monthly_outlet_revenue |
| --- | --- | --- | --- | --- |
| control | 6 | 2,672.110 | 2,615.356 | 2,722.869 |
| treatment | 6 | 2,686.802 | 2,640.886 | 2,732.784 |

The pre-period fixed-effects linear trend model estimates a treatment-minus-control slope difference of INR 24.08 per month (95% CI INR 4.38 to INR 43.79; p=0.0189785; 22 outlet clusters). The estimated group slopes are different at the 0.05 level under this model. A non-significant test does not prove parallel trends, and six pre-period months provide limited evidence. Visual and statistical diagnostics cannot establish the assumption.

## Appointment-weighted sensitivity

The primary estimator weights each outlet equally. This sensitivity table weights each appointment equally within each group-period, so larger outlets contribute more. A difference between these estimands reflects weighting as well as outcome changes; neither weighting scheme is universally correct without a target population decision.

| outcome | treatment_pre_appointment_weighted_mean | treatment_post_appointment_weighted_mean | control_pre_appointment_weighted_mean | control_post_appointment_weighted_mean | treatment_change | control_change | appointment_weighted_did | weighting_note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Average revenue per appointment | 2,685.898 | 2,473.754 | 2,671.755 | 2,662.829 | -212.143 | -8.926 | -203.217 | Each appointment is equally weighted; outlet volume is not equalized. |
| Estimated profit per appointment | 1,717.680 | 1,580.400 | 1,708.117 | 1,702.332 | -137.279 | -5.785 | -131.494 | Each appointment is equally weighted; outlet volume is not equalized. |

For revenue, the appointment-weighted DiD is INR -203.22 per appointment, compared with the equal-outlet estimate of INR -204.39.

## Discount, customer, and design diagnostics

| experiment_group | period | appointment_count | mean_discount_percentage | minimum_discount_percentage | maximum_discount_percentage | distinct_discount_values |
| --- | --- | --- | --- | --- | --- | --- |
| control | post | 73,886 | 0.000 | 0.000 | 0.000 | 1 |
| control | pre | 73,789 | 0.000 | 0.000 | 0.000 | 1 |
| treatment | post | 76,114 | 8.515 | 5.000 | 15.000 | 3 |
| treatment | pre | 76,211 | 0.000 | 0.000 | 0.000 | 1 |

| experiment_group | period | appointment_count | missing_customer_id_appointments | identified_customer_appointments | identified_customer_ids | missing_customer_id_share |
| --- | --- | --- | --- | --- | --- | --- |
| control | post | 73,886 | 2,940 | 70,946 | 33,264 | 0.040 |
| control | pre | 73,789 | 2,870 | 70,919 | 33,142 | 0.039 |
| treatment | post | 76,114 | 2,930 | 73,184 | 33,638 | 0.038 |
| treatment | pre | 76,211 | 2,957 | 73,254 | 33,618 | 0.039 |

Across both periods, 39,709 identified customer IDs appear at more than one outlet. This may indicate customer movement, but incomplete IDs and synthetic assignments prevent this from proving treatment spillover. Missing IDs total 11,697 appointments.

Treatment discount values vary (5%, 10%, and 15%), so the treatment is not a single uniform version. Outlet sizes are unequal; appointment-weighted and equal-outlet results answer different questions. Seasonal effects are a concern because pre and post periods are sequential halves of the year. Customer movement, customer mix, and spillover may violate no-interference assumptions; missing customer IDs limit identification. Pre-existing outlet differences are absorbed as time-invariant fixed effects, but changing outlet-specific factors can still bias DiD.

## Interpretation

1. Treatment revenue per appointment changed by INR -212.16 from pre to post.
2. Control revenue per appointment changed by INR -7.77.
3. Equal-outlet revenue DiD: INR -204.39 per appointment (model p=9.08448e-07; exact randomization p=2.83514e-06).
4. Pre-trend test slope difference: INR 24.08 per month (p=0.0189785), statistically different at 0.05 in this model and a warning against assuming parallel trends; this cannot prove or disprove the assumption by itself.
5. Under the finite-sample-corrected cluster-robust model, revenue DiD is statistically significant at 0.05; only 22 clusters are available.
6. Estimated profit DiD: INR -132.35 per appointment (95% CI INR -171.67 to INR -93.03; p=6.52768e-07). Profit is analyzed separately from revenue and is simulated.
7. Completion-rate DiD: 0.0029 (95% CI -0.0061 to 0.0118; p=0.510438).
8. This analysis cannot support a real-world business decision: all data are synthetic, the detectable pre-period trend difference weakens the parallel-trends assumption, treatment timing is confounded with calendar time, discount versions differ, outlets are few, and interference/outlet-specific time changes cannot be ruled out.

## Limitations and methods not performed

The difference-in-differences interpretation requires parallel untreated trends, no anticipation, stable group composition, no spillover/interference, and no other treatment-correlated changes. The pre-trend check is only diagnostic; it cannot verify these assumptions. Conventional cluster-robust standard errors with 22 outlets have small-cluster limitations despite finite-sample correction. Welch inference assumes independent outlet changes and uses only 11 outlets per arm. Exact randomization inference assumes a balanced random assignment mechanism and a sharp null. No CUPED analysis was performed.

## Charts

- `../outputs/did/revenue_pre_post_by_group.png`
- `../outputs/did/preperiod_parallel_trends.png`
- `../outputs/did/outlet_revenue_change.png`
- `../outputs/did/profit_pre_post_by_group.png`
- `../outputs/did/completion_rate_pre_post_by_group.png`
- `../outputs/did/did_effects.png`
