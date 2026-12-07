# A/B Testing and Statistical Analysis

> **SYNTHETIC / SIMULATED RESULTS ONLY.** These comparisons are generated practice data, not evidence about actual salon outlets or customers.

## Scope and metric

The primary comparison uses only the simulated experiment period (2025-07-01 through 2025-12-31). The primary metric follows the approved design: mean `total_revenue` per appointment. Cancelled and no-show records remain in the denominator and have zero recorded revenue. The analysis does not alter raw or cleaned files.

H0: the discount has no effect on average revenue per appointment. H1: it changes average revenue per appointment. The comparison is two-sided at alpha 0.05.

## Experiment-period descriptive results

| experiment_group | outlet_count | appointment_count | mean_revenue_per_appointment | median_revenue_per_appointment | sd_revenue_per_appointment | min_revenue_per_appointment | max_revenue_per_appointment | total_revenue | average_estimated_profit_per_appointment | completed_rate | cancellation_rate | no_show_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 11 | 73,886 | 2,662.829 | 1,400.000 | 3,570.918 | 0.000 | 16,200.000 | 196,745,750.000 | 1,702.332 | 0.859 | 0.091 | 0.050 |
| treatment | 11 | 76,114 | 2,473.754 | 1,275.000 | 3,297.684 | 0.000 | 15,450.000 | 188,287,330.000 | 1,580.400 | 0.861 | 0.090 | 0.049 |

- Treatment: 76,114 appointments across 11 outlets; pooled mean revenue per appointment INR 2,473.75.
- Control: 73,886 appointments across 11 outlets; pooled mean revenue per appointment INR 2,662.83.
- Pooled appointment-level mean difference (treatment - control): INR -189.07 (-7.10% of the control mean).

## Naive appointment-level comparison

- Difference: INR -189.07.
- 95% Welch confidence interval: [INR -223.89, INR -154.26].
- Two-sided p-value: 1.87252e-26.
- This exploratory calculation treats appointment rows as independent. That assumption is not appropriate for definitive inference because all appointments at an outlet share the same assignment.

## Outlet-level, cluster-aware comparison

The primary cluster-aware summaries first calculate revenue per appointment within each outlet, then give each outlet equal weight. A Welch comparison of the 11 outlet means per group provides a small-sample approximate interval and p-value. An exact balanced randomization test enumerates every possible 11-of-22 outlet assignment and tests the sharp null using the equal-weight outlet-mean difference. The exact test relies on the generator's balanced random assignment mechanism and no-interference/sharp-null assumptions.

- Outlet-mean difference (treatment - control): INR -190.28.
- Outlet-level Welch 95% CI: [INR -224.56, INR -155.99].
- Outlet-level Welch two-sided p-value: 1.55288e-08.
- Exact balanced-assignment randomization p-value: 2.83514e-06 (705,432 assignments enumerated).
- The outlet-level Welch interval does not include zero. With only 22 outlets, estimates and uncertainty remain sensitive to individual outlets; neither method establishes robust real-world causality.

The pooled appointment-level and equal-outlet estimates use different weighting: the first weights outlets by their appointment volumes, while the outlet-level analysis weights each randomized outlet equally.

## Effect size

The outlet-level Hedges' g is **-4.902** (Cohen's d before small-sample correction: -5.096). It standardizes the difference in outlet-average revenue per appointment by the pooled between-outlet standard deviation. The monetary difference is more directly business-interpretable. Statistical significance, if observed, would not by itself establish that a change is practically worthwhile. Practical business significance cannot be determined here because no minimum business-relevant effect or implementation-cost threshold was specified.

## Estimated profit comparison

| method | treatment_mean | control_mean | difference_treatment_minus_control | ci_lower | ci_upper | p_value |
| --- | --- | --- | --- | --- | --- | --- |
| Naive appointment-level Welch comparison (exploratory; ignores clustering) | 1,580.400 | 1,702.332 | -121.931 | -144.539 | -99.323 | 0.000 |
| Outlet-level Welch comparison (11 independent outlets per group) | 1,580.540 | 1,703.310 | -122.769 | -144.110 | -101.428 | 0.000 |
| Exact balanced outlet randomization (sharp-null test) |  |  | -122.769 |  |  | 0.000 |

Profit is not treated as revenue. These `estimated_profit` values subtract simulated estimated service and product costs. Consider the outlet-level estimate and interval rather than relying on the naive appointment-level p-value; this synthetic analysis does not prove a meaningful profit change.

## Randomization and pre-period balance

| experiment_group | outlet_count | appointment_count | mean_outlet_appointment_count | min_outlet_appointment_count | max_outlet_appointment_count | mean_outlet_revenue_per_appointment | pooled_revenue_per_appointment | mean_outlet_estimated_profit_per_appointment | mean_completed_rate | mean_cancellation_rate | mean_no_show_rate | mean_customer_age | known_customer_appointment_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 11 | 73,789 | 6,708.091 | 4,333 | 9,658 | 2,672.162 | 2,671.755 | 1,708.446 | 0.861 | 0.089 | 0.051 | 46.363 | 0.961 |
| treatment | 11 | 76,211 | 6,928.273 | 5,213 | 8,719 | 2,686.281 | 2,685.898 | 1,718.029 | 0.860 | 0.090 | 0.050 | 46.394 | 0.961 |

The outlet assignment is 11/11. In the experiment-period appointment rows, control has 73,886 (49.26%) and treatment has 76,114 (50.74%). This appointment split reflects outlet size and is not a customer-level sample-ratio-mismatch test.

The pre-period outlet details are in `preperiod_outlet_balance.csv`. Group balance summaries are descriptive and are not balance hypothesis tests.

## Secondary outcomes and customer IDs

| experiment_group | average_service_revenue_per_appointment | average_product_revenue_per_appointment | average_estimated_profit_per_appointment | completed_rate | cancellation_rate | no_show_rate | identified_customer_appointments | unique_identified_customers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 2,545.739 | 117.089 | 1,702.332 | 0.859 | 0.091 | 0.050 | 70,946 | 33,264 |
| treatment | 2,356.939 | 116.815 | 1,580.400 | 0.861 | 0.090 | 0.049 | 73,184 | 33,638 |

| experiment_group | identified_customers | customers_with_2plus_completed_appointments | completed_appointments_for_identified_customers | note |
| --- | --- | --- | --- | --- |
| control | 31,305 | 18,066 | 60,958 | Missing customer IDs are excluded, not treated as identities. |
| treatment | 31,785 | 18,656 | 62,987 | Missing customer IDs are excluded, not treated as identities. |

Walk-in rows with missing customer IDs are not counted as separate customers. Repeat-visit results describe only identified synthetic IDs and are secondary.

## Interpretation

1. Higher pooled mean: **control**.
2. Pooled difference: **INR -189.07** per appointment; outlet-equal-weight difference: **INR -190.28**.
3. Naive appointment-level comparison is statistically significant at 0.05 (p=1.87252e-26); it ignores clustering.
4. The outlet-level Welch interval does not include zero; see the exact randomization p-value and small-cluster caveats above.
5. Outlet-level Welch is statistically significant at 0.05 (p=1.55288e-08); exact randomization p=2.83514e-06. These are tests of the simulated assignment only.
6. Outlet-level estimated profit difference: INR -122.77 per appointment (95% CI INR -144.11 to INR -101.43; p=2.83514e-06 for exact randomization). This is not proof of a meaningful profit improvement.
7. Major limitations: synthetic outcomes and assignment, only 22 clusters, few outlets per arm, heterogeneous discount levels, possible cross-outlet spillovers, incomplete customer IDs, and a generated outcome model without demand response.

## Limitations and methods not performed

The exact balanced randomization p-value assumes the seeded balanced outlet assignment represents the randomization mechanism and tests a sharp null. The outlet-level Welch interval assumes independent outlet means and uses a small-sample t approximation; only 11 outlets are available per group. The naive appointment comparison is not definitive. Synthetic results are not actual business evidence. No Difference-in-Differences or CUPED analysis was performed.

## Charts

- `../outputs/ab_testing/group_revenue_comparison.png`
- `../outputs/ab_testing/revenue_distribution.png`
- `../outputs/ab_testing/outlet_level_revenue_comparison.png`
- `../outputs/ab_testing/revenue_confidence_intervals.png`
- `../outputs/ab_testing/appointment_status_comparison.png`
- `../outputs/ab_testing/estimated_profit_comparison.png`
