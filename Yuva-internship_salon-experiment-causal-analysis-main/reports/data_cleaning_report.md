# Data Cleaning and Preprocessing Report

> All source records are SYNTHETIC / SIMULATED. Raw files were read only; they were not modified or overwritten.

## 1. Raw dataset overview

### `salon_appointments_synthetic.csv`

- Raw dimensions: **300,000 rows × 35 columns**
- Duplicate full rows: **0**
- Duplicate ID values: **0**

| Column | Raw CSV type | Missing |
|---|---|---:|
| `appointment_id` | `str` | 0 |
| `appointment_date` | `str` | 0 |
| `appointment_time` | `str` | 615 |
| `appointment_status` | `str` | 0 |
| `booking_channel` | `str` | 0 |
| `is_walkin` | `bool` | 0 |
| `cancellation_reason` | `str` | 258,028 |
| `customer_id` | `str` | 11,697 |
| `customer_age` | `float64` | 5,963 |
| `customer_gender` | `str` | 3,304 |
| `customer_city` | `str` | 4,493 |
| `customer_segment` | `str` | 3,047 |
| `customer_previous_visits` | `float64` | 6,116 |
| `service_id` | `str` | 0 |
| `service_name` | `str` | 0 |
| `service_category` | `str` | 0 |
| `service_duration_minutes` | `int64` | 0 |
| `service_price` | `float64` | 0 |
| `stylist_id` | `str` | 0 |
| `stylist_experience_years` | `float64` | 1,519 |
| `outlet_id` | `str` | 0 |
| `outlet_name` | `str` | 0 |
| `outlet_location` | `str` | 883 |
| `product_sold` | `str` | 242,978 |
| `product_revenue` | `float64` | 0 |
| `service_revenue` | `float64` | 0 |
| `total_revenue` | `float64` | 0 |
| `estimated_service_cost` | `float64` | 0 |
| `estimated_product_cost` | `float64` | 0 |
| `estimated_profit` | `float64` | 0 |
| `experiment_group` | `str` | 0 |
| `treatment_applied` | `bool` | 0 |
| `discount_percentage` | `float64` | 0 |
| `pre_experiment_revenue` | `float64` | 150,000 |
| `experiment_period` | `str` | 0 |

Unique values in important categorical columns:
- `appointment_status` (3): cancelled, completed, no_show
- `booking_channel` (4): App, Phone, Walk-in, Website
- `is_walkin` (2): False, True
- `service_name` (26): Bridal - Consultation, Bridal - Make Up, Bridal - Makeup, Bridal - Package, Bridal Makeup, Deep Conditioning Hair Spa, Facial - Classic, Facial - Hydrating, Facial - Premium, Global Hair Color, Hair Coloring - Global, Hair Coloring - Highlights, Hair Coloring - Root Touch-up, Hair Colouring - Global, Hair Cut - Classic, Hair Spa - Deep Condition, Hair Spa - Deep Conditioning, Hair Spa - Express, Hair Spa - Scalp Therapy, Haircut - Classic, Haircut - Kids, Haircut - Styling, Haircut Classic, Skin Care - Cleanup, Skin Care - Consultation, Skin Care - Detan
- `service_category` (6): Bridal, Facial, Hair Coloring, Hair Spa, Haircut, Skin Care
- `experiment_group` (2): control, treatment
- `experiment_period` (2): experiment, pre_experiment
- `cancellation_reason` (6): <missing>, Customer schedule, No-show, No-show (misrecorded as cancelled), Other, Service unavailable
- `outlet_id` (22): OUT01, OUT02, OUT03, OUT04, OUT05, OUT06, OUT07, OUT08, OUT09, OUT10, OUT11, OUT12, OUT13, OUT14, OUT15, OUT16, OUT17, OUT18, OUT19, OUT20, OUT21, OUT22

### `salon_customers_synthetic.csv`

- Raw dimensions: **40,000 rows × 6 columns**
- Duplicate full rows: **0**
- Duplicate ID values: **0**

| Column | Raw CSV type | Missing |
|---|---|---:|
| `customer_id` | `str` | 0 |
| `customer_age` | `float64` | 789 |
| `customer_gender` | `str` | 432 |
| `customer_city` | `str` | 603 |
| `customer_segment` | `str` | 398 |
| `customer_previous_visits` | `float64` | 804 |

Unique values in important categorical columns:
- `customer_gender` (5): <missing>, Female, Male, Non-binary, Prefer not to say
- `customer_city` (6): <missing>, Coimbatore, Mettupalayam, Other, Pollachi, Tiruppur
- `customer_segment` (4): <missing>, Loyal, New, Regular

### `salon_outlets_synthetic.csv`

- Raw dimensions: **22 rows × 4 columns**
- Duplicate full rows: **0**
- Duplicate ID values: **0**

| Column | Raw CSV type | Missing |
|---|---|---:|
| `outlet_id` | `str` | 0 |
| `outlet_name` | `str` | 0 |
| `outlet_location` | `str` | 0 |
| `experiment_group` | `str` | 0 |

Unique values in important categorical columns:
- `outlet_location` (22): Ganapathy, Gandhipuram, Hope College, Kalapatti, Koundampalayam, Kovaipudur, Kuniyamuthur, Peelamedu, Perur, Podanur, RS Puram, Race Course, Ramanathapuram, Saibaba Colony, Saravanampatti, Singanallur, Sitra, Sulur, Thudiyalur, Town Hall, Ukkadam, Vadavalli
- `experiment_group` (2): control, treatment

### `salon_stylists_synthetic.csv`

- Raw dimensions: **176 rows × 3 columns**
- Duplicate full rows: **0**
- Duplicate ID values: **0**

| Column | Raw CSV type | Missing |
|---|---|---:|
| `stylist_id` | `str` | 0 |
| `outlet_id` | `str` | 0 |
| `stylist_experience_years` | `int64` | 0 |

Unique values in important categorical columns:
- `outlet_id` (22): OUT01, OUT02, OUT03, OUT04, OUT05, OUT06, OUT07, OUT08, OUT09, OUT10, OUT11, OUT12, OUT13, OUT14, OUT15, OUT16, OUT17, OUT18, OUT19, OUT20, OUT21, OUT22

### `salon_services_synthetic.csv`

- Raw dimensions: **18 rows × 5 columns**
- Duplicate full rows: **0**
- Duplicate ID values: **0**

| Column | Raw CSV type | Missing |
|---|---|---:|
| `service_id` | `str` | 0 |
| `service_name` | `str` | 0 |
| `service_category` | `str` | 0 |
| `service_duration_minutes` | `int64` | 0 |
| `service_price` | `int64` | 0 |

Unique values in important categorical columns:
- `service_name` (18): Bridal - Consultation, Bridal - Makeup, Bridal - Package, Facial - Classic, Facial - Hydrating, Facial - Premium, Hair Coloring - Global, Hair Coloring - Highlights, Hair Coloring - Root Touch-up, Hair Spa - Deep Conditioning, Hair Spa - Express, Hair Spa - Scalp Therapy, Haircut - Classic, Haircut - Kids, Haircut - Styling, Skin Care - Cleanup, Skin Care - Consultation, Skin Care - Detan
- `service_category` (6): Bridal, Facial, Hair Coloring, Hair Spa, Haircut, Skin Care

## 2. Missing values

Total missing cells across the five raw datasets: **691,669**.
The raw missing-value counts above list every column. Missing fields are not imputed: missing walk-in customer IDs remain missing, and missing demographics, appointment time, location, stylist experience, and non-applicable cancellation/product fields are preserved. No customer information is invented. Missing appointment times and unresolved non-walk-in customer IDs are flagged for review.

The cleaned appointment CSV adds audit columns; its missing values are reported in the final cleaned dimensions section. Existing missingness is otherwise retained.

## 3. Duplicate records

- Raw appointment duplicate IDs: **0**.
- Raw exact duplicate appointment rows: **0**.
- No rows are removed automatically. Any duplicate IDs/full rows are retained and flagged for review; the current raw data contains none.
- Dimension duplicates are shown in the raw overview. No dimension rows are removed.

## 4. Service-name standardization

`service_name_original` preserves the raw label. Only these explicitly equivalent aliases are normalized; all other unknown labels are retained and flagged. `service_id` remains the stable join key.

| Original alias | Standard service name | Occurrences |
|---|---|---:|
| `Hair Cut - Classic` | `Haircut - Classic` | 2,883 |
| `Haircut Classic` | `Haircut - Classic` | 2,831 |
| `Hair Spa - Deep Condition` | `Hair Spa - Deep Conditioning` | 2,850 |
| `Deep Conditioning Hair Spa` | `Hair Spa - Deep Conditioning` | 2,797 |
| `Bridal Makeup` | `Bridal - Makeup` | 2,879 |
| `Bridal - Make Up` | `Bridal - Makeup` | 2,893 |
| `Hair Colouring - Global` | `Hair Coloring - Global` | 2,828 |
| `Global Hair Color` | `Hair Coloring - Global` | 2,721 |

Unique raw service labels observed: 26. Distinct service IDs/categories are not merged.

## 5. Appointment-status review

- Raw status values: cancelled, completed, no_show.
- **No-show (misrecorded as cancelled)** is an explicit supporting column value in this simulated dataset. Rows with that exact cancellation reason and raw status `cancelled` are reclassified to `no_show`.
- `appointment_status_original` retains the source label and `appointment_status_corrected` records whether the rule changed it.
- Other cancelled records remain cancelled. A cancelled row with a missing or `Other` reason is preserved and gets `appointment_status_review_flag=true`; no status is inferred from incomplete evidence.
- Raw status counts: cancelled=29,649; completed=258,028; no_show=12,323

## 6. Revenue validation findings

The script checks missing and negative financial values and compares `total_revenue` with service plus product revenue, and `estimated_profit` with total revenue less the two estimated costs. Financial values are not silently changed. Any detected issue is retained, flagged in `revenue_validation_flag` and `record_review_reasons`, and summarized below.

## 7. Cleaning decisions and reasons

- Appointment dates are parsed as dates and written as ISO `YYYY-MM-DD`; unparseable dates stop the script rather than being silently nulled.
- Appointment times are validated as 24-hour `HH:MM`. Missing or malformed times remain unchanged and are flagged.
- Numeric financial and dimension fields are parsed strictly; invalid numeric text raises an error instead of being silently coerced.
- IDs are read as strings and checked against the generated ID formats. They are not rewritten.
- The only status correction uses the explicit no-show marker. The only service-label changes use the documented exact alias map.
- Cleaned dimension files preserve all rows and values; identifiers and numeric columns are kept as appropriate types.

## 8. Records removed

**0 records removed.** Duplicate records, if present in another input, are retained and flagged rather than automatically deleted.

## 9. Records flagged for manual review

A record is flagged for a missing/invalid appointment time, a missing customer ID on a non-walk-in, an ambiguous cancellation reason, an unknown service label, invalid/duplicate IDs or full rows, or a financial validation issue. Missing walk-in customer IDs are allowed and not flagged for that reason. See `record_review_reasons` in the cleaned appointment file.

## 10. Final cleaned dataset dimensions and missing values

| Cleaned file | Rows | Columns |
|---|---:|---:|
| `salon_appointments_cleaned.csv` | 300,000 | 42 |

Missing values in `salon_appointments_cleaned.csv`:
- `appointment_id`: 0
- `appointment_date`: 0
- `appointment_time`: 615
- `appointment_status`: 0
- `booking_channel`: 0
- `is_walkin`: 0
- `cancellation_reason`: 258,028
- `customer_id`: 11,697
- `customer_age`: 5,963
- `customer_gender`: 3,304
- `customer_city`: 4,493
- `customer_segment`: 3,047
- `customer_previous_visits`: 6,116
- `service_id`: 0
- `service_name`: 0
- `service_category`: 0
- `service_duration_minutes`: 0
- `service_price`: 0
- `stylist_id`: 0
- `stylist_experience_years`: 1,519
- `outlet_id`: 0
- `outlet_name`: 0
- `outlet_location`: 883
- `product_sold`: 242,978
- `product_revenue`: 0
- `service_revenue`: 0
- `total_revenue`: 0
- `estimated_service_cost`: 0
- `estimated_product_cost`: 0
- `estimated_profit`: 0
- `experiment_group`: 0
- `treatment_applied`: 0
- `discount_percentage`: 0
- `pre_experiment_revenue`: 150,000
- `experiment_period`: 0
- `appointment_status_original`: 0
- `service_name_original`: 0
- `appointment_status_corrected`: 0
- `appointment_status_review_flag`: 0
- `revenue_validation_flag`: 0
- `record_review_flag`: 0
- `record_review_reasons`: 0

| `salon_customers_cleaned.csv` | 40,000 | 6 |

Missing values in `salon_customers_cleaned.csv`:
- `customer_id`: 0
- `customer_age`: 789
- `customer_gender`: 432
- `customer_city`: 603
- `customer_segment`: 398
- `customer_previous_visits`: 804

| `salon_outlets_cleaned.csv` | 22 | 4 |

Missing values in `salon_outlets_cleaned.csv`:
- `outlet_id`: 0
- `outlet_name`: 0
- `outlet_location`: 0
- `experiment_group`: 0

| `salon_stylists_cleaned.csv` | 176 | 3 |

Missing values in `salon_stylists_cleaned.csv`:
- `stylist_id`: 0
- `outlet_id`: 0
- `stylist_experience_years`: 0

| `salon_services_cleaned.csv` | 18 | 5 |

Missing values in `salon_services_cleaned.csv`:
- `service_id`: 0
- `service_name`: 0
- `service_category`: 0
- `service_duration_minutes`: 0
- `service_price`: 0

## 11. Remaining data-quality limitations

- Appointment rows retained: **300,000 raw → 300,000 cleaned**.
- Service labels standardized: **22,682**.
- Explicitly marked no-shows reclassified: **2,680**.
- Cleaned status counts: cancelled=26,969; completed=258,028; no_show=15,003
- Appointment rows flagged for review: **9,613**.
- Total missing cells across the five cleaned datasets: **691,669**.
- Missing appointment times: **615**; invalid nonmissing times: **0**.
- Non-walk-in records missing customer IDs: **0**.
- Rows with missing financial fields: **0**; rows with negative financial values: **0**; rows with calculation inconsistencies: **0**.
- Some customer attributes, appointment times, stylist experience, and outlet locations remain missing. The data is simulated; corrected labels and financial estimates do not establish real business facts.

No EDA, A/B testing, Difference-in-Differences, CUPED, machine learning, or dashboard work is performed in this step.
