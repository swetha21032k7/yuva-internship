"""Validate DiD arithmetic, inference outputs, notebook, and source integrity."""

from __future__ import annotations

from hashlib import sha256
from itertools import chain
from math import comb
from pathlib import Path
import sys

import nbformat
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import did_analysis as did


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


def _hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _close(left: float, right: float) -> bool:
    return bool(np.isclose(left, right, rtol=1e-10, atol=1e-10))


def main() -> None:
    raw_dir = ROOT / "data" / "raw"
    clean_dir = ROOT / "data" / "processed"
    output_dir = ROOT / "outputs" / "did"
    tables_dir = output_dir / "tables"
    notebook_path = ROOT / "notebooks" / "03_difference_in_differences.ipynb"
    analysis_path = ROOT / "src" / "did_analysis.py"
    validation_script = ROOT / "src" / "validate_did_analysis.py"
    report_path = ROOT / "reports" / "did_analysis_report.md"
    validation_report = ROOT / "reports" / "did_validation_report.txt"

    required = [
        *[raw_dir / name for name in RAW_FILES],
        *[clean_dir / name for name in CLEAN_FILES],
        analysis_path, validation_script, notebook_path, report_path,
    ]
    errors = [
        f"Missing required file: {path.relative_to(ROOT)}"
        for path in required if not path.is_file()
    ]
    if errors:
        validation_report.parent.mkdir(parents=True, exist_ok=True)
        validation_report.write_text(
            "DiD VALIDATION: FAIL\n" + "\n".join(f"- {error}" for error in errors) + "\n",
            encoding="utf-8",
        )
        raise SystemExit(f"Validation failed; see {validation_report}")

    source_paths = [
        *[raw_dir / name for name in RAW_FILES],
        *[clean_dir / name for name in CLEAN_FILES],
    ]
    source_hashes_before = {path: _hash(path) for path in source_paths}
    checks: list[str] = []
    appointments = did._periodize(did.load_appointments(ROOT))
    try:
        did._validate_assignments(appointments)
    except ValueError as error:
        errors.append(str(error))

    groups = appointments.groupby("outlet_id")["experiment_group"].first()
    if len(groups) != 22 or groups.value_counts().to_dict() != {"control": 11, "treatment": 11}:
        errors.append("Expected all 22 outlets with 11 treatment and 11 control.")
    if appointments["appointment_date"].min() != pd.Timestamp("2025-01-01"):
        errors.append("Pre-period start date is incorrect.")
    if appointments["appointment_date"].max() != pd.Timestamp("2025-12-31"):
        errors.append("Post-period end date is incorrect.")
    period_counts = appointments["period"].value_counts().to_dict()
    if period_counts != {"pre": 150_000, "post": 150_000}:
        errors.append(f"Unexpected pre/post appointment counts: {period_counts}")
    else:
        checks.append(
            "Verified 150,000 pre-period and 150,000 post-period appointments "
            "across the specified dates."
        )
    if appointments.loc[
        appointments["appointment_status"].isin(["cancelled", "no_show"]),
        "total_revenue",
    ].ne(0).any():
        errors.append("Cancelled/no-show appointments do not all have zero total revenue.")
    else:
        checks.append("Cancelled/no-show rows remain in the denominator with zero recorded revenue.")

    table_names = list(did.TABLES)
    chart_names = list(did.CHARTS)
    table_paths = [tables_dir / name for name in table_names]
    chart_paths = [output_dir / name for name in chart_names]
    for path in chain(table_paths, chart_paths):
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"Missing or empty output: {path.relative_to(ROOT)}")

    loaded_tables: dict[str, pd.DataFrame] = {}
    for filename in table_names:
        path = tables_dir / filename
        if path.is_file():
            loaded_tables[path.stem] = pd.read_csv(path)
    metrics = loaded_tables.get("outlet_period_metrics")
    comparison = loaded_tables.get("group_period_did_comparison")
    inference = loaded_tables.get("did_inference_results")
    changes = loaded_tables.get("outlet_period_changes")
    weighted = loaded_tables.get("appointment_weighted_did_sensitivity")
    monthly_outlet = loaded_tables.get("preperiod_monthly_outlet_revenue")
    trend = loaded_tables.get("preperiod_trend_test")

    if metrics is not None:
        if len(metrics) != 44 or metrics.duplicated(["outlet_id", "period"]).any():
            errors.append("Outlet-period table must contain one row for each of 22×2 cells.")
        expected_period = metrics.groupby(["outlet_id", "period"])["appointment_count"].sum()
        observed_period = appointments.groupby(["outlet_id", "period"]).size()
        expected_period = expected_period.sort_index()
        observed_period = observed_period.sort_index()
        if (
            not expected_period.index.equals(observed_period.index)
            or not np.array_equal(expected_period.to_numpy(), observed_period.to_numpy())
        ):
            errors.append("Outlet-period appointment counts do not reconcile to cleaned data.")
        expected_revenue = appointments.groupby(["outlet_id", "period"])["total_revenue"].sum()
        observed_revenue = metrics.set_index(["outlet_id", "period"])["total_revenue"]
        if not np.allclose(
            expected_revenue.sort_index().to_numpy(),
            observed_revenue.sort_index().to_numpy(),
            rtol=0, atol=1e-7,
        ):
            errors.append("Outlet-period revenue totals do not reconcile to cleaned data.")
        if set(metrics["period"]) != {"pre", "post"}:
            errors.append("Outlet-period table does not include both periods.")
        else:
            checks.append("All 22 outlets are retained in both periods; counts and revenue reconcile.")

    expected_outcomes = set(did.OUTCOMES)
    if comparison is not None and inference is not None and metrics is not None:
        if set(comparison["outcome"]) != expected_outcomes:
            errors.append("Group comparison table does not include all three requested outcomes.")
        if set(inference["outcome"]) != expected_outcomes:
            errors.append("Inference table does not include all three requested outcomes.")
        metric_columns = {
            "Average revenue per appointment": "revenue_per_appointment",
            "Estimated profit per appointment": "profit_per_appointment",
            "Completed appointment rate": "completed_rate",
        }
        for label, column in metric_columns.items():
            group_values = metrics.groupby(["experiment_group", "period"])[column].mean()
            treatment_change = (
                group_values.loc[("treatment", "post")]
                - group_values.loc[("treatment", "pre")]
            )
            control_change = (
                group_values.loc[("control", "post")]
                - group_values.loc[("control", "pre")]
            )
            arithmetic_did = treatment_change - control_change
            row = inference.loc[inference["outcome"].eq(label)]
            table_rows = comparison.loc[comparison["outcome"].eq(label)]
            if len(row) != 1 or not _close(float(row.iloc[0]["did_estimate"]), arithmetic_did):
                errors.append(f"DiD model coefficient does not match group arithmetic for {label}.")
            for group, change in (
                ("treatment", treatment_change), ("control", control_change),
            ):
                group_row = table_rows.loc[table_rows["experiment_group"].eq(group)]
                if (
                    len(group_row) != 1
                    or not _close(
                        float(group_row.iloc[0]["change_post_minus_pre"]), float(change),
                    )
                ):
                    errors.append(f"Pre/post change does not reconcile for {label}, {group}.")
        for column in ("p_value", "outlet_change_welch_p_value", "exact_randomization_p_value"):
            if inference[column].isna().any() or not inference[column].between(0, 1).all():
                errors.append(f"{column} contains invalid p-values.")
        if (
            inference["standard_error"].le(0).any()
            or inference["ci_lower_95"].gt(inference["did_estimate"]).any()
            or inference["ci_upper_95"].lt(inference["did_estimate"]).any()
        ):
            errors.append("Model confidence intervals or standard errors are invalid.")
        if not inference["exact_randomization_assignments"].eq(comb(22, 11)).all():
            errors.append("Exact randomization test did not enumerate all 705,432 assignments.")
        if not inference["outlet_count"].eq(22).all() or not inference[
            "outlet_period_observations"
        ].eq(44).all():
            errors.append("Model outlet/observation counts are incorrect.")
        if not inference["inference_df"].eq(21).all():
            errors.append("Cluster-robust inference must use 21 outlet degrees of freedom.")
        checks.append(
            "DiD arithmetic reconciles; p-values, confidence intervals, and 22-cluster counts are valid."
        )

    if changes is not None:
        if len(changes) != 22 or changes["outlet_id"].nunique() != 22:
            errors.append("Outlet changes must include all 22 outlets.")
    if weighted is not None and len(weighted) != 2:
        errors.append("Appointment-weighted sensitivity must report revenue and profit separately.")
    if monthly_outlet is not None:
        monthly = pd.to_datetime(monthly_outlet["month"], errors="coerce")
        if monthly.isna().any() or monthly.min() < pd.Timestamp("2025-01-01") or monthly.max() > pd.Timestamp("2025-06-30"):
            errors.append("Parallel-trends data includes invalid dates or post-period observations.")
        if monthly_outlet["outlet_id"].nunique() != 22:
            errors.append("Pre-period trend analysis must include all 22 outlets.")
        if monthly_outlet.duplicated(["outlet_id", "month"]).any():
            errors.append("Pre-period outlet-month data has duplicate outlet-month rows.")
        else:
            checks.append("Parallel-trends data contains only pre-period outlet-month observations.")
    if trend is not None:
        for column in ("p_value",):
            if trend[column].isna().any() or not trend[column].between(0, 1).all():
                errors.append("Pre-trend p-value is invalid.")

    notebook = nbformat.read(notebook_path, as_version=4)
    code_cells = [cell for cell in notebook.cells if cell.cell_type == "code"]
    if not code_cells or any(cell.execution_count is None for cell in code_cells):
        errors.append("Notebook code cells are missing or have not all executed.")
    if any(
        output.output_type == "error"
        for cell in code_cells for output in cell.get("outputs", [])
    ):
        errors.append("Notebook contains a code-cell execution error.")
    if not any(
        "No CUPED analysis was performed." in cell.source
        for cell in notebook.cells if cell.cell_type == "markdown"
    ):
        errors.append("Notebook must state that CUPED was not performed.")
    if any(
        "cuped" in cell.source.lower() and "not perform" not in cell.source.lower()
        for cell in code_cells
    ):
        errors.append("Notebook code must not implement CUPED.")
    report_text = report_path.read_text(encoding="utf-8").lower()
    if "synthetic / simulated data only" not in report_text or "no cuped analysis was performed" not in report_text:
        errors.append("Report must label data synthetic and state CUPED was not performed.")
    if "different linear trends" not in report_text:
        errors.append("Report must clearly discuss the pre-trend difference.")
    if not errors:
        checks.append(f"Notebook executed without errors: {len(code_cells)} code cells.")

    hashes_after = {path: _hash(path) for path in source_paths}
    source_unchanged = source_hashes_before == hashes_after
    if not source_unchanged:
        errors.append("Raw or cleaned dataset hashes changed during validation.")
    else:
        checks.append("Raw and cleaned CSV hashes are unchanged during validation.")

    validation_report.parent.mkdir(parents=True, exist_ok=True)
    status = "PASS" if not errors else "FAIL"
    lines = [
        f"DiD VALIDATION: {status}",
        "All analyzed data and findings are synthetic/simulated.",
        f"Appointments inspected: {len(appointments):,}",
        f"Outlets included: {appointments['outlet_id'].nunique()}",
        f"Treatment outlets: {int(groups.eq('treatment').sum())}",
        f"Control outlets: {int(groups.eq('control').sum())}",
        f"Pre-period appointments: {int(appointments['period'].eq('pre').sum()):,}",
        f"Post-period appointments: {int(appointments['period'].eq('post').sum()):,}",
        f"Outlet-period rows: {0 if metrics is None else len(metrics)}",
        f"Charts present: {sum(path.is_file() and path.stat().st_size > 0 for path in chart_paths)}/{len(chart_paths)}",
        f"Tables present: {sum(path.is_file() and path.stat().st_size > 0 for path in table_paths)}/{len(table_paths)}",
        f"Notebook code cells executed: {sum(cell.execution_count is not None for cell in code_cells)}/{len(code_cells)}",
        "CUPED performed: No",
        f"Raw and cleaned source hashes unchanged: {source_unchanged}",
        "",
        "CHECKS",
        *[f"- PASS: {check}" for check in checks],
    ]
    if errors:
        lines.extend(["", "ERRORS", *[f"- {error}" for error in errors]])
    validation_report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if errors:
        raise SystemExit(f"Validation failed; see {validation_report}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
