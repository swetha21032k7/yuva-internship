"""Validate generated synthetic salon datasets and write a plain-text report."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd


EXPECTED_ROWS = 300_000
EXPECTED_CUSTOMERS = 40_000
EXPECTED_OUTLETS = 22
EXPECTED_STYLISTS = 176
EXPECTED_SERVICES = 18
CHUNK_SIZE = 25_000
APPOINTMENT_COLUMNS = [
    "appointment_id", "appointment_date", "appointment_time",
    "appointment_status", "booking_channel", "is_walkin",
    "cancellation_reason", "customer_id", "customer_age",
    "customer_gender", "customer_city", "customer_segment",
    "customer_previous_visits", "service_id", "service_name",
    "service_category", "service_duration_minutes", "service_price",
    "stylist_id", "stylist_experience_years", "outlet_id",
    "outlet_name", "outlet_location", "product_sold",
    "product_revenue", "service_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost",
    "estimated_profit", "experiment_group", "treatment_applied",
    "discount_percentage", "pre_experiment_revenue", "experiment_period",
]


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_dir = project_root / "data" / "raw"
    report_path = project_root / "reports" / "dataset_validation_report.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    appointment_path = raw_dir / "salon_appointments_synthetic.csv"
    outlet_path = raw_dir / "salon_outlets_synthetic.csv"
    customer_path = raw_dir / "salon_customers_synthetic.csv"
    stylist_path = raw_dir / "salon_stylists_synthetic.csv"
    service_path = raw_dir / "salon_services_synthetic.csv"

    errors: list[str] = []
    notes: list[str] = []
    report: list[str] = [
        "SYNTHETIC / SIMULATED DATASET VALIDATION",
        "This report concerns fictional generated data, not actual salon or customer records.",
        "",
    ]

    expected_files = [
        appointment_path, outlet_path, customer_path, stylist_path, service_path,
    ]
    for path in expected_files:
        if not path.is_file():
            errors.append(f"Required dataset is missing: {path.name}")
    if errors:
        report.extend(["ERRORS:", *[f"- {error}" for error in errors]])
        report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
        raise SystemExit(f"Validation failed; see {report_path}")

    outlets = pd.read_csv(outlet_path, dtype={"outlet_id": str})
    customers = pd.read_csv(customer_path, dtype={"customer_id": str})
    stylists = pd.read_csv(stylist_path, dtype={"stylist_id": str, "outlet_id": str})
    services = pd.read_csv(service_path, dtype={"service_id": str})
    outlet_ids = set(outlets["outlet_id"].dropna())
    customer_ids = set(customers["customer_id"].dropna())
    stylist_ids = set(stylists["stylist_id"].dropna())
    service_ids = set(services["service_id"].dropna())
    outlet_groups = outlets.set_index("outlet_id")["experiment_group"].to_dict()
    outlet_names = outlets.set_index("outlet_id")["outlet_name"].to_dict()
    stylist_outlets = stylists.set_index("stylist_id")["outlet_id"].to_dict()
    canonical_service_names = services.set_index("service_id")["service_name"].to_dict()
    outlet_revenue: Counter[str] = Counter()
    id_seen: set[str] = set()
    full_row_hashes: set[int] = set()
    duplicate_id_count = 0
    duplicate_row_count = 0
    row_count = 0
    missing_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    period_counts: Counter[str] = Counter()
    missing_walkin_ids = 0
    bad_relationships: Counter[str] = Counter()
    negative_counts: Counter[str] = Counter()
    nonnumeric_revenue_counts: Counter[str] = Counter()
    misrecorded_no_shows = 0
    bad_treatment_rows = 0
    bad_group_rows = 0
    bad_stylist_outlet_rows = 0
    bad_outlet_name_rows = 0
    bad_discount_rows = 0
    service_alias_rows = 0
    bad_period_dates = 0
    baseline_missing_experiment = 0
    baseline_present_preperiod = 0
    baseline_diffs: dict[str, list[float]] = {}
    first_dtypes: dict[str, str] = {}
    observed_columns: list[str] = []
    revenue_columns = [
        "service_price", "product_revenue", "service_revenue", "total_revenue",
        "estimated_service_cost", "estimated_product_cost",
    ]
    relationship_columns = {
        "customer_id": customer_ids,
        "outlet_id": outlet_ids,
        "stylist_id": stylist_ids,
        "service_id": service_ids,
    }

    reader = pd.read_csv(
        appointment_path,
        chunksize=CHUNK_SIZE,
        dtype={
            "appointment_id": str, "customer_id": str, "service_id": str,
            "stylist_id": str, "outlet_id": str,
        },
    )
    for chunk in reader:
        if row_count == 0:
            observed_columns = list(chunk.columns)
            first_dtypes = {name: str(dtype) for name, dtype in chunk.dtypes.items()}
            if observed_columns != APPOINTMENT_COLUMNS:
                errors.append("Appointment column names or order do not match the specification.")
        row_count += len(chunk)
        missing_counts.update(chunk.isna().sum().to_dict())
        status_counts.update(chunk["appointment_status"].fillna("<missing>").value_counts().to_dict())
        period_counts.update(chunk["experiment_period"].fillna("<missing>").value_counts().to_dict())

        ids = chunk["appointment_id"].dropna()
        duplicate_id_count += int(ids.duplicated().sum())
        new_ids = set(ids)
        duplicate_id_count += len(id_seen.intersection(new_ids))
        id_seen.update(new_ids)
        hashes = pd.util.hash_pandas_object(chunk, index=False).to_numpy(dtype=np.uint64)
        new_hashes = set(map(int, hashes))
        duplicate_row_count += len(hashes) - len(new_hashes)
        duplicate_row_count += len(full_row_hashes.intersection(new_hashes))
        full_row_hashes.update(new_hashes)

        missing_walkin_ids += int(
            (chunk["is_walkin"].fillna(False) & chunk["customer_id"].isna()).sum()
        )
        misrecorded_no_shows += int(
            chunk["cancellation_reason"].astype("string")
            .str.startswith("No-show (misrecorded as cancelled)", na=False).sum()
        )
        expected_treatment = (
            chunk["outlet_id"].map(outlet_groups).eq("treatment")
            & chunk["experiment_period"].eq("experiment")
        )
        bad_group_rows += int(
            chunk["experiment_group"].ne(chunk["outlet_id"].map(outlet_groups)).sum()
        )
        bad_treatment_rows += int(
            chunk["treatment_applied"].fillna(False).ne(expected_treatment).sum()
        )
        bad_stylist_outlet_rows += int(
            chunk["stylist_id"].map(stylist_outlets).ne(chunk["outlet_id"]).sum()
        )
        bad_outlet_name_rows += int(
            chunk["outlet_name"].ne(chunk["outlet_id"].map(outlet_names)).sum()
        )
        service_name_mismatch = chunk["service_name"].ne(
            chunk["service_id"].map(canonical_service_names)
        )
        service_alias_rows += int(service_name_mismatch.sum())
        bad_discount_rows += int(
            (
                (chunk["experiment_group"] == "control")
                & (chunk["discount_percentage"] != 0)
            ).sum()
        )
        bad_discount_rows += int(
            (
                (chunk["treatment_applied"] == False)
                & (chunk["discount_percentage"] != 0)
            ).sum()
        )

        dates = pd.to_datetime(chunk["appointment_date"], errors="coerce")
        pre_mask = chunk["experiment_period"].eq("pre_experiment")
        experiment_mask = chunk["experiment_period"].eq("experiment")
        bad_period_dates += int(
            (
                pre_mask & ~dates.between("2025-01-01", "2025-06-30")
            ).sum()
        )
        bad_period_dates += int(
            (
                experiment_mask & ~dates.between("2025-07-01", "2025-12-31")
            ).sum()
        )
        baseline_present_preperiod += int(
            (pre_mask & chunk["pre_experiment_revenue"].notna()).sum()
        )
        baseline_missing_experiment += int(
            (experiment_mask & chunk["pre_experiment_revenue"].isna()).sum()
        )

        for outlet_id, revenue in chunk.loc[pre_mask].groupby("outlet_id")["total_revenue"].sum().items():
            outlet_revenue[outlet_id] += float(revenue)
        experiment_rows = chunk.loc[
            experiment_mask, ["outlet_id", "pre_experiment_revenue"]
        ].dropna()
        for outlet_id, baseline in experiment_rows.groupby("outlet_id")["pre_experiment_revenue"]:
            baseline_diffs.setdefault(outlet_id, []).extend(
                baseline.to_numpy(dtype=float).tolist()
            )

        for column, valid_ids in relationship_columns.items():
            values = chunk[column]
            unresolved = values.notna() & ~values.isin(valid_ids)
            bad_relationships[column] += int(unresolved.sum())
        for column in revenue_columns:
            values = pd.to_numeric(chunk[column], errors="coerce")
            nonnumeric_revenue_counts[column] += int(
                (chunk[column].notna() & values.isna()).sum()
            )
            negative_counts[column] += int((values < 0).sum())

    report.extend([
        "DATASETS AND COUNTS",
        f"Appointment records: {row_count:,} (expected {EXPECTED_ROWS:,})",
        f"Customers: {len(customers):,}",
        f"Outlets: {len(outlets):,} (expected {EXPECTED_OUTLETS})",
        f"Stylists: {len(stylists):,}",
        f"Services: {len(services):,}",
        "",
        "DIMENSION DATA TYPES",
        *[
            f"- {filename}: "
            + ", ".join(f"{column}={dtype}" for column, dtype in frame.dtypes.items())
            for filename, frame in (
                ("customers", customers), ("outlets", outlets),
                ("stylists", stylists), ("services", services),
            )
        ],
        "",
        "APPOINTMENT COLUMNS AND CSV-INFERRED DATA TYPES",
        *[f"- {column}: {first_dtypes.get(column, '<missing column>')}"
          for column in observed_columns],
        "",
        "MISSING VALUES IN APPOINTMENTS",
        *[f"- {column}: {missing_counts.get(column, 0):,}"
          for column in APPOINTMENT_COLUMNS],
        "",
        "DUPLICATES",
        f"Duplicate appointment IDs: {duplicate_id_count:,}",
        f"Exact duplicate appointment rows (including appointment_id): {duplicate_row_count:,}",
        "",
        "APPOINTMENT STATUS DISTRIBUTION",
        *[f"- {status}: {count:,}" for status, count in sorted(status_counts.items())],
        f"Walk-in records with missing customer IDs: {missing_walkin_ids:,}",
        f"No-shows intentionally recorded as cancelled: {misrecorded_no_shows:,}",
        f"Appointment service labels differing from canonical service labels: {service_alias_rows:,}",
        "",
        "EXPERIMENT ASSIGNMENT AND PERIOD",
        *[f"- outlet assignment: {group}: "
          f"{int((outlets['experiment_group'] == group).sum())} outlets"
          for group in ("control", "treatment")],
        *[f"- appointment rows: {period}: {count:,}"
          for period, count in sorted(period_counts.items())],
        f"Rows with treatment flag inconsistent with outlet assignment/period: {bad_treatment_rows:,}",
        f"Rows with experiment group inconsistent with outlet assignment: {bad_group_rows:,}",
        f"Rows where stylist does not belong to appointment outlet: {bad_stylist_outlet_rows:,}",
        f"Rows with outlet name inconsistent with outlet ID: {bad_outlet_name_rows:,}",
        f"Rows with invalid discount assignment: {bad_discount_rows:,}",
        f"Rows with dates outside their assigned period: {bad_period_dates:,}",
        f"Pre-period rows with a nonmissing pre_experiment_revenue: {baseline_present_preperiod:,}",
        f"Experiment rows missing pre_experiment_revenue: {baseline_missing_experiment:,}",
        "",
        "RELATIONSHIP CHECKS (unmatched nonmissing IDs)",
        *[f"- {column}: {count:,}" for column, count in bad_relationships.items()],
        "",
        "NEGATIVE / NONNUMERIC PRICE, REVENUE, AND COST VALUES",
        *[f"- {column}: negative={negative_counts[column]:,}; "
          f"nonnumeric={nonnumeric_revenue_counts[column]:,}"
          for column in revenue_columns],
        "",
    ])

    if row_count != EXPECTED_ROWS:
        errors.append(f"Appointment row count is {row_count}, expected {EXPECTED_ROWS}.")
    if len(id_seen) != row_count or duplicate_id_count:
        errors.append("Appointment IDs are not unique.")
    if duplicate_row_count:
        errors.append("Exact duplicate appointment rows were found.")
    if len(outlets) != EXPECTED_OUTLETS or len(outlet_ids) != EXPECTED_OUTLETS:
        errors.append(f"Outlet count must be exactly {EXPECTED_OUTLETS}.")
    if len(customers) != EXPECTED_CUSTOMERS or len(customer_ids) != EXPECTED_CUSTOMERS:
        errors.append(f"Customer count must be exactly {EXPECTED_CUSTOMERS:,} with unique keys.")
    if len(stylists) != EXPECTED_STYLISTS or len(stylist_ids) != EXPECTED_STYLISTS:
        errors.append(f"Stylist count must be exactly {EXPECTED_STYLISTS} with unique keys.")
    if len(services) != EXPECTED_SERVICES or len(service_ids) != EXPECTED_SERVICES:
        errors.append(f"Service count must be exactly {EXPECTED_SERVICES} with unique keys.")
    if outlets["experiment_group"].value_counts().to_dict() != {"control": 11, "treatment": 11}:
        errors.append("Outlet-level assignment is not balanced at 11 control / 11 treatment.")
    if set(outlets["experiment_group"].dropna()) != {"control", "treatment"}:
        errors.append("Outlet assignment contains unexpected or missing experiment groups.")
    if bad_treatment_rows or bad_group_rows or bad_discount_rows:
        errors.append("Experiment assignments or discount values are inconsistent.")
    if bad_stylist_outlet_rows or bad_outlet_name_rows:
        errors.append("Appointment stylist/outlet dimension attributes are inconsistent.")
    if bad_period_dates or baseline_present_preperiod or baseline_missing_experiment:
        errors.append("Experiment-period dates or pre-period baseline fields are invalid.")
    if any(bad_relationships.values()):
        errors.append("Unmatched appointment foreign keys were found.")
    if any(negative_counts.values()) or any(nonnumeric_revenue_counts.values()):
        errors.append("Invalid negative or nonnumeric price/revenue/cost values were found.")
    if set(status_counts) - {"completed", "cancelled", "no_show"}:
        errors.append("Unexpected appointment status values were found.")
    if set(status_counts) != {"completed", "cancelled", "no_show"}:
        errors.append("One or more expected appointment statuses are absent.")

    pre_days = (pd.Timestamp("2025-06-30") - pd.Timestamp("2025-01-01")).days + 1
    expected_baselines = {
        outlet_id: revenue / pre_days for outlet_id, revenue in outlet_revenue.items()
    }
    baseline_value_errors = 0
    for outlet_id, values in baseline_diffs.items():
        expected_value = expected_baselines.get(outlet_id, np.nan)
        if not np.allclose(values, expected_value, rtol=1e-8, atol=1e-6):
            baseline_value_errors += 1
    if baseline_value_errors or set(baseline_diffs) != outlet_ids:
        errors.append("Pre-experiment outlet baselines do not match pre-period revenue.")
    report.append(
        f"Outlet baseline values consistent with pre-period realized revenue: "
        f"{len(baseline_diffs) - baseline_value_errors}/{EXPECTED_OUTLETS}"
    )
    report.append("")

    notes.extend([
        "Synthetic quality issues are intentional: alias service labels, misrecorded no-shows, "
        "unlinked walk-ins, and selected missing values.",
        "No-show misclassification is flagged by cancellation_reason for traceability; it is "
        "not a hidden or inferred real-world label.",
        "Revenue is simulated. The treatment applies discounts in assigned outlets during "
        "the experiment period; no demand response or revenue increase is guaranteed.",
    ])
    report.extend(["NOTES", *[f"- {note}" for note in notes], ""])
    report.extend(["VALIDATION RESULT: " + ("PASS" if not errors else "FAIL")])
    if errors:
        report.extend(["", "ERRORS:", *[f"- {error}" for error in errors]])
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    print(f"Validation report: {report_path}")
    print(f"Validation result: {'PASS' if not errors else 'FAIL'}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
