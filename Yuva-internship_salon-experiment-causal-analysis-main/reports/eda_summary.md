# Exploratory Data Analysis - Salon Experiment & Causal Analysis

> **SYNTHETIC / SIMULATED DATA ONLY.** The findings below describe generated records, not actual salon performance or customers.

## Scope

This step is descriptive EDA only. It does not test statistical significance, estimate a treatment effect, or perform A/B testing, Difference-in-Differences, CUPED, machine learning, or dashboard work.

## Dataset overview

| dataset | rows | columns | missing_cells | date_min | date_max |
| --- | --- | --- | --- | --- | --- |
| salon_appointments_cleaned.csv | 300,000 | 42 | 688,643 | 2025-01-01 | 2025-12-31 |
| salon_customers_cleaned.csv | 40,000 | 6 | 3,026 |  |  |
| salon_outlets_cleaned.csv | 22 | 4 | 0 |  |  |
| salon_stylists_cleaned.csv | 176 | 3 | 0 |  |  |
| salon_services_cleaned.csv | 18 | 5 | 0 |  |  |

- Appointment date range: **2025-01-01 to 2025-12-31**.
- Outlets: **22**; customers: **40,000**; stylists: **176**; services: **18**.
- Missing cells across cleaned CSVs: **691,669**.

## Appointment patterns

- Synthetic status counts: **258,028 completed**, **26,969 cancelled**, **15,003 no-show**.
- Walk-in appointments: **84,024**; booked appointments: **215,976**.
- Monthly and daily counts are available in the linked tables and charts; daily variation is descriptive and is not interpreted as causal.

## Revenue and estimated profit

| metric | value |
| --- | --- |
| Service revenue (INR) | 751,631,280.00 |
| Product revenue (INR) | 35,242,850.00 |
| Total revenue (INR) | 786,874,130.00 |
| Estimated profit (INR) | 503,015,422.38 |
| Average total revenue per appointment (INR) | 2,622.91 |

- Highest total-revenue outlet in this simulation: **Coimbatore Salon Studio 15** (INR 51,110,800).
- Highest-revenue category: **Bridal** (INR 355,741,245).
- Revenue and estimated profit are reported separately; estimated profit is not presented as revenue.

Charts: `monthly_revenue.png`, `outlet_revenue.png`, `service_category_revenue.png`, and `revenue_distribution.png`.

## Customer and service insights

- The segment with the largest simulated average revenue per completed appointment is **Loyal** (INR 3,074).
- Repeat patterns count completed appointments only for nonmissing customer IDs. Missing IDs are not treated as customer identities; the patterns are limited to this simulated appointment period.
- Most popular service by completed appointment count: **Bridal - Package** (14,564 completed appointments).
- Service-level popularity and revenue are descriptive, based on the cleaned service labels and their stable service IDs.

## Outlet comparisons

Outlets differ in appointment volume, cancellation/no-show rates, revenue, and estimated profit in the generated data. These are descriptive differences only; they are not attributed to an outlet strategy or treated as causal.

| outlet_name | appointment_count | completed_appointments | cancellation_rate | no_show_rate | total_revenue | estimated_profit | average_revenue_per_appointment |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Coimbatore Salon Studio 15 | 19,330 | 16,662 | 0.09 | 0.05 | 51,110,800.00 | 32,641,743.79 | 2,644.12 |
| Coimbatore Salon Studio 18 | 17,354 | 14,886 | 0.09 | 0.05 | 46,328,450.00 | 29,614,512.83 | 2,669.61 |
| Coimbatore Salon Studio 01 | 17,426 | 14,950 | 0.09 | 0.05 | 44,790,700.00 | 28,669,526.19 | 2,570.34 |
| Coimbatore Salon Studio 10 | 15,587 | 13,418 | 0.09 | 0.05 | 40,373,310.00 | 25,763,479.34 | 2,590.19 |
| Coimbatore Salon Studio 21 | 15,268 | 13,149 | 0.09 | 0.05 | 39,298,400.00 | 25,138,680.77 | 2,573.91 |
| Coimbatore Salon Studio 08 | 14,963 | 12,911 | 0.09 | 0.05 | 38,496,965.00 | 24,611,156.39 | 2,572.81 |
| Coimbatore Salon Studio 17 | 14,357 | 12,336 | 0.09 | 0.05 | 38,019,950.00 | 24,325,967.17 | 2,648.18 |
| Coimbatore Salon Studio 03 | 13,925 | 11,955 | 0.09 | 0.05 | 36,987,400.00 | 23,684,282.40 | 2,656.19 |
| Coimbatore Salon Studio 19 | 14,034 | 12,067 | 0.09 | 0.05 | 36,251,885.00 | 23,172,481.87 | 2,583.15 |
| Coimbatore Salon Studio 05 | 13,402 | 11,525 | 0.09 | 0.05 | 35,248,635.00 | 22,503,112.93 | 2,630.10 |
| Coimbatore Salon Studio 06 | 12,958 | 11,161 | 0.09 | 0.05 | 34,955,700.00 | 22,362,009.41 | 2,697.62 |
| Coimbatore Salon Studio 12 | 13,053 | 11,289 | 0.09 | 0.05 | 34,649,300.00 | 22,130,774.46 | 2,654.51 |
| Coimbatore Salon Studio 13 | 12,864 | 11,104 | 0.09 | 0.05 | 33,546,995.00 | 21,453,231.06 | 2,607.82 |
| Coimbatore Salon Studio 16 | 12,427 | 10,657 | 0.10 | 0.05 | 33,278,650.00 | 21,244,104.58 | 2,677.93 |
| Coimbatore Salon Studio 20 | 13,079 | 11,205 | 0.09 | 0.05 | 33,255,205.00 | 21,259,214.54 | 2,542.64 |
| Coimbatore Salon Studio 14 | 12,346 | 10,618 | 0.09 | 0.05 | 33,167,150.00 | 21,214,304.94 | 2,686.47 |
| Coimbatore Salon Studio 02 | 13,064 | 11,225 | 0.09 | 0.05 | 32,939,792.50 | 21,041,792.97 | 2,521.42 |
| Coimbatore Salon Studio 09 | 11,920 | 10,293 | 0.09 | 0.05 | 31,953,100.00 | 20,438,207.98 | 2,680.63 |
| Coimbatore Salon Studio 11 | 12,199 | 10,496 | 0.09 | 0.05 | 31,815,027.50 | 20,319,039.57 | 2,608.00 |
| Coimbatore Salon Studio 22 | 11,205 | 9,588 | 0.09 | 0.05 | 30,178,250.00 | 19,304,997.41 | 2,693.28 |
| Coimbatore Salon Studio 07 | 10,439 | 8,988 | 0.09 | 0.05 | 26,965,365.00 | 17,264,976.93 | 2,583.14 |
| Coimbatore Salon Studio 04 | 8,800 | 7,545 | 0.09 | 0.05 | 23,263,100.00 | 14,857,824.87 | 2,643.53 |

## Treatment and control: descriptive comparison only

Outlet group summaries below are unadjusted descriptive totals/averages. They do not estimate a discount effect and do not establish that treatment caused any difference.

| experiment_group | outlet_count | appointment_count | completed_appointments | cancelled_appointments | no_show_appointments | total_revenue | estimated_profit | average_revenue_per_appointment | identified_customer_appointments | unique_identified_customers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 11 | 147,675 | 126,990 | 13,286 | 7,399 | 393,891,850.00 | 251,818,729.84 | 2,667.29 | 141,865 | 38,859 |
| treatment | 11 | 152,325 | 131,038 | 13,683 | 7,604 | 392,982,280.00 | 251,196,692.54 | 2,579.89 | 146,438 | 38,952 |

Appointment status by group is available in `experiment_group_status_distribution.csv`.

## Data quality review

| quality_check | count |
| --- | --- |
| Missing cells across all cleaned datasets | 691,669 |
| Appointment records flagged for review | 9,613 |
| Records flagged for revenue validation | 0 |
| Revenue records with negative total revenue | 0 |
| Revenue records with missing total revenue | 0 |
| Days outside the 1.5 IQR appointment-count fence | 0 |
| Unexpected category values | 0 |

- Review flags and IQR fences are diagnostics; no flagged records or unusual values were dropped or winsorized.
- Missing customer IDs for walk-ins remain unlinked. Other remaining missing fields include non-applicable fields and intentionally absent customer/outlet/stylist attributes.
- Revenue validation flags come from the cleaning step; inspect the related cleaning report for their definitions.

## Important charts

- `../outputs/eda/charts/appointment_status.png`
- `../outputs/eda/charts/walkin_vs_booked.png`
- `../outputs/eda/charts/booking_channels.png`
- `../outputs/eda/charts/monthly_appointments.png`
- `../outputs/eda/charts/daily_appointments.png`
- `../outputs/eda/charts/monthly_revenue.png`
- `../outputs/eda/charts/outlet_revenue.png`
- `../outputs/eda/charts/service_category_revenue.png`
- `../outputs/eda/charts/revenue_distribution.png`
- `../outputs/eda/charts/customer_age_distribution.png`
- `../outputs/eda/charts/customer_segment_distribution.png`
- `../outputs/eda/charts/customer_previous_visits.png`
- `../outputs/eda/charts/revenue_by_customer_segment.png`
- `../outputs/eda/charts/average_revenue_by_customer_segment.png`
- `../outputs/eda/charts/identified_repeat_customer_patterns.png`
- `../outputs/eda/charts/most_popular_services.png`
- `../outputs/eda/charts/least_popular_services.png`
- `../outputs/eda/charts/revenue_by_service.png`
- `../outputs/eda/charts/service_category_distribution.png`
- `../outputs/eda/charts/outlet_appointment_counts.png`
- `../outputs/eda/charts/outlet_cancellation_rate.png`
- `../outputs/eda/charts/outlet_no_show_rate.png`
- `../outputs/eda/charts/outlet_estimated_profit.png`
- `../outputs/eda/charts/experiment_group_average_revenue.png`
- `../outputs/eda/charts/experiment_group_status_mix.png`

## Limitations

- All records, locations/labels, counts, prices, revenue, and estimated costs are simulated. They are not observed business data.
- Revenue reflects the generator's chosen pricing and discount assumptions; the simulation does not model an assumed demand response.
- The 22 outlets are simulated and the outlet-level values should not be used to make operational decisions.
- Missing customer IDs prevent linking some walk-in appointments; repeat patterns only cover identified synthetic IDs.
- Group comparisons are descriptive only. No causal inference or significance testing has been performed.

