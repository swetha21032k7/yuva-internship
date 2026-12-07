"""Validate the proposed design against existing synthetic source data."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
from math import ceil
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd


CHUNK_SIZE = 25_000
EXPECTED_APPOINTMENTS = 300_000
EXPECTED_OUTLETS = 22
PRE_RANGE = (pd.Timestamp("2025-01-01"), pd.Timestamp("2025-06-30"))
EXPERIMENT_RANGE = (pd.Timestamp("2025-07-01"), pd.Timestamp("2025-12-31"))
OUTLET_FILE = "salon_outlets_cleaned.csv"
APPOINTMENT_FILE = "salon_appointments_cleaned.csv"
RAW_FILES = [
    "salon_appointments_synthetic.csv", "salon_customers_synthetic.csv",
    "salon_outlets_synthetic.csv", "salon_stylists_synthetic.csv",
    "salon_services_synthetic.csv",
]
CLEAN_FILES = [
    "salon_appointments_cleaned.csv", "salon_customers_cleaned.csv",
    "salon_outlets_cleaned.csv", "salon_stylists_cleaned.csv",
    "salon_services_cleaned.csv",
]
REQUIRED_METRICS = {
    "Primary outcome": {"total_revenue", "appointment_id"},
    "Profit and revenue components": {
        "total_revenue", "estimated_profit", "service_revenue", "product_revenue",
        "estimated_service_cost", "estimated_product_cost",
    },
    "Appointment status rates": {"appointment_status"},
    "Repeat-customer patterns": {"customer_id", "appointment_status"},
    "Experiment assignment": {
        "outlet_id", "experiment_group", "treatment_applied", "experiment_period",
        "discount_percentage",
    },
    "Date and baseline": {"appointment_date", "pre_experiment_revenue"},
}
REQUIRED_DOCUMENT_SECTIONS = [
    "Executive summary", "Business objective", "Business question and hypotheses",
    "Treatment and control groups", "Experiment metrics", "Period and duration",
    "Randomization and bias checks", "Sample size and power planning",
    "Risks and limitations", "Assumptions", "Recommended next steps",
]


def file_hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_hashes(paths: list[Path]) -> dict[str, str]:
    return {str(path): file_hash(path) for path in paths}


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    raw_dir = root / "data" / "raw"
    clean_dir = root / "data" / "processed"
    document_path = root / "reports" / "experiment_design.md"
    report_path = root / "reports" / "experiment_design_validation.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    required_paths = [
        *[raw_dir / name for name in RAW_FILES],
        *[clean_dir / name for name in CLEAN_FILES],
        document_path,
    ]
    errors = [f"Required file missing: {path}" for path in required_paths if not path.is_file()]
    if errors:
        report_path.write_text(
            "EXPERIMENT DESIGN VALIDATION: FAIL\n"
            + "\n".join(f"- {error}" for error in errors) + "\n",
            encoding="utf-8",
        )
        raise SystemExit(f"Validation failed; see {report_path}")

    source_paths = [raw_dir / name for name in RAW_FILES]
    source_paths.extend(clean_dir / name for name in CLEAN_FILES)
    before_hashes = source_hashes(source_paths)

    outlets = pd.read_csv(clean_dir / OUTLET_FILE, dtype={"outlet_id": str})
    outlet_ids = set(outlets["outlet_id"].dropna())
    outlet_groups = outlets.set_index("outlet_id")["experiment_group"].to_dict()
    outlet_group_counts = outlets["experiment_group"].value_counts().to_dict()
    appointment_header = pd.read_csv(
        clean_dir / APPOINTMENT_FILE, nrows=0,
    ).columns.tolist()
    available = set(appointment_header)
    missing_metrics = {
        name: sorted(columns - available)
        for name, columns in REQUIRED_METRICS.items()
        if columns - available
    }

    row_count = 0
    outlet_rows: Counter[str] = Counter()
    outlet_assignments: dict[str, set[str]] = {}
    period_rows: Counter[str] = Counter()
    group_rows: Counter[str] = Counter()
    group_period_rows: Counter[tuple[str, str]] = Counter()
    treated_flag_errors = 0
    group_label_errors = 0
    invalid_period_dates = 0
    invalid_dates = 0
    invalid_discounts = 0
    observed_dates: dict[str, list[pd.Timestamp]] = {
        "pre_experiment": [], "experiment": [],
    }
    pre_revenue_chunks: list[np.ndarray] = []
    appointment_outlet_ids: set[str] = set()
    required_columns = [
        "appointment_date", "appointment_id", "appointment_status",
        "customer_id", "total_revenue", "service_revenue", "product_revenue",
        "estimated_profit", "estimated_service_cost", "estimated_product_cost",
        "outlet_id", "experiment_group", "treatment_applied",
        "discount_percentage", "experiment_period", "pre_experiment_revenue",
    ]
    if not set(required_columns).issubset(available):
        errors.append("One or more primary/secondary metric fields are unavailable.")

    reader = pd.read_csv(
        clean_dir / APPOINTMENT_FILE,
        chunksize=CHUNK_SIZE,
        dtype={
            "appointment_id": str, "outlet_id": str,
            "experiment_group": str, "experiment_period": str,
        },
        usecols=required_columns,
    )
    for chunk in reader:
        row_count += len(chunk)
        group_rows.update(chunk["experiment_group"].value_counts().to_dict())
        period_rows.update(chunk["experiment_period"].value_counts().to_dict())
        group_period_rows.update(
            chunk.groupby(["experiment_group", "experiment_period"], dropna=False)
            .size().to_dict()
        )
        appointment_outlet_ids.update(chunk["outlet_id"].dropna())
        for outlet_id, rows in chunk.groupby("outlet_id", dropna=False):
            outlet_rows[str(outlet_id)] += len(rows)
        for outlet_id, assignment in chunk.groupby("outlet_id")["experiment_group"].unique().items():
            outlet_assignments.setdefault(str(outlet_id), set()).update(
                str(value) for value in assignment if pd.notna(value)
            )
        expected_group = chunk["outlet_id"].map(outlet_groups)
        group_label_errors += int(chunk["experiment_group"].ne(expected_group).sum())
        expected_treatment = (
            chunk["outlet_id"].map(outlet_groups).eq("treatment")
            & chunk["experiment_period"].eq("experiment")
        )
        treated_flag_errors += int(
            chunk["treatment_applied"].fillna(False).ne(expected_treatment).sum()
        )
        control_or_pre = (
            chunk["experiment_group"].eq("control")
            | chunk["experiment_period"].eq("pre_experiment")
        )
        invalid_discounts += int(
            (control_or_pre & chunk["discount_percentage"].ne(0)).sum()
        )
        treatment_period = (
            chunk["experiment_group"].eq("treatment")
            & chunk["experiment_period"].eq("experiment")
        )
        valid_treatment_discount = chunk["discount_percentage"].isin([5, 10, 15])
        invalid_discounts += int(
            (treatment_period & ~valid_treatment_discount).sum()
        )

        dates = pd.to_datetime(chunk["appointment_date"], errors="coerce")
        invalid_dates += int(dates.isna().sum())
        pre_mask = chunk["experiment_period"].eq("pre_experiment")
        experiment_mask = chunk["experiment_period"].eq("experiment")
        for label, mask, bounds in (
            ("pre_experiment", pre_mask, PRE_RANGE),
            ("experiment", experiment_mask, EXPERIMENT_RANGE),
        ):
            in_range = dates.between(bounds[0], bounds[1])
            invalid_period_dates += int((mask & ~in_range).sum())
            valid_dates = dates.loc[mask & in_range]
            if not valid_dates.empty:
                observed_dates[label].extend([valid_dates.min(), valid_dates.max()])
        if pre_mask.any():
            pre_revenue_chunks.append(
                pd.to_numeric(
                    chunk.loc[pre_mask, "total_revenue"], errors="raise",
                ).to_numpy(dtype=float)
            )

    expected_group_counts = {"control": 11, "treatment": 11}
    if len(outlets) != EXPECTED_OUTLETS or len(outlet_ids) != EXPECTED_OUTLETS:
        errors.append(f"Expected {EXPECTED_OUTLETS} unique outlets; found {len(outlet_ids)}.")
    if outlet_group_counts != expected_group_counts:
        errors.append("Treatment/control outlet counts are not 11/11.")
    if set(outlet_assignments) != outlet_ids:
        errors.append("At least one outlet is absent from appointments or assignments.")
    if any(len(assignments) != 1 for assignments in outlet_assignments.values()):
        errors.append("One or more outlets have inconsistent appointment-level assignments.")
    if appointment_outlet_ids != outlet_ids:
        errors.append("The appointment dataset does not represent every outlet.")
    if row_count != EXPECTED_APPOINTMENTS:
        errors.append(
            f"Expected {EXPECTED_APPOINTMENTS:,} appointment records; found {row_count:,}."
        )
    if treated_flag_errors or group_label_errors:
        errors.append("Appointment group or treatment flags conflict with outlet assignment.")
    if invalid_dates or invalid_period_dates:
        errors.append("Invalid dates or dates outside the documented periods were found.")
    if invalid_discounts:
        errors.append("Discount values do not match the documented group-period rules.")
    if missing_metrics:
        errors.append(f"Required metrics unavailable: {missing_metrics}")
    if period_rows != {"pre_experiment": 150_000, "experiment": 150_000}:
        errors.append("Expected 150,000 rows in each simulated period.")

    actual_periods = {}
    for label, bounds in (
        ("pre_experiment", PRE_RANGE), ("experiment", EXPERIMENT_RANGE),
    ):
        dates = observed_dates[label]
        actual = (min(dates), max(dates)) if dates else (None, None)
        actual_periods[label] = actual
        if actual != bounds:
            errors.append(f"{label} date range does not match the documented data range.")
    pre_days = (PRE_RANGE[1] - PRE_RANGE[0]).days + 1
    experiment_days = (EXPERIMENT_RANGE[1] - EXPERIMENT_RANGE[0]).days + 1

    if pre_revenue_chunks:
        pre_revenue = np.concatenate(pre_revenue_chunks)
        baseline_mean = float(pre_revenue.mean())
        baseline_sd = float(pre_revenue.std(ddof=1))
    else:
        baseline_mean = float("nan")
        baseline_sd = float("nan")
        errors.append("No pre-period revenue observations were found.")
    normal = NormalDist()
    z_alpha = normal.inv_cdf(1 - 0.05 / 2)
    z_power = normal.inv_cdf(0.80)
    sample_plans = {}
    for relative_mde in (0.05, 0.10, 0.15):
        absolute_mde = baseline_mean * relative_mde
        n_per_arm = ceil(
            2 * (z_alpha + z_power) ** 2 * baseline_sd**2 / absolute_mde**2
        )
        sample_plans[relative_mde] = (absolute_mde, n_per_arm)

    document = document_path.read_text(encoding="utf-8")
    missing_sections = [
        section for section in REQUIRED_DOCUMENT_SECTIONS
        if section.lower() not in document.lower()
    ]
    if missing_sections:
        errors.append("Design document sections missing: " + ", ".join(missing_sections))
    required_phrases = [
        "two-sided", "SIMULATED", "not evidence", "22 independent assignment units",
        "no hypothesis test", "cluster-adjusted",
    ]
    missing_phrases = [phrase for phrase in required_phrases
                       if phrase.lower() not in document.lower()]
    if missing_phrases:
        errors.append("Design document is missing required caveats: " + ", ".join(missing_phrases))

    after_hashes = source_hashes(source_paths)
    source_hashes_match = before_hashes == after_hashes
    if not source_hashes_match:
        errors.append("A raw or cleaned source CSV changed during validation.")

    result = "PASS" if not errors else "FAIL"
    lines = [
        "EXPERIMENT DESIGN VALIDATION",
        "All inspected data is synthetic/simulated.",
        "",
        f"Result: {result}",
        f"Design document exists: {document_path.is_file()}",
        f"Appointment records inspected: {row_count:,}",
        f"Outlets included: {len(outlet_ids)} (expected {EXPECTED_OUTLETS})",
        f"Control outlets: {outlet_group_counts.get('control', 0)}",
        f"Treatment outlets: {outlet_group_counts.get('treatment', 0)}",
        f"Inconsistent outlet assignment labels: {group_label_errors}",
        f"Inconsistent treatment_applied flags: {treated_flag_errors}",
        f"Invalid or out-of-period dates: {invalid_dates + invalid_period_dates}",
        f"Invalid discount assignment rows: {invalid_discounts}",
        "",
        "PERIODS",
        f"- Pre-experiment: {actual_periods['pre_experiment'][0].date()} to "
        f"{actual_periods['pre_experiment'][1].date()} ({pre_days} days; "
        f"{period_rows.get('pre_experiment', 0):,} records)",
        f"- Experiment: {actual_periods['experiment'][0].date()} to "
        f"{actual_periods['experiment'][1].date()} ({experiment_days} days; "
        f"{period_rows.get('experiment', 0):,} records)",
        "",
        "PRE-PERIOD SAMPLE-SIZE INPUTS (DESCRIPTIVE / PLANNING ONLY)",
        f"- Baseline mean revenue per appointment: INR {baseline_mean:,.2f}",
        f"- Appointment-level sample standard deviation: INR {baseline_sd:,.2f}",
        "- Alpha: 0.05 (two-sided); desired power: 80%",
        *[
            f"- Illustrative {int(relative * 100)}% MDE: INR {absolute:,.2f}; "
            f"naive independent observations per arm: {sample_size:,}"
            for relative, (absolute, sample_size) in sample_plans.items()
        ],
        "- These are appointment-level normal-approximation planning figures, not "
        "cluster-adjusted sample-size estimates or hypothesis-test results.",
        "",
        f"Required metric fields available: {not missing_metrics}",
        f"Raw and cleaned source SHA-256 snapshots unchanged during validation: "
        f"{source_hashes_match}",
    ]
    if errors:
        lines.extend(["", "ERRORS:", *[f"- {error}" for error in errors]])
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Validation report: {report_path}")
    print(f"Validation result: {result}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
