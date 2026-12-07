# CUPED Variance Reduction Analysis

> **SYNTHETIC / SIMULATED DATA ONLY.** The records and all results are generated for practice, not actual salon business evidence.

## 1. CUPED in simple terms

CUPED means **Controlled-experiment Using Pre-Experiment Data**. It uses a measurement from before treatment that predicts the later outcome to remove some predictable variation. Less outcome variation can make an estimate more precise, but CUPED does not automatically remove selection bias, time trends, spillovers, measurement errors, or a mismatch between the adjustment population and the target population.

`Adjusted Outcome = Y - θ(X - mean(X))`, where `Y` is the experiment-period outcome, `X` is a pre-period covariate, and `θ = Covariance(Y, X) / Variance(X)`. If pre-period revenue predicts experiment-period revenue, this subtracts the part of `Y` associated with a customer's or outlet's unusually high/low baseline.

## 2. Data periods and primary outcome

Only the cleaned appointment dataset was used. Pre-period: 2025-01-01 through 2025-06-30 (150,000 appointments). Experiment period: 2025-07-01 through 2025-12-31 (150,000 appointments). Outlet assignments were kept unchanged at 11 treatment and 11 control.

The approved primary metric is total revenue per appointment, including cancelled and no-show rows with zero revenue in the appointment denominator. Customer-level CUPED below uses **sum of revenue per identified customer**, so it is a different estimand and is not a substitute for the approved appointment-level primary metric.

## 3. Customer population, eligibility, and exclusions

Customer-level records are built from the union of nonmissing customer IDs in either period. Customers seen in only one period are kept in the audit table; missing-period revenue and visits are zero. CUPED is fit to baseline customers who had at least one pre-period appointment and whose visits all map to the same treatment/control assignment. Experiment-only IDs have no baseline covariate and are excluded from fitting. Customers visiting both treatment and control outlets have an inconsistent assignment and are flagged, not assigned to a single group.

| population | customer_count |
| --- | --- |
| All unique customers with a nonmissing ID | 39,979 |
| Customers present in both periods | 37,852 |
| Customers present only in pre-period | 1,032 |
| Customers present only in experiment period | 1,095 |
| Customers visiting multiple outlets | 39,709 |
| Customers with treatment assignment inconsistent across visits | 37,832 |
| CUPED-eligible baseline customers with consistent assignment | 1,837 |
| Known customers excluded from customer-level CUPED | 38,142 |

| diagnostic | count | interpretation |
| --- | --- | --- |
| Unique nonmissing customer IDs | 39,979 | Identified synthetic customer records only. |
| Customers visiting multiple outlets | 39,709 | Includes multiple outlets within the same assigned group. |
| Customers whose treatment assignment changes across visits | 37,832 | Mixed treatment/control outlet assignments; not forced into one group. |
| Baseline customers excluded for inconsistent assignment | 37,047 | Excluded from customer-level treatment/control CUPED comparison. |
| Experiment-only customers excluded from baseline CUPED cohort | 1,095 | No pre-period covariate; included in population counts but not CUPED fitting. |

| period | appointments | appointments_without_customer_id | appointments_with_customer_id | missing_customer_id_share | handling |
| --- | --- | --- | --- | --- | --- |
| pre | 150,000 | 5,827 | 144,173 | 0.039 | Excluded from customer-level CUPED; retained in outlet-level appointment metric. |
| experiment | 150,000 | 5,870 | 144,130 | 0.039 | Excluded from customer-level CUPED; retained in outlet-level appointment metric. |

Customer-level CUPED includes 1,837 of 39,979 unique identified customer IDs; 38,142 known IDs are excluded or flagged. There are 11,697 appointment records with missing customer IDs across both periods. Missing-ID records remain included in the outlet-level appointment metric but cannot be identified for customer-level CUPED.

The eligible population is not representative of all appointments: walk-ins without IDs are excluded; customers are weighted equally despite different visit counts; post-only customers are excluded because they lack a pre covariate; and inconsistent-assignment customers are excluded from customer treatment/control summaries. The CUPED baseline cohort also conditions on pre-period attendance and does not represent newly acquired post-period customers.

## 4. Customer-level baseline statistics and CUPED

| metric | mean | variance | standard_deviation | pre_post_correlation |
| --- | --- | --- | --- | --- |
| Pre-experiment revenue per eligible customer | 5,859.635 | 38,316,592.841 | 6,190.040 | 0.005 |
| Experiment-period revenue per eligible customer | 4,683.887 | 34,837,113.323 | 5,902.297 |  |
| CUPED-adjusted experiment revenue per eligible customer | 4,683.887 | 34,836,280.301 | 5,902.227 |  |

Customer-level θ = **0.004663**; the pre/post customer-revenue correlation is 0.00489. For this baseline cohort, original experiment-period outcome variance is **INR² 34,837,113.32** and adjusted variance is **INR² 34,836,280.30**. Absolute variance reduction is INR² 833.02, or **0.0024%**. The formula was independently re-evaluated with maximum absolute error 0.

The customer-level variance reduction is negligible at this precision, so it is not evidence of a practically useful CUPED gain. Variance reduction alone does not show that treatment caused an effect or that all appointments are represented.

## 5. Customer-level group comparison (descriptive only)

| outcome | treatment_eligible_customers | control_eligible_customers | treatment_unadjusted_mean | control_unadjusted_mean | treatment_adjusted_mean | control_adjusted_mean | unadjusted_treatment_minus_control | cuped_adjusted_treatment_minus_control | inference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Experiment-period revenue per eligible baseline customer | 969 | 868 | 4,311.352 | 5,099.770 | 4,310.664 | 5,100.538 | -788.418 | -789.874 | Descriptive only; customers are not independent randomized units. |

Unadjusted customer-level treatment-control difference is INR -788.42; after CUPED it is INR -789.87. These are descriptive customer-total revenue differences. No customer-level p-value or confidence interval is reported because customers are not independently randomized; assignment is shared within only 22 outlets.

## 6. Outlet-level CUPED and assignment-aware comparison

To connect variance reduction to the primary appointment metric without treating customers as randomized, a separate sensitivity applies CUPED to each outlet's pre- and experiment-period revenue per appointment. θ is estimated across 22 outlets. The outcome is then compared across 11 treatment and 11 control outlets. Welch intervals/p-values use outlet-level observations; exact balanced randomization p-values enumerate all 705,432 11-of-22 assignments under a sharp-null assumption. With only 22 outlets these checks remain small-sample and assumption-sensitive; the Welch interval also does not account for uncertainty in the estimated θ.

| analysis_level | eligible_units | theta | original_outcome_variance | adjusted_outcome_variance | absolute_variance_reduction | variance_reduction_percent | formula_max_abs_error | pre_post_correlation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Outlet-level revenue per appointment (cluster-aware sensitivity) | 22 | -0.563 | 10,810.104 | 10,450.996 | 359.109 | 3.322 | 0.000 | -0.182 |

| outcome | treatment_mean | control_mean | treatment_minus_control | standard_error | ci_lower_95 | ci_upper_95 | p_value | exact_randomization_p_value | assignment_units |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Unadjusted post revenue per appointment | 2,474.118 | 2,664.394 | -190.275 | 15.922 | -224.562 | -155.989 | 1.55e-08 | 2.84e-06 | 22 |
| CUPED-adjusted post revenue per appointment | 2,478.090 | 2,660.422 | -182.333 | 18.246 | -221.388 | -143.277 | 7.75e-08 | 2.84e-06 | 22 |

Outlet-level unadjusted effect is INR -190.28 (95% CI INR -224.56 to INR -155.99; p=1.55288e-08). CUPED-adjusted effect is INR -182.33 (95% CI INR -221.39 to INR -143.28; p=7.75222e-08; exact randomization p=2.83514e-06). This outlet-level result is more aligned with the assignment unit, but CUPED does not fix a failed parallel-trends assumption or establish causal impact.

## 7. Interpretation and limitations

1. Customer-level original outcome variance: INR² 34,837,113.32.
2. Customer-level CUPED-adjusted variance: INR² 34,836,280.30.
3. Customer-level variance reduction: 0.0024%.
4. Customer-level θ: 0.004663.
5. The customer-level treatment-control difference changed from INR -788.42 to INR -789.87; this is descriptive, not a valid customer-randomized effect.
6. Outlet-level standard error changed from INR 15.92 to INR 18.25; it increased despite a 3.32% reduction in across-outlet outcome variance. These results use 11 outlets per arm and are sensitive to small-cluster assumptions.
7. Customer-level CUPED excludes missing IDs and experiment-only customers, excludes mixed-assignment customers from group comparisons, and weights customers rather than appointments.
8. Effective independent assignment units are 22 outlets, not the number of customers or appointment records. Customers can share outlet-level treatment and may visit multiple outlets.
9. These synthetic analyses do not establish real-world causal impact or prove that CUPED is beneficial for the business decision.

Important remaining issues include only 22 outlets, unequal outlet sizes, heterogeneous treatment discounts, missing customer identities, possible cross-outlet spillovers, seasonality, baseline selection, and generated outcomes. The prior DiD analysis found a detectable pre-period trend difference; CUPED does not repair that parallel-trends concern. No raw or cleaned files were changed. No claim is made that CUPED proves causality.

## Charts

- `../outputs/cuped/customer_pre_vs_post_revenue.png`
- `../outputs/cuped/customer_revenue_distribution_before.png`
- `../outputs/cuped/customer_revenue_distribution_after.png`
- `../outputs/cuped/variance_comparison.png`
- `../outputs/cuped/outlet_effect_unadjusted_vs_cuped.png`
- `../outputs/cuped/outlet_treatment_control_adjusted_revenue.png`

No final project documentation or later analysis step is included.
