# Experiment Design - Salon Experiment & Causal Analysis

> **SIMULATED DESIGN, NOT REAL BUSINESS EVIDENCE.** The source records and the
> treatment/control assignment are synthetic. The dates below describe generated
> fields; they do not establish that a real experiment was launched or that any
> salon implemented a discount.

## 1. Executive summary

This document defines a proposed outlet-randomized experiment to evaluate a
promotional discount. The existing synthetic assignment has **11 treatment
outlets and 11 control outlets**. Its simulated pre-period is January 1 through
June 30, 2025 (181 days); its simulated experiment period is July 1 through
December 31, 2025 (184 days).

The primary outcome is total revenue per appointment. The historical
appointment-level mean and sample standard deviation in the simulated
pre-period are INR 2,678.94 and INR 3,588.64. A two-sided 5% relative minimum
detectable effect (MDE) is used only as an illustrative planning scenario. An
independent-appointment formula gives about 11,268 appointments per arm, but
this is **not a reliable cluster-adjusted power estimate**: treatment is assigned
to outlets, leaving only 22 independent assignment units (11 per group).

No hypothesis test, A/B test, Difference-in-Differences, CUPED, or causal
analysis is performed here. The data does not prove a discount effect.

## 2. Business objective

### Business problem

The fictional salon company wants to understand whether offering a promotional
discount changes the revenue generated per appointment across its Coimbatore
outlets.

### Why test discounts?

A discount may attract bookings or change the service mix, but it also lowers
the price paid on discounted services. Revenue could rise, fall, or remain
similar. Estimated profit may move differently from revenue because costs and
discounts affect margins.

### Business decision and expected benefit

A well-run experiment could help management decide whether to adopt, revise, or
stop a clearly specified discount strategy. The potential benefit is a better
evidence base for balancing appointment demand, revenue, and estimated
profitability. No positive result is assumed or guaranteed.

## 3. Business question and hypotheses

**Business question:** Among eligible appointments at participating outlets,
does offering the defined promotional discount change average total revenue
per appointment compared with normal pricing?

- **Null hypothesis (H0):** The promotional discount has no effect on average
  revenue per appointment; the treatment-control mean difference is zero.
- **Alternative hypothesis (H1):** The promotional discount changes average
  revenue per appointment; the treatment-control mean difference is not zero.
- **Test direction:** Two-sided, with alpha 0.05 for a future test.

A two-sided alternative is appropriate because a discount could increase
appointment volume yet lower revenue per appointment, or it could have a
negative or negligible overall effect. The direction should not be assumed in
advance.

## 4. Treatment and control groups

- **Unit of assignment:** Outlet.
- **Treatment:** The 11 outlets labelled `treatment` in the existing
  `experiment_group` field. In the simulated experiment period,
  `treatment_applied` is true and the appointment data contains discounts of
  5%, 10%, or 15%.
- **Control:** The 11 outlets labelled `control`. They retain normal simulated
  pricing and have zero recorded discount.
- **Assignment source:** Outlet labels were assigned in the synthetic-data
  generator using a fixed-seed shuffle and a balanced 11/11 split. This is a
  property of the simulation, not evidence of live operational randomization.
- **Assignment changes:** No outlet is reassigned in this step.

### Assignment consistency and descriptive balance

All **22** outlets are represented, with 11 in each group. Each outlet has one
fixed assignment, and the appointment-level group and treatment flag agree
with the outlet assignment and period.

| Simulated period/group | Appointment rows | Mean revenue per appointment (INR) | Known-customer appointment share | Mean recorded age (years) |
|---|---:|---:|---:|---:|
| Pre-period, control outlets | 73,789 | 2,671.75 | 96.11% | 46.34 |
| Pre-period, treatment outlets | 76,211 | 2,685.90 | 96.12% | 46.39 |
| Experiment period, control outlets | 73,886 | 2,667.29 | - | - |
| Experiment period, treatment outlets | 76,114 | 2,579.89 | - | - |

These are descriptive checks only. Appointment counts are fairly close at the
group level, but outlet size varies: pre-period counts range from 4,333 to 9,658
appointments per outlet. Similar simulated age and known-ID shares do not prove
that groups are exchangeable or remove outlet-level confounding.

## 5. Experiment metrics

### Primary metric

**Average revenue per appointment** = sum of `total_revenue` divided by the
number of appointment records in the stated outlet and period. The current data
records zero revenue for cancelled and no-show appointments; they remain in the
appointment denominator. A future protocol should preserve this denominator
definition.

Because assignment is by outlet, a future analysis must respect outlet
clustering. Appointment rows are not 300,000 independent treatment assignments.

### Secondary metrics

1. **Total revenue:** sum of `total_revenue`.
2. **Estimated profit:** total revenue minus `estimated_service_cost` and
   `estimated_product_cost`.
3. **Completed appointment rate:** completed appointments divided by all
   appointment records.
4. **Cancellation rate:** cancelled appointments divided by all appointment
   records.
5. **No-show rate:** no-show appointments divided by all appointment records.
6. **Average service revenue:** `service_revenue` per appointment, using the
   same all-appointment denominator.
7. **Average product revenue:** `product_revenue` per appointment, using the
   same denominator.
8. **Repeat-customer patterns:** completed appointments per nonmissing
   `customer_id`, and the share of identified customers with multiple completed
   appointments. Walk-ins without IDs are not treated as identifiable
   customers.

Revenue and profit must be analyzed separately. Revenue is money received;
estimated profit also subtracts estimated costs. A discount can change revenue
and estimated margin differently, and the cost fields are simulated estimates,
not observed accounting records.

## 6. Period and duration

The cleaned data contains these **simulated** date ranges:

| Period | Date range (inclusive) | Calendar days | Appointment records |
|---|---|---:|---:|
| Pre-experiment | 2025-01-01 to 2025-06-30 | 181 | 150,000 |
| Experiment | 2025-07-01 to 2025-12-31 | 184 | 150,000 |

These dates and `treatment_applied` values were generated for analysis
practice. They do not mean a real experiment was active. Six months per period
provide coverage across multiple months, but the treatment and pre-period occur
in different halves of one simulated year. Seasonal patterns and time changes
could therefore complicate comparisons. The current information is not enough
to conclude that a real outlet-randomized experiment would have adequate power.

## 7. Randomization and bias checks

- **Outlet assignment:** Assignment stays fixed for each outlet to limit
  contamination from applying different pricing policies within one outlet.
- **Small number of clusters:** There are only 22 independent assignment units,
  11 per group, regardless of the number of appointment records. Cluster-level
  inference with so few outlets is difficult and may have low power.
- **Outlet size:** Simulated pre-period outlet counts range from 4,333 to 9,658.
  Larger outlets can dominate appointment-weighted averages. A future protocol
  should define whether the target is an average appointment or an average
  outlet and plan an outlet-aware analysis.
- **Customer mix:** Synthetic pre-period recorded age means and known-customer
  shares are similar across groups, but unobserved differences may remain.
  Customer IDs are missing for some walk-ins.
- **Selection and implementation:** In a real trial, outlet eligibility,
  compliance, and customer self-selection into discounted services may differ.
  The simulated assignment does not establish real-world adherence.
- **Discount versions:** Treatment records contain 5%, 10%, and 15% offers.
  This is a heterogeneous treatment version. A real protocol should specify
  discount amount, eligible services/products, booking channels, exclusions,
  start/end timing, and how compliance is logged before launch.
- **Seasonality and time:** The pre-period and experiment period are
  nonconcurrent. Holidays, weather, local events, or general time trends could
  influence outcomes.
- **Spillover/interference:** Customers may visit more than one outlet or hear
  about promotions through shared channels. Such spillover could affect control
  outlets; customer identity is incomplete.
- **Other concurrent changes:** Staffing, opening hours, service availability,
  prices, or marketing could change alongside a promotion and complicate
  interpretation.

## 8. Sample size and power planning

The baseline is calculated from all 150,000 simulated pre-period appointments,
including zero-revenue cancelled and no-show records:

- Baseline mean revenue per appointment: **INR 2,678.94**.
- Appointment-level sample standard deviation: **INR 3,588.64**.
- Alpha: **0.05**, two-sided.
- Desired power: **80%**.
- Illustrative planning MDE: **5% of the baseline mean**, or about
  **INR 133.95 per appointment**.

For orientation only, the standard independent, equal-size two-group normal
approximation is:

`n per arm ≈ 2 × (z(1-alpha/2) + z(power))² × SD² / MDE²`

| Illustrative relative MDE | Absolute MDE (INR/appointment) | Naive appointments required per arm |
|---:|---:|---:|
| 5% | 133.95 | 11,268 |
| 10% | 267.89 | 2,817 |
| 15% | 401.84 | 1,252 |

The 5% MDE is a planning example, not a management-approved threshold. These
figures assume independent appointment observations and are **not valid
cluster-adjusted requirements** for an outlet-randomized experiment. Repeated
appointments within an outlet/customer are correlated, and only 11 outlets are
in each arm. Without a reliable outlet-level intracluster correlation and a
defensible small-cluster method, a cluster-adjusted sample size cannot be
estimated responsibly here. The large appointment count must not be mistaken
for a large number of randomized units.

## 9. Risks and limitations

- There are only 22 outlets, with 11 per group; this is a small number of
  independent randomized units.
- This generated assignment is balanced at 11/11, but the available outlet
  counts in a future real rollout or rerandomization could be imbalanced.
- All data, assignments, outcomes, prices, and costs are synthetic.
- Appointment counts per group are not exactly equal, and outlet sizes vary.
- Outlet-level differences and customer mix may affect comparisons.
- Some walk-in customer IDs are missing, limiting repeat-visit analysis.
- Discount amounts vary across treatment appointments; actual implementation
  consistency is unknown.
- Revenue is not profit; the cost and profit fields are estimates.
- The recorded periods are simulated and do not establish that a real
  experiment occurred.
- A simple appointment-level sample-size formula ignores clustering, skew,
  repeated customers, and the small number of outlets.

## 10. Assumptions

- `total_revenue` is the primary outcome field and cancelled/no-show rows with
  zero revenue stay in the denominator.
- The existing outlet assignment and period fields are accepted as the
  simulated design; they are not changed.
- `treatment_applied` is expected only for treatment outlets in the simulated
  experiment period.
- The sample-size example uses a 5% relative MDE and independent appointment
  assumptions solely to show a naive benchmark.
- Existing estimated cost fields are used only for the secondary estimated
  profit metric.

## 11. Recommended next steps

1. Before any real rollout, confirm the business-relevant MDE and standardize
   the discount amount, eligibility, timing, and compliance logging.
2. Decide whether the estimand is revenue per appointment or revenue per outlet,
   and predefine treatment exposure and appointment inclusion rules.
3. Assess whether 22 outlets are enough; consider adding outlets or extending
   the design only after a cluster-aware power assessment.
4. Predefine handling of cross-outlet customers, missing IDs, cancellations,
   holidays, and concurrent promotions.
5. Obtain approval for the design before any inferential A/B testing. No
   hypothesis test or causal analysis is part of this document.
