"""Validate cleaned outputs against the original synthetic source files."""

from __future__ import annotations

from collections import Counter
from itertools import zip_longest
from pathlib import Path

import numpy as np
import pandas as pd


CHUNK_SIZE = 25_000
BASE_REQUIRED_COLUMNS = [
    "appointment_id", "appointment_date", "appointment_time",
    "appointment_status", "booking_channel", "is_walkin",
    "cancellation_reason", "customer_id", "customer_age",
    "customer_gender", "customer_city", "customer_segment",
    "customer_previous_visits", "service_id", "service_name",
    "service_category", "service_duration_minutes", "service_price",
    "stylist_id", "stylist_experience_years", "outlet_id",
    "outlet_name", "outlet_location", "product_sold",
    "product_revenue", "service_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost", "estimated_profit",
    "experiment_group", "treatment_applied", "discount_percentage",
    "pre_experiment_revenue", "experiment_period",
]
EXPERIMENT_COLUMNS = [
    "outlet_id", "total_revenue", "experiment_group", "treatment_applied",
    "discount_percentage", "pre_experiment_revenue", "experiment_period",
]
REVENUE_COLUMNS = [
    "service_revenue", "product_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost", "estimated_profit",
]
FINANCIAL_NUMERIC_COLUMNS = REVENUE_COLUMNS + ["service_price"]
SERVICE_ALIASES = {
    "Hair Cut - Classic": "Haircut - Classic",
    "Haircut Classic": "Haircut - Classic",
    "Hair Spa - Deep Condition": "Hair Spa - Deep Conditioning",
    "Deep Conditioning Hair Spa": "Hair Spa - Deep Conditioning",
    "Bridal Makeup": "Bridal - Makeup",
    "Bridal - Make Up": "Bridal - Makeup",
    "Hair Colouring - Global": "Hair Coloring - Global",
    "Global Hair Color": "Hair Coloring - Global",
}
NO_SHOW_MARKER = "No-show (misrecorded as cancelled)"
DATASET_PAIRS = [
    ("salon_customers_synthetic.csv", "salon_customers_cleaned.csv", "customer_id"),
    ("salon_outlets_synthetic.csv", "salon_outlets_cleaned.csv", "outlet_id"),
    ("salon_stylists_synthetic.csv", "salon_stylists_cleaned.csv", "stylist_id"),
    ("salon_services_synthetic.csv", "salon_services_cleaned.csv", "service_id"),
]


def read_csv(path: Path, chunksize: int | None = None):
    kwargs = {
        "dtype": {
            "appointment_id": str, "customer_id": str, "service_id": str,
            "stylist_id": str, "outlet_id": str,
        },
    }
    if chunksize is not None:
        kwargs["chunksize"] = chunksize
    return pd.read_csv(path, **kwargs)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    raw_dir = root / "data" / "raw"
    clean_dir = root / "data" / "processed"
    report_path = root / "reports" / "cleaned_data_validation_report.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    raw_appointments = raw_dir / "salon_appointments_synthetic.csv"
    cleaned_appointments = clean_dir / "salon_appointments_cleaned.csv"
    errors: list[str] = []
    results: list[str] = [
        "CLEANED SYNTHETIC DATA VALIDATION",
        "All inputs and outputs are synthetic/simulated records.",
        "",
    ]

    required_paths = [
        raw_appointments, cleaned_appointments,
        *[raw_dir / raw for raw, _, _ in DATASET_PAIRS],
        *[clean_dir / cleaned for _, cleaned, _ in DATASET_PAIRS],
    ]
    missing_paths = [path for path in required_paths if not path.is_file()]
    if missing_paths:
        errors.extend(f"Missing file: {path}" for path in missing_paths)
        results.extend(["ERRORS:", *[f"- {error}" for error in errors]])
        report_path.write_text("\n".join(results) + "\n", encoding="utf-8")
        raise SystemExit(f"Validation failed; see {report_path}")

    raw_outlets = read_csv(raw_dir / "salon_outlets_synthetic.csv")
    clean_outlets = read_csv(clean_dir / "salon_outlets_cleaned.csv")
    raw_customers = read_csv(raw_dir / "salon_customers_synthetic.csv")
    raw_stylists = read_csv(raw_dir / "salon_stylists_synthetic.csv")
    raw_services = read_csv(raw_dir / "salon_services_synthetic.csv")
    canonical_service_names = raw_services.set_index("service_id")["service_name"].to_dict()
    valid_customer_ids = set(raw_customers["customer_id"].dropna())
    valid_outlet_ids = set(raw_outlets["outlet_id"].dropna())
    valid_stylist_ids = set(raw_stylists["stylist_id"].dropna())
    valid_service_ids = set(raw_services["service_id"].dropna())
    outlet_groups = raw_outlets.set_index("outlet_id")["experiment_group"].to_dict()
    outlet_stylist_ids = raw_stylists.set_index("stylist_id")["outlet_id"].to_dict()

    dimension_results: list[str] = []
    for raw_name, cleaned_name, key in DATASET_PAIRS:
        source = read_csv(raw_dir / raw_name)
        cleaned = read_csv(clean_dir / cleaned_name)
        source_ids = source[key].dropna()
        cleaned_ids = cleaned[key].dropna()
        ok = (
            len(source) == len(cleaned)
            and source[key].isna().sum() == cleaned[key].isna().sum()
            and source_ids.is_unique
            and cleaned_ids.is_unique
            and set(source_ids) == set(cleaned_ids)
        )
        dimension_results.append(
            f"- `{cleaned_name}`: {len(source):,} raw / {len(cleaned):,} cleaned rows; "
            f"key preserved and unique: {'PASS' if ok else 'FAIL'}"
        )
        if not ok:
            errors.append(f"{cleaned_name} row count or key set does not reconcile with raw.")
    if len(clean_outlets) != 22 or clean_outlets["outlet_id"].nunique() != 22:
        errors.append("Cleaned outlet dataset does not contain exactly 22 unique outlets.")

    raw_count = 0
    clean_count = 0
    raw_ids: set[str] = set()
    cleaned_ids: set[str] = set()
    raw_missing_customers = 0
    cleaned_missing_customers = 0
    raw_walkin_missing_customers = 0
    cleaned_walkin_missing_customers = 0
    raw_duplicate_ids = 0
    cleaned_duplicate_ids = 0
    corrected_status_count = 0
    unexpected_status_changes = 0
    bad_dates = 0
    bad_relationships: Counter[str] = Counter()
    financial_anomaly_rows = 0
    financial_anomalies_unflagged = 0
    revenue_changed_rows = 0
    rows_flagged = 0
    missing_cleaned: Counter[str] = Counter()
    appointment_columns: list[str] = []
    id_sequence_match = True

    raw_reader = read_csv(raw_appointments, chunksize=CHUNK_SIZE)
    clean_reader = read_csv(cleaned_appointments, chunksize=CHUNK_SIZE)
    for raw_chunk, clean_chunk in zip_longest(raw_reader, clean_reader):
        if raw_chunk is None:
            clean_count += len(clean_chunk)
            errors.append("Cleaned appointment file contains extra rows beyond the raw file.")
            continue
        if clean_chunk is None:
            raw_count += len(raw_chunk)
            errors.append("Cleaned appointment file is missing rows present in the raw file.")
            continue
        if raw_count == 0:
            appointment_columns = list(clean_chunk.columns)
        raw_count += len(raw_chunk)
        clean_count += len(clean_chunk)
        missing_cleaned.update(clean_chunk.isna().sum().to_dict())
        raw_key_values = raw_chunk["appointment_id"].dropna()
        clean_key_values = clean_chunk["appointment_id"].dropna()
        raw_duplicate_ids += int(raw_key_values.duplicated().sum())
        cleaned_duplicate_ids += int(clean_key_values.duplicated().sum())
        raw_ids.update(raw_key_values)
        cleaned_ids.update(clean_key_values)
        id_sequence_match &= raw_chunk["appointment_id"].equals(
            clean_chunk["appointment_id"]
        )

        raw_missing_customers += int(raw_chunk["customer_id"].isna().sum())
        cleaned_missing_customers += int(clean_chunk["customer_id"].isna().sum())
        raw_walkin_missing_customers += int(
            (raw_chunk["is_walkin"].fillna(False) & raw_chunk["customer_id"].isna()).sum()
        )
        cleaned_walkin_missing_customers += int(
            (clean_chunk["is_walkin"].fillna(False) & clean_chunk["customer_id"].isna()).sum()
        )
        missing_nonwalkin = (
            clean_chunk["customer_id"].isna() & ~clean_chunk["is_walkin"].fillna(False)
        )
        unflagged_missing_nonwalkin = (
            missing_nonwalkin & ~clean_chunk["record_review_flag"].fillna(False)
        )
        if unflagged_missing_nonwalkin.any():
            errors.append("A non-walk-in appointment has no customer ID and is not flagged.")

        marker = raw_chunk["cancellation_reason"].eq(NO_SHOW_MARKER).fillna(False)
        expected_correction = marker & raw_chunk["appointment_status"].eq("cancelled")
        corrected_status_count += int(expected_correction.sum())
        original_preserved = clean_chunk["appointment_status_original"].equals(
            raw_chunk["appointment_status"]
        )
        expected_status = raw_chunk["appointment_status"].copy()
        expected_status.loc[expected_correction] = "no_show"
        changes_match = clean_chunk["appointment_status"].equals(expected_status)
        corrections_flagged = clean_chunk["appointment_status_corrected"].eq(
            expected_correction
        ).all()
        if not (original_preserved and changes_match and corrections_flagged):
            unexpected_status_changes += 1

        expected_service = raw_chunk["service_name"].replace(SERVICE_ALIASES)
        service_preserved = clean_chunk["service_name_original"].equals(
            raw_chunk["service_name"]
        )
        services_standardized = clean_chunk["service_name"].equals(expected_service)
        if not (service_preserved and services_standardized):
            errors.append("Service labels were not preserved/standardized using the documented map.")

        dates = pd.to_datetime(clean_chunk["appointment_date"], errors="coerce")
        bad_dates += int(dates.isna().sum())
        rows_flagged += int(clean_chunk["record_review_flag"].fillna(False).sum())

        for column, valid_values in (
            ("customer_id", valid_customer_ids),
            ("outlet_id", valid_outlet_ids),
            ("stylist_id", valid_stylist_ids),
            ("service_id", valid_service_ids),
        ):
            unmatched = clean_chunk[column].notna() & ~clean_chunk[column].isin(valid_values)
            bad_relationships[column] += int(unmatched.sum())
        bad_stylist_outlet = (
            clean_chunk["stylist_id"].map(outlet_stylist_ids)
            .ne(clean_chunk["outlet_id"])
        )
        bad_relationships["stylist_outlet"] += int(bad_stylist_outlet.sum())
        bad_outlet_group = (
            clean_chunk["experiment_group"]
            .ne(clean_chunk["outlet_id"].map(outlet_groups))
        )
        bad_relationships["outlet_experiment_group"] += int(bad_outlet_group.sum())

        numbers = {
            column: pd.to_numeric(clean_chunk[column], errors="coerce")
            for column in FINANCIAL_NUMERIC_COLUMNS
        }
        missing_financial = clean_chunk[REVENUE_COLUMNS].isna().any(axis=1)
        negative_financial = pd.Series(False, index=clean_chunk.index)
        for column, values in numbers.items():
            negative_financial |= values.lt(0)
        total_bad = ~np.isclose(
            numbers["total_revenue"].to_numpy(dtype=float),
            (numbers["service_revenue"] + numbers["product_revenue"]).to_numpy(dtype=float),
            rtol=1e-9, atol=1e-6, equal_nan=True,
        )
        profit_bad = ~np.isclose(
            numbers["estimated_profit"].to_numpy(dtype=float),
            (
                numbers["total_revenue"]
                - numbers["estimated_service_cost"]
                - numbers["estimated_product_cost"]
            ).to_numpy(dtype=float),
            rtol=1e-9, atol=1e-6, equal_nan=True,
        )
        financial_anomaly = (
            missing_financial | negative_financial
            | pd.Series(total_bad | profit_bad, index=clean_chunk.index)
        )
        financial_anomaly_rows += int(financial_anomaly.sum())
        financial_anomalies_unflagged += int(
            (financial_anomaly & ~clean_chunk["revenue_validation_flag"].fillna(False)).sum()
        )

        for column in REVENUE_COLUMNS:
            raw_values = pd.to_numeric(raw_chunk[column], errors="coerce").to_numpy(dtype=float)
            clean_values = numbers[column].to_numpy(dtype=float)
            equal = np.isclose(raw_values, clean_values, rtol=0, atol=0, equal_nan=True)
            revenue_changed_rows += int((~equal).sum())

    if raw_count != clean_count:
        errors.append(f"Appointment row count differs: {raw_count} raw vs {clean_count} cleaned.")
    if (
        raw_ids != cleaned_ids or not id_sequence_match
        or len(raw_ids) != raw_count or len(cleaned_ids) != clean_count
    ):
        errors.append("Appointment IDs were lost, added, or reordered.")
    if raw_duplicate_ids or cleaned_duplicate_ids:
        errors.append(
            f"Appointment IDs are not unique (raw duplicates={raw_duplicate_ids}, "
            f"cleaned duplicates={cleaned_duplicate_ids})."
        )
    if raw_missing_customers != cleaned_missing_customers:
        errors.append("Missing customer IDs were changed during cleaning.")
    if raw_walkin_missing_customers != cleaned_walkin_missing_customers:
        errors.append("Walk-in records with missing customer IDs were changed.")
    if unexpected_status_changes:
        errors.append("Appointment statuses changed outside the documented exact marker rule.")
    if bad_dates:
        errors.append(f"{bad_dates} cleaned appointment dates are invalid.")
    if any(bad_relationships.values()):
        errors.append("Cleaned appointment foreign-key/dimension relationships are invalid.")
    if financial_anomalies_unflagged:
        errors.append(f"{financial_anomalies_unflagged} financial anomaly rows are not flagged.")
    if revenue_changed_rows:
        errors.append(f"{revenue_changed_rows} financial values changed during cleaning.")
    missing_required = [column for column in BASE_REQUIRED_COLUMNS if column not in appointment_columns]
    missing_required.extend(
        column for column in EXPERIMENT_COLUMNS if column not in appointment_columns
    )
    if missing_required:
        errors.append("Required appointment columns missing: " + ", ".join(sorted(set(missing_required))))
    audit_columns = [
        "appointment_status_original", "service_name_original",
        "appointment_status_corrected", "appointment_status_review_flag",
        "revenue_validation_flag", "record_review_flag", "record_review_reasons",
    ]
    if any(column not in appointment_columns for column in audit_columns):
        errors.append("One or more required cleaning audit columns are missing.")

    results.extend([
        "ROW COUNTS AND DIMENSION FILES",
        f"- Appointments: {raw_count:,} raw / {clean_count:,} cleaned; "
        f"reconciled: {'PASS' if raw_count == clean_count else 'FAIL'}",
        *dimension_results,
        "",
        "KEYS, MISSING CUSTOMER IDS, AND DEDUPLICATION",
        f"- Distinct appointment IDs: raw={len(raw_ids):,}; cleaned={len(cleaned_ids):,}",
        f"- Duplicate appointment IDs: raw={raw_duplicate_ids:,}; cleaned={cleaned_duplicate_ids:,}",
        f"- Missing customer IDs: raw={raw_missing_customers:,}; cleaned={cleaned_missing_customers:,}",
        f"- Walk-in rows retaining missing customer IDs: raw={raw_walkin_missing_customers:,}; "
        f"cleaned={cleaned_walkin_missing_customers:,}",
        "- Outlet count in cleaned outlet dimension: "
        f"{clean_outlets['outlet_id'].nunique():,} (expected 22)",
        "",
        "REQUIRED CAUSAL-ANALYSIS FIELDS",
        *[f"- `{column}`: {'present' if column in appointment_columns else 'MISSING'}"
          for column in EXPERIMENT_COLUMNS],
        "",
        "CLEANING AUDIT",
        f"- Explicit marker-based status corrections: {corrected_status_count:,}",
        f"- Unexpected status-change chunks: {unexpected_status_changes:,}",
        f"- Appointment records flagged for review: {rows_flagged:,}",
        f"- Financial anomaly rows: {financial_anomaly_rows:,}",
        f"- Financial anomaly rows not flagged: {financial_anomalies_unflagged:,}",
        f"- Financial values changed: {revenue_changed_rows:,}",
        f"- Invalid cleaned appointment dates: {bad_dates:,}",
        "",
        "CLEANED APPOINTMENT MISSING VALUES",
        *[f"- {column}: {count:,}" for column, count in sorted(missing_cleaned.items())],
        "",
        "RELATIONSHIP MISMATCHES",
        *[f"- {key}: {value:,}" for key, value in sorted(bad_relationships.items())],
        "",
        "RESULT: " + ("PASS" if not errors else "FAIL"),
    ])
    if errors:
        results.extend(["", "ERRORS:", *[f"- {error}" for error in errors]])
    report_path.write_text("\n".join(results) + "\n", encoding="utf-8")
    print(f"Validation report: {report_path}")
    print(f"Validation result: {'PASS' if not errors else 'FAIL'}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
