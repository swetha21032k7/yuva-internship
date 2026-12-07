"""Validate CUPED calculations, outputs, notebook execution, and source integrity."""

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
import cuped_analysis as cuped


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


def _file_hash(path: Path) -> str:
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
    output_dir = ROOT / "outputs" / "cuped"
    tables_dir = output_dir / "tables"
    script_path = ROOT / "src" / "cuped_analysis.py"
    validation_script = ROOT / "src" / "validate_cuped_analysis.py"
    notebook_path = ROOT / "notebooks" / "04_cuped_analysis.ipynb"
    report_path = ROOT / "reports" / "cuped_analysis_report.md"
    validation_report = ROOT / "reports" / "cuped_validation_report.txt"
    required = [
        *[raw_dir / name for name in RAW_FILES],
        *[clean_dir / name for name in CLEAN_FILES],
        script_path, validation_script, notebook_path, report_path,
    ]
    errors = [
        f"Missing required file: {path.relative_to(ROOT)}"
        for path in required if not path.is_file()
    ]
    if errors:
        validation_report.parent.mkdir(parents=True, exist_ok=True)
        validation_report.write_text(
            "CUPED VALIDATION: FAIL\n" + "\n".join(f"- {error}" for error in errors) + "\n",
            encoding="utf-8",
        )
        raise SystemExit(f"Validation failed; see {validation_report}")

    source_paths = [
        *[raw_dir / name for name in RAW_FILES],
        *[clean_dir / name for name in CLEAN_FILES],
    ]
    hashes_before = {path: _file_hash(path) for path in source_paths}
    checks: list[str] = []
    appointments = cuped.prepare_periods(cuped.load_appointments(ROOT))
    if len(appointments) != 300_000:
        errors.append(f"Expected 300,000 appointments; found {len(appointments):,}.")
    if (
        appointments["appointment_date"].min() != pd.Timestamp("2025-01-01")
        or appointments.loc[appointments["period"].eq("pre"), "appointment_date"].max()
        != pd.Timestamp("2025-06-30")
        or appointments.loc[appointments["period"].eq("experiment"), "appointment_date"].min()
        != pd.Timestamp("2025-07-01")
        or appointments["appointment_date"].max() != pd.Timestamp("2025-12-31")
    ):
        errors.append("Pre/experiment date boundaries do not match the defined periods.")
    if appointments["period"].value_counts().to_dict() != {
        "pre": 150_000, "experiment": 150_000,
    }:
        errors.append("Pre/experiment appointment counts do not match 150,000 each.")
    if appointments["outlet_id"].nunique() != 22:
        errors.append("All 22 outlets must be included.")
    outlet_assignment = appointments.groupby("outlet_id")["experiment_group"].nunique()
    group_counts = appointments.groupby("outlet_id")["experiment_group"].first().value_counts()
    if not outlet_assignment.eq(1).all() or group_counts.to_dict() != {
        "control": 11, "treatment": 11,
    }:
        errors.append("Outlet assignments are inconsistent or not 11/11.")
    expected_treatment = (
        appointments["experiment_group"].eq("treatment")
        & appointments["period"].eq("experiment")
    )
    if not appointments["treatment_applied"].fillna(False).eq(expected_treatment).all():
        errors.append("Treatment flags do not match existing outlet assignments.")
    if not appointments.loc[
        appointments["appointment_status"].isin(["cancelled", "no_show"]),
        "total_revenue",
    ].eq(0).all():
        errors.append("Cancelled/no-show appointments do not all have zero revenue.")
    else:
        checks.append("Dates, fixed 11/11 outlet assignments, and denominator fields verified.")

    chart_paths = [output_dir / name for name in cuped.CHARTS]
    table_paths = [tables_dir / f"{name}.csv" for name in (
        "customer_level_cuped_records",
        "customer_population_summary",
        "customer_baseline_summary",
        "customer_group_effects_descriptive",
        "customer_assignment_diagnostics",
        "missing_id_appointment_summary",
        "outlet_period_metrics",
        "outlet_level_cuped_records",
        "outlet_level_cuped_effects",
        "variance_reduction_summary",
    )]
    for path in chain(chart_paths, table_paths):
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"Missing or empty output: {path.relative_to(ROOT)}")
    tables = {
        path.stem: pd.read_csv(path, dtype={"customer_id": "string", "outlet_id": "string"})
        for path in table_paths if path.is_file()
    }

    customers = tables.get("customer_level_cuped_records")
    population = tables.get("customer_population_summary")
    baseline = tables.get("customer_baseline_summary")
    customer_effect = tables.get("customer_group_effects_descriptive")
    missing = tables.get("missing_id_appointment_summary")
    outlet_period = tables.get("outlet_period_metrics")
    outlet_records = tables.get("outlet_level_cuped_records")
    outlet_effects = tables.get("outlet_level_cuped_effects")
    variance = tables.get("variance_reduction_summary")

    if customers is not None:
        if customers["customer_id"].isna().any() or customers["customer_id"].duplicated().any():
            errors.append("Customer table must contain unique nonmissing IDs only.")
        expected_known_ids = appointments["customer_id"].dropna().nunique()
        if len(customers) != expected_known_ids:
            errors.append("Customer-level table does not reconcile to all identified customers.")
        eligible = customers["cuped_eligible"].astype(bool)
        consistent_baseline = (
            customers["pre_visit_count"].gt(0)
            & customers["assignment_consistent"].astype(bool)
        )
        if not np.array_equal(
            eligible.to_numpy(dtype=bool),
            consistent_baseline.to_numpy(dtype=bool),
        ):
            errors.append("CUPED eligibility must require baseline visits and consistent assignment.")
        if customers.loc[eligible, "experiment_group"].eq("mixed").any():
            errors.append("Mixed-assignment customers were forced into an experiment group.")
        if customers.loc[~eligible, "cuped_adjusted_experiment_revenue"].notna().any():
            errors.append("Ineligible customers unexpectedly have a CUPED-adjusted outcome.")
        observed_assignment_sets = (
            appointments.loc[appointments["customer_id"].notna()]
            .groupby("customer_id")["experiment_group"]
            .agg(lambda values: tuple(sorted(set(values))))
        )
        # CSV stores Python tuple text; compare normalized group sets for assignment conflicts.
        expected_mixed = observed_assignment_sets.map(len).gt(1)
        actual_mixed = customers.set_index("customer_id")[
            "assignment_consistent"
        ].astype(bool).eq(False)
        expected_mixed = expected_mixed.sort_index()
        actual_mixed = actual_mixed.sort_index()
        if (
            not expected_mixed.index.equals(actual_mixed.index)
            or not np.array_equal(
                expected_mixed.to_numpy(dtype=bool),
                actual_mixed.to_numpy(dtype=bool),
            )
        ):
            errors.append("Inconsistent customer assignment flags do not reconcile to appointment history.")
        presence_counts = customers["period_presence"].value_counts()
        if (
            int(presence_counts.get("both_periods", 0))
            + int(presence_counts.get("pre_only", 0))
            + int(presence_counts.get("experiment_only", 0))
            != len(customers)
        ):
            errors.append("One-period customer handling does not reconcile to all known IDs.")
        checks.append(
            f"Customer records reconcile: {len(customers):,} unique known IDs; "
            f"{int(eligible.sum()):,} eligible baseline IDs."
        )

    if population is not None and customers is not None:
        population_map = population.set_index("population")["customer_count"].to_dict()
        expected_population = {
            "All unique customers with a nonmissing ID": len(customers),
            "Customers present in both periods": int(customers["period_presence"].eq("both_periods").sum()),
            "Customers present only in pre-period": int(customers["period_presence"].eq("pre_only").sum()),
            "Customers present only in experiment period": int(customers["period_presence"].eq("experiment_only").sum()),
            "CUPED-eligible baseline customers with consistent assignment": int(customers["cuped_eligible"].astype(bool).sum()),
        }
        for label, expected in expected_population.items():
            if population_map.get(label) != expected:
                errors.append(f"Customer population count is inconsistent: {label}.")

    if missing is not None:
        for period in ("pre", "experiment"):
            rows = appointments.loc[appointments["period"].eq(period)]
            table_row = missing.loc[missing["period"].eq(period)]
            if len(table_row) != 1 or (
                int(table_row.iloc[0]["appointments"]) != len(rows)
                or int(table_row.iloc[0]["appointments_without_customer_id"])
                != int(rows["customer_id"].isna().sum())
            ):
                errors.append(f"Missing-customer-ID counts do not reconcile for {period}.")
        checks.append("Appointments without customer IDs are counted and excluded only from customer-level calculations.")

    if customers is not None and variance is not None:
        eligible = customers.loc[customers["cuped_eligible"].astype(bool)]
        x = eligible["pre_revenue"].to_numpy(dtype=float)
        y = eligible["experiment_revenue"].to_numpy(dtype=float)
        adjusted = eligible["cuped_adjusted_experiment_revenue"].to_numpy(dtype=float)
        theta = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1))
        expected_adjusted = y - theta * (x - x.mean())
        if not np.allclose(adjusted, expected_adjusted, rtol=0, atol=1e-10):
            errors.append("Customer CUPED adjusted outcomes fail independent formula verification.")
        customer_row = variance.loc[
            variance["analysis_level"].eq("Customer-level baseline cohort (descriptive)")
        ]
        if len(customer_row) != 1:
            errors.append("Customer-level variance summary row is missing.")
        else:
            row = customer_row.iloc[0]
            original_variance = float(np.var(y, ddof=1))
            adjusted_variance = float(np.var(expected_adjusted, ddof=1))
            reduction = 100 * (original_variance - adjusted_variance) / original_variance
            if not (
                _close(float(row["theta"]), theta)
                and _close(float(row["original_outcome_variance"]), original_variance)
                and _close(float(row["adjusted_outcome_variance"]), adjusted_variance)
                and _close(float(row["variance_reduction_percent"]), reduction)
                and float(row["formula_max_abs_error"]) <= 1e-10
            ):
                errors.append("Theta, customer adjusted outcome, or variance reduction is incorrect.")
            if baseline is None or not _close(
                float(baseline.loc[
                    baseline["metric"].eq("Experiment-period revenue per eligible customer"),
                    "mean",
                ].iloc[0]),
                float(y.mean()),
            ):
                errors.append("Customer baseline revenue summary does not match eligible records.")
            checks.append(
                "Customer theta, CUPED formula, baseline summary, and variance reduction independently verified."
            )

    if outlet_period is not None and outlet_records is not None and variance is not None:
        if len(outlet_period) != 44 or outlet_period["outlet_id"].nunique() != 22:
            errors.append("Outlet-period metrics must include all 22 outlets in both periods.")
        if len(outlet_records) != 22 or outlet_records["outlet_id"].nunique() != 22:
            errors.append("Outlet CUPED records must include all 22 assignment units.")
        x = outlet_records["revenue_per_appointment_pre"].to_numpy(dtype=float)
        y = outlet_records["revenue_per_appointment_experiment"].to_numpy(dtype=float)
        theta = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1))
        adjusted = y - theta * (x - x.mean())
        if not np.allclose(
            outlet_records["cuped_adjusted_revenue_per_appointment"].to_numpy(dtype=float),
            adjusted, rtol=0, atol=1e-10,
        ):
            errors.append("Outlet-level CUPED adjusted outcomes fail formula verification.")
        outlet_row = variance.loc[
            variance["analysis_level"].eq(
                "Outlet-level revenue per appointment (cluster-aware sensitivity)"
            )
        ]
        original_variance = float(np.var(y, ddof=1))
        adjusted_variance = float(np.var(adjusted, ddof=1))
        reduction = 100 * (original_variance - adjusted_variance) / original_variance
        if len(outlet_row) != 1 or not _close(
            float(outlet_row.iloc[0]["variance_reduction_percent"]), reduction
        ):
            errors.append("Outlet-level variance reduction is incorrect.")

    if outlet_effects is not None:
        for column in ("p_value", "exact_randomization_p_value"):
            if outlet_effects[column].isna().any() or not outlet_effects[column].between(0, 1).all():
                errors.append(f"Outlet-level {column} contains invalid values.")
        if (
            outlet_effects["ci_lower_95"].gt(outlet_effects["treatment_minus_control"]).any()
            or outlet_effects["ci_upper_95"].lt(outlet_effects["treatment_minus_control"]).any()
            or outlet_effects["standard_error"].le(0).any()
        ):
            errors.append("Outlet-level confidence intervals or standard errors are invalid.")
        if not outlet_effects["exact_randomization_assignments"].eq(comb(22, 11)).all():
            errors.append("Balanced outlet randomization tests did not enumerate 705,432 assignments.")
        if not outlet_effects["assignment_units"].eq(22).all():
            errors.append("Outlet-level effect analysis must use 22 assignment units.")
        if customer_effect is not None and any(
            column in customer_effect.columns for column in ("p_value", "standard_error", "ci_lower_95")
        ):
            errors.append("Customer-level descriptive effects must not claim independent-customer inference.")
        checks.append(
            "Outlet-level p-values, intervals, and 22-unit inference checks are valid; customer-level effects remain descriptive."
        )

    notebook = nbformat.read(notebook_path, as_version=4)
    code_cells = [cell for cell in notebook.cells if cell.cell_type == "code"]
    if not code_cells or any(cell.execution_count is None for cell in code_cells):
        errors.append("Notebook code cells are missing or have not all executed.")
    if any(
        output.output_type == "error"
        for cell in code_cells for output in cell.get("outputs", [])
    ):
        errors.append("Notebook contains an execution error.")
    markdown_text = "\n".join(
        cell.source for cell in notebook.cells if cell.cell_type == "markdown"
    ).lower()
    if "cuped" not in markdown_text or "do not establish" not in markdown_text:
        errors.append("Notebook must explain CUPED and avoid unsupported causal claims.")
    report_text = report_path.read_text(encoding="utf-8").lower()
    for required_phrase in (
        "synthetic / simulated data only",
        "no customer-level p-value or confidence interval",
        "do not establish real-world causal impact",
        "no raw or cleaned files were changed",
    ):
        if required_phrase not in report_text:
            errors.append(f"Report is missing required limitation statement: {required_phrase}")
    if not errors:
        checks.append(f"Notebook executed without errors: {len(code_cells)} code cells.")

    hashes_after = {path: _file_hash(path) for path in source_paths}
    sources_unchanged = hashes_before == hashes_after
    if not sources_unchanged:
        errors.append("Raw or cleaned dataset hashes changed during validation.")
    else:
        checks.append("Raw and cleaned CSV hashes are unchanged during validation.")

    validation_report.parent.mkdir(parents=True, exist_ok=True)
    status = "PASS" if not errors else "FAIL"
    eligible_count = (
        int(customers["cuped_eligible"].astype(bool).sum())
        if customers is not None else 0
    )
    mixed_count = (
        int((~customers["assignment_consistent"].astype(bool)).sum())
        if customers is not None else 0
    )
    missing_appointments = int(appointments["customer_id"].isna().sum())
    lines = [
        f"CUPED VALIDATION: {status}",
        "All data and findings are synthetic/simulated.",
        f"Appointments inspected: {len(appointments):,}",
        f"Outlets included: {appointments['outlet_id'].nunique()} (11 treatment / 11 control)",
        f"Unique identified customers: {appointments['customer_id'].nunique():,}",
        f"Eligible consistent baseline customers: {eligible_count:,}",
        f"Customers flagged for mixed assignment: {mixed_count:,}",
        f"Appointments without customer IDs: {missing_appointments:,}",
        f"Charts present: {sum(path.is_file() and path.stat().st_size > 0 for path in chart_paths)}/{len(chart_paths)}",
        f"Tables present: {sum(path.is_file() and path.stat().st_size > 0 for path in table_paths)}/{len(table_paths)}",
        f"Notebook code cells executed: {sum(cell.execution_count is not None for cell in code_cells)}/{len(code_cells)}",
        "Customer-level treatment inference: Not reported (descriptive only)",
        "Raw and cleaned CSVs unchanged: " + str(sources_unchanged),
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
