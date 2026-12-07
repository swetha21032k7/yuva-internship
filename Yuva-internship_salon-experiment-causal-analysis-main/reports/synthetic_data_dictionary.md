# Synthetic Data Dictionary

> **SYNTHETIC / SIMULATED DATA ONLY.** These files contain fictional generated
> records. They do not describe an actual company, outlet, customer, appointment,
> or observed business result. No personal contact details or street addresses
> are generated.

## Files and date ranges

| File | Grain | Description |
|---|---|---|
| `data/raw/salon_appointments_synthetic.csv` | One row per appointment | 300,000 simulated appointments, exactly half in each six-month period |
| `data/raw/salon_customers_synthetic.csv` | One row per synthetic customer | 40,000 generated customer keys and simulated attributes |
| `data/raw/salon_outlets_synthetic.csv` | One row per outlet | 22 fictional Coimbatore salon outlets and fixed experiment assignments |
| `data/raw/salon_stylists_synthetic.csv` | One row per stylist | Eight synthetic stylists per outlet (176 total) |
| `data/raw/salon_services_synthetic.csv` | One row per service | 18 canonical service offerings |

- Pre-experiment period: **2025-01-01 through 2025-06-30** (inclusive).
- Experiment period: **2025-07-01 through 2025-12-31** (inclusive).
- Appointment dates are drawn with slightly higher simulated weekend frequency.
- The fixed random seed is `20250308`. Run `python src\generate_synthetic_data.py`
  from the project directory to regenerate the five CSVs.
- Run `python src\validate_synthetic_data.py` to check the files and write
  `reports/dataset_validation_report.txt`.

## Appointment dataset

CSV strings are generally read as `object`/string; numeric columns are inferred
as integers or floating point. Columns with missing integer values may be
inferred as `float64` by pandas. `is_walkin` and `treatment_applied` are Boolean
values.

| Column | Type | Meaning |
|---|---|---|
| `appointment_id` | string | Unique synthetic appointment key. |
| `appointment_date` | date string (`YYYY-MM-DD`) | Simulated appointment date. |
| `appointment_time` | time string (`HH:MM`) | Simulated local appointment time; a small fraction is missing. |
| `appointment_status` | string | `completed`, `cancelled`, or `no_show`. Some true simulated no-shows are intentionally recorded as cancelled. |
| `booking_channel` | string | `Walk-in`, `Website`, `Phone`, or `App`. |
| `is_walkin` | Boolean | Whether the booking channel is Walk-in. |
| `cancellation_reason` | nullable string | Simulated reason for a cancelled/no-show appointment; otherwise blank. A special label makes intentionally misrecorded no-shows traceable. |
| `customer_id` | nullable string | Synthetic customer key; some walk-ins are deliberately unlinked. |
| `customer_age` | nullable integer | Simulated age in years; missing values are intentional. |
| `customer_gender` | nullable string | Simulated category; missing values are intentional. |
| `customer_city` | nullable string | Simulated city category; missing values are intentional. |
| `customer_segment` | nullable string | Simulated `New`, `Regular`, or `Loyal` segment; missing values are intentional. |
| `customer_previous_visits` | nullable integer | Simulated visit count for the synthetic customer. |
| `service_id` | string | Key to the canonical service dimension. |
| `service_name` | string | Service label; aliases and spelling variants are intentionally inconsistent across some outlet/service combinations. Use `service_id` for joins. |
| `service_category` | string | Haircut, Hair Spa, Facial, Bridal, Hair Coloring, or Skin Care. |
| `service_duration_minutes` | integer | Simulated service duration. |
| `service_price` | numeric | Simulated list price in INR, before any experimental discount. |
| `stylist_id` | string | Key to the stylist dimension; stylist is assigned to the same outlet as the appointment. |
| `stylist_experience_years` | nullable numeric | Simulated stylist experience; a small fraction is missing. |
| `outlet_id` | string | Key to the outlet dimension. |
| `outlet_name` | string | Fictional outlet label. |
| `outlet_location` | nullable string | Coimbatore locality label, not a street address; a small fraction is missing. |
| `product_sold` | nullable string | Generic simulated product name when a completed appointment has a sale; otherwise blank. |
| `product_revenue` | numeric | Simulated product revenue in INR; zero when no product is sold. |
| `service_revenue` | numeric | Simulated realized service revenue in INR after discount; zero for non-completed appointments. |
| `total_revenue` | numeric | `service_revenue + product_revenue` in INR. |
| `estimated_service_cost` | numeric | Simulated service cost estimate in INR; not an observed accounting value. |
| `estimated_product_cost` | numeric | Simulated product cost estimate in INR. |
| `estimated_profit` | numeric | Simulated `total_revenue` less the two estimated costs. |
| `experiment_group` | string | Fixed outlet assignment: `control` or `treatment`. |
| `treatment_applied` | Boolean | True for appointments at treatment outlets during the experiment period only. |
| `discount_percentage` | numeric | Simulated 5%, 10%, or 15% treatment-period offer; zero otherwise. |
| `pre_experiment_revenue` | nullable numeric | Outlet's mean daily realized revenue over the pre-period, repeated on its experiment-period appointment rows; blank on pre-period rows. This is a simulated outlet-level baseline, not a per-customer value. |
| `experiment_period` | string | `pre_experiment` or `experiment`, according to the date split above. |

### Appointment intentional issues and missingness

- Some service labels deliberately differ from the canonical `service_name` in
  the service dimension; the stable `service_id` still identifies the service.
- 18% of generated no-shows are deliberately labelled `cancelled`; their
  `cancellation_reason` says `No-show (misrecorded as cancelled)`.
- 14% of simulated walk-ins have a missing `customer_id`. Their customer
  attributes are retained as generated but cannot be joined to a customer key.
- Customer attributes are sampled from the customer dimension and contain
  intentionally missing entries. Appointment time, stylist experience, and
  outlet location also have small intentional missing fractions.
- Cancelled and no-show appointment revenues/costs are zero. The service price
  remains listed for the booked service.

## Customer dataset

| Column | Type | Meaning |
|---|---|---|
| `customer_id` | string | Unique synthetic key (`CUS...`); not derived from real identity. |
| `customer_age` | nullable integer | Simulated age, 18–75; some values missing. |
| `customer_gender` | nullable string | Simulated demographic category; some values missing. |
| `customer_city` | nullable string | Simulated city category; some values missing. |
| `customer_segment` | nullable string | Simulated `New`, `Regular`, or `Loyal` segment; some values missing. |
| `customer_previous_visits` | nullable integer | Simulated count from 0 to 60; some values missing. |

## Outlet dataset

| Column | Type | Meaning |
|---|---|---|
| `outlet_id` | string | Unique synthetic outlet key (`OUT...`). |
| `outlet_name` | string | Fictional `Coimbatore Salon Studio` label. |
| `outlet_location` | string | Simulated Coimbatore locality label; not a precise address. |
| `experiment_group` | string | Fixed outlet assignment. Exactly 11 outlets are control and 11 treatment. |

## Stylist dataset

| Column | Type | Meaning |
|---|---|---|
| `stylist_id` | string | Unique synthetic stylist key (`STY...`). |
| `outlet_id` | string | Outlet to which this synthetic stylist is assigned. |
| `stylist_experience_years` | integer | Simulated experience from 1 to 20 years. |

## Service dataset

| Column | Type | Meaning |
|---|---|---|
| `service_id` | string | Unique synthetic service key (`SVC...`). |
| `service_name` | string | Canonical service label; use this dimension with `service_id`. |
| `service_category` | string | One of the six requested service categories. |
| `service_duration_minutes` | integer | Simulated service duration. |
| `service_price` | integer | Simulated list price in INR. |

## Experiment assignment and simulation assumptions

- The 22 fictional outlets are randomly shuffled using the fixed seed, then
  assigned evenly: 11 control and 11 treatment. Assignment is stored in the
  outlet file and is constant for every record at an outlet.
- Control outlets retain normal simulated pricing. Treatment outlets receive a
  simulated 5%, 10%, or 15% discount during the experiment period; the
  `treatment_applied` flag is true only for those outlet-period records.
- `pre_experiment_revenue` is derived from each outlet's simulated total
  appointment revenue during the pre-period divided by the number of calendar
  days in that period. It is repeated only on experiment-period appointments.
- The generator does **not** add an assumed demand response, attendance lift,
  or guaranteed treatment revenue increase. The generated revenue may therefore
  reflect discounts without modeling extra bookings caused by promotions.
- Appointment volume, customer attributes, service mix, and revenue are
  generated from chosen distributions and are not estimates of actual company
  operations. The data can support practicing data cleaning and constructing
  outlet-period panels, but it does not establish a real causal effect.

## Limitations

All values, identifiers, demographics, names, locations, prices, assignments,
and outcomes are simulated. No real personal information is included. The
fictional records do not represent actual salon performance or customers, and
should not be used for operational, financial, or policy decisions. Any later
statistical analysis would demonstrate methods on this simulation only.
