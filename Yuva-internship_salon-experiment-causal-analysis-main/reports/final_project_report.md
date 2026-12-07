# Salon Experiment & Causal Analysis

## 1. Title Page

**Final Project Report**  
**Project:** Salon Experiment & Causal Analysis  
**Project type:** Synthetic data science and causal-analysis practice  
**Analysis period:** 2025-01-01 to 2025-12-31  
**Status:** Steps 1–10 documentation  

> **Synthetic-data notice:** This project uses fictional, generated data.
> Outlets, customers, appointments, assignments, financial values, estimates,
> and findings do not describe an actual company or real business performance.

## 2. Executive Summary

This project demonstrates a full analytical workflow on simulated records for
a fictional salon and spa business. The dataset contains 300,000 appointments,
40,000 customer records, 22 outlets, 176 stylists, and 18 services. Eleven
outlets are assigned to a simulated discount treatment and eleven to control.
The pre-period is January–June 2025; the experiment period is July–December
2025.

The primary outcome is average total revenue per appointment. Cancelled and
no-show appointments remain in the denominator and have zero recorded
revenue. Treatment is assigned at the outlet level, so outlets—not 300,000
appointments or the number of customers—are the independent assignment units.

Key simulated findings:

- In the post period, appointment-weighted mean revenue was INR 2,473.75 for
  treatment and INR 2,662.83 for control, a difference of INR -189.07.
- The equal-outlet Difference-in-Differences estimate was INR -204.395 per
  appointment (95% CI INR -266.480 to INR -142.310; p=9.08448e-07).
- The pre-period trend comparison detected a treatment-minus-control slope
  difference of INR 24.08 per month (p=0.0189785). This weakens the
  parallel-trends assumption and substantially limits a causal interpretation.
- Customer-level CUPED used 1,837 eligible customers and reduced variance by
  0.0024%. The outlet-level sensitivity reduced outcome variance by 3.322%,
  but the treatment-effect standard error increased from INR 15.922 to
  INR 18.246.

These statistics summarize a simulation and do not establish that discounts
caused a change in real revenue or profit. They are not sufficient for a
real-world business decision.

## 3. Introduction

The project applies common data science methods to a fictional salon scenario.
It is organized as a phased workflow: environment setup, synthetic data
generation, cleaning, descriptive exploration, experiment design, A/B
testing, DiD, CUPED, and final documentation.

The purpose is to practice sound data handling and interpretation, especially
the distinction between the appointment rows observed and the outlet-level
unit that received treatment. Statistical significance in simulated data is
not the same as reliable evidence about a real business.

## 4. Problem Statement

A fictional salon group wants to understand how outlet performance and
customer activity vary, and how a promotional discount might relate to
revenue and estimated profit. The analysis question is whether simulated
treatment outlets show a different outcome pattern from simulated control
outlets after the treatment period begins.

The available data is generated, not observed. Therefore, the project can
demonstrate calculations and assumptions but cannot answer whether a real
discount strategy works.

## 5. Project Objectives

1. Establish a reproducible Python project environment.
2. Generate and validate a clearly labeled synthetic dataset.
3. Clean and validate records without silently discarding data.
4. Describe appointment, revenue, service, customer, and outlet patterns.
5. Specify an outlet-randomized experiment and its primary metric.
6. Compare treatment and control outcomes with A/B methods that respect the
   outlet assignment unit.
7. Estimate pre/post changes using DiD and inspect its parallel-trends
   assumption.
8. Demonstrate CUPED while distinguishing customer-level variance reduction
   from valid outlet-level inference.
9. Preserve uncertainty and limitations in the final documentation.

## 6. Business Scenario and Dataset Description

The fictional organization operates 22 salon outlets in Coimbatore. The
simulated records cover one calendar year and contain 150,000 appointments in
each six-month period.

| Entity or period | Description |
|---|---:|
| Appointment records | 300,000 |
| Customer dimension records | 40,000 |
| Outlets | 22 |
| Stylists | 176 |
| Services | 18 |
| Treatment outlets | 11 |
| Control outlets | 11 |
| Pre-period | 2025-01-01 to 2025-06-30 |
| Experiment period | 2025-07-01 to 2025-12-31 |

Treatment/control assignment is fixed by outlet. In the simulated experiment
period, treatment appointments carry discounts of 5%, 10%, or 15%; control
appointments have zero recorded discount. The differing treatment values mean
the simulated treatment is not one uniform discount version.

The primary metric is total revenue divided by the number of all appointment
records in the relevant outlet and period. Cancelled and no-show appointments
are included with zero revenue. Estimated profit is a separate outcome based
on simulated cost fields; it is not interchangeable with revenue.

The full field definitions and simulation assumptions are documented in
[synthetic_data_dictionary.md](./synthetic_data_dictionary.md).

## 7. Tools and Technologies Used

- Python 3.12.10
- pandas and NumPy for tabular data and numerical computation
- SciPy and statsmodels for statistical methods
- Matplotlib and Seaborn for charts
- Jupyter for notebooks
- scikit-learn, openpyxl, and pytest are included in the project environment
- CSV, Markdown, and plain-text reports for saved outputs

The presence of a library in the environment does not imply it was used for
every analysis. This project did not build a dashboard or deploy an
application.

## 8. Project Architecture and Folder Structure

```text
salon-experiment-analysis/
├── data/
│   ├── raw/                 # Synthetic source CSV files
│   └── processed/           # Cleaned CSV files
├── notebooks/               # Sequential analysis notebooks
├── src/                     # Generation, cleaning, analysis, validation
├── reports/                 # Phase reports and final documentation
├── outputs/
│   ├── eda/                 # EDA tables and charts
│   ├── ab_testing/          # A/B outputs
│   ├── did/                 # DiD outputs and tables
│   └── cuped/               # CUPED outputs and tables
├── tests/
├── requirements.txt
└── README.md
```

The generation script writes into `data/raw/`, and the cleaning script writes
into `data/processed/`. Analysis scripts read the cleaned data and write
summaries, charts, and reports to `outputs/` and `reports/`. Do not run
generation or cleaning scripts when the objective is only to review existing
results.

## 9. Synthetic Dataset Generation

The data generator creates 300,000 appointments and associated customer,
outlet, stylist, and service dimensions. It uses a fixed random seed of
20250308 for reproducibility. The generated periods, outlets, customer
attributes, service details, revenue, costs, and treatment assignment are
artificial.

The generator is part of the project history, but rerunning it is not required
to read this report and can overwrite the existing raw CSV files. The source
and validation artifacts are listed in
[Section 20](#20-references-to-project-files).

## 10. Data Cleaning and Preprocessing

Cleaning retained all 300,000 appointment rows and did not modify raw source
files. Processing included:

- Standardizing 22,682 service labels using explicit alias mappings while
  retaining original labels for audit.
- Reclassifying 2,680 status records using an explicit no-show marker.
- Flagging 9,613 records for review without silently dropping them.
- Retaining missing values when appropriate, including missing walk-in
  customer IDs.
- Finding no negative or missing total-revenue records in the validation
  checks.

The detailed decisions and validation results are in
[data_cleaning_report.md](./data_cleaning_report.md) and
[cleaned_data_validation_report.txt](./cleaned_data_validation_report.txt).
The final documentation validation also checks that the raw and cleaned CSV
hashes do not change while it runs.

## 11. Exploratory Data Analysis (EDA)

EDA is descriptive and does not by itself estimate treatment impact. The
cleaned data spans 2025-01-01 to 2025-12-31. It records 258,028 completed,
26,969 cancelled, and 15,003 no-show appointments. Total simulated revenue is
INR 786,874,130, estimated profit is INR 503,015,422.38, and the all-period
average revenue per appointment is INR 2,622.91.

The EDA group table combines both periods: control has 147,675 appointment
rows and mean revenue INR 2,667.29; treatment has 152,325 rows and mean
revenue INR 2,579.89. This is not the post-period A/B comparison. A reporting
inconsistency in the experiment-design document is explained in the Appendix.

Selected existing EDA charts:

![Monthly simulated revenue](../outputs/eda/charts/monthly_revenue.png)

![Outlet simulated revenue](../outputs/eda/charts/outlet_revenue.png)

![Revenue by service category](../outputs/eda/charts/service_category_revenue.png)

The EDA notebook is present, but its saved metadata showed 0 of 11 code cells
marked as executed at final-documentation inspection. The EDA report, script,
charts, and tables exist; this report does not imply the notebook's persisted
cell outputs are available.

## 12. Experiment Design

The design uses outlets as the assignment unit, with 11 simulated treatment
outlets and 11 simulated control outlets. The primary metric is average total
revenue per appointment, with zero-revenue cancelled and no-show records in
the denominator. Estimated profit, completion, cancellation, and no-show
rates are secondary outcomes.

The design report gives an illustrative independent-appointment sample-size
calculation. It explicitly warns that this is not a cluster-adjusted power
calculation: there are only 22 assignment units. The design also identifies
unequal outlet size, heterogeneous discount levels, missing customer IDs,
seasonality, customer movement, and potential spillovers as concerns.

The design document is a simulated design description; it does not prove a
real experiment was launched or that a real business implemented a discount.
See [experiment_design.md](./experiment_design.md).

## 13. A/B Testing Analysis

The post-period A/B comparison uses 150,000 appointments from 2025-07-01 to
2025-12-31. The appointment-weighted group means are:

| Group | Outlets | Appointments | Mean revenue per appointment | Mean estimated profit per appointment |
|---|---:|---:|---:|---:|
| Treatment | 11 | 76,114 | INR 2,473.754 | INR 1,580.400 |
| Control | 11 | 73,886 | INR 2,662.829 | INR 1,702.332 |
| Treatment minus control | — | — | INR -189.07 (reported) | INR -121.931 |

The source report rounds the displayed group means and reports the
appointment-weighted revenue difference as INR -189.07 (-7.10% of the control
mean). Estimated profit is reported separately.
An exploratory appointment-level Welch interval is INR -223.89 to INR -154.26
(p=1.87252e-26), but appointment rows are not independent randomized units.

The assignment-aware equal-outlet estimate is INR -190.275 (reported as
INR -190.28), with a Welch 95% CI of INR -224.56 to INR -155.99 and p=1.55288e-08.
An exact balanced-assignment randomization test reports p=2.83514e-06 over
705,432 possible 11-of-22 assignments. These inference results depend on the
simulated assignment mechanism and its assumptions; 22 outlets are still a
small number of clusters.

For estimated profit, the equal-outlet treatment-minus-control difference is
INR -122.769 per appointment (95% CI INR -144.110 to INR -101.428). Profit is
reported separately from revenue and is derived from simulated costs.

![A/B revenue comparison](../outputs/ab_testing/group_revenue_comparison.png)

![A/B revenue confidence intervals](../outputs/ab_testing/revenue_confidence_intervals.png)

## 14. Difference-in-Differences (DiD) Analysis

DiD compares the treatment group's pre/post change with the control group's
pre/post change. Each outlet is retained as an observation unit for each
period; the summary gives outlets equal weight.

| Outcome | Group | Pre-period mean | Post-period mean | Change |
|---|---|---:|---:|---:|
| Revenue per appointment | Treatment | INR 2,686.281 | INR 2,474.118 | INR -212.163 |
| Revenue per appointment | Control | INR 2,672.162 | INR 2,664.394 | INR -7.768 |
| Estimated profit per appointment | Treatment | INR 1,718.029 | INR 1,580.540 | INR -137.488 |
| Estimated profit per appointment | Control | INR 1,708.446 | INR 1,703.310 | INR -5.136 |
| Completed appointment rate | Treatment | 0.860 | 0.861 | 0.001 |
| Completed appointment rate | Control | 0.861 | 0.859 | -0.002 |

The DiD arithmetic is `(treatment post - treatment pre) - (control post -
control pre)`.

| Outcome | DiD estimate | 95% CI | p-value |
|---|---:|---:|---:|
| Revenue per appointment | INR -204.395 | INR -266.480 to INR -142.310 | 9.08448e-07 |
| Estimated profit per appointment | INR -132.352 | INR -171.670 to INR -93.034 | 6.53e-07 |
| Completed appointment rate | 0.003 | -0.006 to 0.012 | 0.51 |

The fixed-effects model includes outlet fixed effects, a post-period indicator,
and the treatment-by-post interaction. It has 44 outlet-period observations
from 22 outlet clusters. The reported CRV1 cluster-robust standard errors use
a finite-sample correction and t-based inference with 21 degrees of freedom.
Such corrections do not eliminate the limitations of having only 22 clusters.

The parallel-trends diagnostic uses January–June 2025 only. It reports a
treatment-minus-control monthly slope difference of INR 24.08 (95% CI INR 4.38
to INR 43.79; p=0.0189785). This statistically detectable pre-period
difference weakens the parallel-trends assumption. A pre-trend test cannot
prove the assumption, and the visual pattern cannot prove it either.

An appointment-weighted sensitivity gives a revenue DiD of INR -203.217,
compared with the equal-outlet estimate of INR -204.395. These are different
weighting targets, not a basis for silently choosing one.

![DiD parallel trends, pre-period only](../outputs/did/preperiod_parallel_trends.png)

![DiD revenue pre/post comparison](../outputs/did/revenue_pre_post_by_group.png)

## 15. CUPED Variance Reduction Analysis

CUPED means Controlled-experiment Using Pre-Experiment Data. It adjusts an
experiment-period outcome using a predictive pre-period covariate:

`Adjusted Outcome = Y - θ(X - mean(X))`

Here, `Y` is the experiment-period outcome, `X` is pre-period revenue, and
`θ = Covariance(Y, X) / Variance(X)`. If the baseline predicts the later
outcome, adjustment may reduce outcome variation. It does not automatically
remove bias or establish causality.

For customer-level analysis, the input is total revenue per identified
customer, not the primary appointment-level metric. There are 39,979 unique
nonmissing customer IDs; 37,852 appear in both periods, 1,032 only pre-period,
and 1,095 only experiment-period. There are 11,697 appointments without
customer IDs. CUPED includes 1,837 baseline customers with a consistent outlet
assignment; 37,832 customers have treatment assignment that changes across
visits, and 38,142 known IDs are excluded or flagged from customer-level CUPED.
It flags rather than forces customers with mixed treatment/control visits into
one group. The eligible baseline customers are not representative of all
appointments: missing-ID, post-only, and inconsistent-assignment records are
excluded from customer-level comparisons.

| Level | Theta | Original variance | Adjusted variance | Variance reduction |
|---|---:|---:|---:|---:|
| Customer, eligible baseline cohort | 0.004663 | INR² 34,837,113.32 | INR² 34,836,280.30 | 0.0024% |
| Outlet, revenue per appointment sensitivity | -0.563 | 10,810.104 | 10,450.996 | 3.322% |

The customer-level pre/post revenue correlation is 0.00489, explaining why
customer-level variance reduction is negligible. The customer-level
treatment-control difference changes from INR -788.42 to INR -789.87, but no
customer-level confidence interval or p-value is reported because customers
are not independently randomized.

For the outlet-level sensitivity, the unadjusted effect is INR -190.275
(SE INR 15.922; 95% CI INR -224.562 to INR -155.989); the adjusted effect is
INR -182.333 (SE INR 18.246; 95% CI INR -221.388 to INR -143.277). The
standard error increased despite lower across-outlet outcome variance. The
inference uses 22 assignment units and does not account for uncertainty in
the estimated theta in the reported Welch interval.

![CUPED variance comparison](../outputs/cuped/variance_comparison.png)

![Outlet unadjusted and CUPED effects](../outputs/cuped/outlet_effect_unadjusted_vs_cuped.png)

## 16. Overall Findings and Interpretation

- **Mean and standard deviation:** A mean is the arithmetic average. A
  standard deviation describes the spread of individual values around that
  average; neither alone describes the uncertainty in a treatment estimate.
- **Treatment and control:** Treatment outlets receive the simulated
  discount; control outlets do not. Assignment occurs at outlet level.
- **A/B testing:** The post-period comparison contrasts group outcomes.
  Appointment-weighted and equal-outlet results differ because larger outlets
  contribute more weight to the former.
- **DiD:** DiD subtracts the control-group change from the treatment-group
  change. Its causal interpretation relies on parallel untreated trends and
  other assumptions, which cannot be verified from these data.
- **Confidence interval and p-value:** A confidence interval expresses
  uncertainty under a model and its assumptions. A p-value measures how
  incompatible the observed statistic is with a specified null model; it does
  not measure the probability that a result is true or causal.
- **Parallel trends:** The pre-period test found evidence of different linear
  slopes (p=0.0189785), which is a warning. A non-significant test would not
  prove parallel trends either.
- **CUPED and theta:** Theta controls how strongly the pre-period measure
  adjusts the later outcome. Customer-level theta is small and the resulting
  variance reduction is negligible. Outlet-level variance falls, but the
  standard error of the adjusted contrast rises.
- **Profit:** Estimated profit follows a different pattern and definition from
  revenue. It uses simulated costs and must not be described as actual
  accounting profit.

The A/B, DiD, and CUPED results are internally useful demonstrations of
different estimands and assumptions. They do not prove a real-world
promotional effect, and statistical significance in generated data does not
establish business importance.

## 17. Limitations and Risks

1. **Synthetic evidence:** All data and findings are simulated, and the
   generator does not model a validated real-world demand response.
2. **Few assignment units:** Only 22 outlets (11 per group) receive
   assignment. Appointment count does not increase the number of randomized
   units; small-cluster inference remains uncertain.
3. **DiD assumptions:** The pre-period slope difference is detectable, which
   weakens parallel-trends plausibility. Treatment and post period also align
   with different calendar halves.
4. **Unequal sizes and estimands:** Outlets vary in volume. Equal-outlet and
   appointment-weighted estimates answer different questions.
5. **Heterogeneous treatment:** Treatment discounts range from 5% to 15%.
6. **Customer identity and movement:** There are missing customer IDs and
   many identified customers appear at multiple outlets. The data cannot
   establish real customer movement or quantify actual spillover.
7. **Selection in CUPED:** Customer CUPED conditions on pre-period attendance,
   excludes post-only and mixed-assignment customers from group comparisons,
   and does not cover every appointment.
8. **Potential interference:** Cross-outlet customers or shared marketing
   could expose control outlets to treatment-related effects.
9. **Estimated profit:** Cost and profit values are simulated estimates, not
   audited financial records.
10. **Notebook persistence:** The EDA notebook's persisted code cells were
    not marked as executed at inspection; its saved report and output files
    are available independently.

## 18. Recommendations

These recommendations concern the design of a future real evaluation, not an
operational decision based on the simulation:

1. Do not use these simulated estimates to launch, expand, or stop a real
   promotion.
2. For a real trial, define one treatment version, eligibility, timing,
   compliance, and the primary outcome denominator before launch.
3. Use an outlet-aware design and inference plan; determine whether 22 outlets
   are adequate using defensible cluster-level information and a
   business-approved minimum effect.
4. Collect concurrent pre- and post-period data where feasible, and define
   how to assess trends without treating a pre-trend test as proof.
5. Improve customer identity coverage and specify how cross-outlet visits and
   privacy are handled.
6. Predefine whether the business target is average revenue per appointment
   or average outlet performance, and keep revenue distinct from profit.
7. Reconcile the experiment-design report's mislabeled pooled group metrics
   before reusing that source document.

## 19. Conclusion

The project demonstrates a reproducible, phased data science workflow and
shows why the unit of assignment, denominator, weighting, clustering,
parallel-trends assumption, and analysis population matter. The simulated
post-period A/B difference and DiD estimate are negative for treatment versus
control, but the DiD pre-trend warning and other limitations prevent a strong
causal interpretation. CUPED offers negligible customer-level variance
reduction and does not improve the outlet-level standard error.

No finding in this report is evidence about an actual salon. A real decision
would require real data, a well-specified prospective design, and
appropriately powered outlet-level inference.

## 20. References to Project Files

### Phase reports and validation

- [Synthetic data dictionary](./synthetic_data_dictionary.md)
- [Dataset validation report](./dataset_validation_report.txt)
- [Data cleaning report](./data_cleaning_report.md)
- [Cleaned data validation report](./cleaned_data_validation_report.txt)
- [EDA summary](./eda_summary.md)
- [Experiment design](./experiment_design.md)
- [Experiment design validation](./experiment_design_validation.txt)
- [A/B testing results](./ab_testing_results.md)
- [A/B testing validation](./ab_testing_validation.txt)
- [DiD analysis report](./did_analysis_report.md)
- [DiD validation report](./did_validation_report.txt)
- [CUPED analysis report](./cuped_analysis_report.md)
- [CUPED validation report](./cuped_validation_report.txt)
- [Project execution guide](./project_execution_guide.md)
- [Final documentation validation](./final_documentation_validation.txt)

### Notebooks and implementation

- [EDA notebook](../notebooks/01_exploratory_data_analysis.ipynb)
- [A/B testing notebook](../notebooks/02_ab_testing.ipynb)
- [DiD notebook](../notebooks/03_difference_in_differences.ipynb)
- [CUPED notebook](../notebooks/04_cuped_analysis.ipynb)
- [Source scripts](../src)
- [Environment requirements](../requirements.txt)
- [Project README](../README.md)

### Existing outputs

Charts embedded above are existing project outputs; no charts or analysis
results were regenerated for this report. Summary tables and additional
figures are available in:

- [EDA outputs](../outputs/eda)
- [A/B testing outputs](../outputs/ab_testing)
- [DiD outputs and tables](../outputs/did)
- [CUPED outputs and tables](../outputs/cuped)

## 21. Appendix

### A. Statistical terms in plain language

- **Average revenue per appointment:** Total recorded revenue divided by all
  appointments in the relevant group and period, including zero-revenue
  cancelled and no-show appointments.
- **A/B difference:** Treatment mean minus control mean. Its value depends on
  whether appointments or outlets receive equal weight.
- **DiD:** The treatment pre/post change minus the control pre/post change.
- **Parallel trends:** Without treatment, the groups would have followed
  similar outcome trends over time. It is an assumption, not a fact proven by
  a plot or a p-value.
- **CUPED:** A pre-period covariate adjustment that can reduce outcome
  variation when baseline and later outcomes are predictive of one another.
- **Theta:** The covariance of the later outcome and baseline covariate
  divided by the baseline variance; it scales the adjustment.
- **Variance reduction:** The relative decrease in outcome variance after
  adjustment. It is not necessarily a decrease in the standard error of the
  treatment contrast.
- **Clustering:** Appointments and customers associated with the same outlet
  share the outlet's treatment assignment. They should not be counted as
  independent randomized units.

### B. Source-report metric discrepancy

The EDA treatment/control table summarizes all 300,000 appointments:
control has 147,675 appointments and a mean of INR 2,667.29; treatment has
152,325 and a mean of INR 2,579.89. The experiment-design report labels
those same figures as experiment-period results, despite listing
post-period appointment counts of 73,886 and 76,114. The A/B report's
post-period-only figures are INR 2,662.829 for control and INR 2,473.754
for treatment. This final report uses the period-specific A/B and DiD source
results for post-period comparisons and preserves this discrepancy rather
than silently reconciling or editing the earlier reports.

### C. Files and execution caveats

- The final documentation validation checks required files, section headings,
  linked charts, key synthetic-data statements, and raw/cleaned CSV hashes.
- PDF export was not produced. The existing environment has `nbconvert`, but
  no detected Playwright, WeasyPrint, ReportLab, Pandoc, or TeX PDF engine;
  no package was installed solely to create a PDF.
- This documentation step did not regenerate data, modify raw or cleaned
  datasets, or perform new statistical analysis.

