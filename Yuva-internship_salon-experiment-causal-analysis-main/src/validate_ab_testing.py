"""Validate the simulated A/B analysis outputs without changing source datasets."""

from __future__ import annotations

from hashlib import sha256
from itertools import chain
from math import comb
from pathlib import Path

import nbformat
import pandas as pd


EXPECTED_OUTLETS = 22
EXPECTED_PER_GROUP = 11
CHARTS = [
    "group_revenue_comparison.png",
    "revenue_distribution.png",
    "outlet_level_revenue_comparison.png",
    "revenue_confidence_intervals.png",
    "appointment_status_comparison.png",
    "estimated_profit_comparison.png",
]
TABLES = [
    "experiment_period_group_summary.csv",
    "revenue_test_results.csv",
    "profit_comparison.csv",
    "outlet_level_experiment_results.csv",
    "preperiod_outlet_balance.csv",
    "preperiod_group_balance.csv",
    "assignment_and_allocation_checks.csv",
    "effect_size.csv",
    "repeat_customer_patterns.csv",
]
RAW_FILES = [
    "salon_appointments_synthetic.csv",
    "salon_customers_synthetic.csv",
    "salon_outlets_synthetic.csv",
    "salon_stylists_synthetic.csv",
    "salon_services_synthetic.csv",
]
CLEAN_FILES = [
    "salon_appointments_cleaned.csv",
    "salon_customers_cleaned.csv",
    "salon_outlets_cleaned.csv",
    "salon_stylists_cleaned.csv",
    "salon_services_cleaned.csv",
]


def file_hash(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    processed = root / "data" / "processed"
    raw = root / "data" / "raw"
    output = root / "outputs" / "ab_testing"
    tables_dir = output / "tables"
    notebook_path = root / "notebooks" / "02_ab_testing_analysis.ipynb"
    results_path = root / "reports" / "ab_testing_results.md"
    report_path = root / "reports" / "ab_testing_validation.txt"
    required = [
        *[raw / name for name in RAW_FILES],
        *[processed / name for name in CLEAN_FILES],
        root / "src" / "ab_testing_analysis.py",
        root / "src" / "validate_ab_testing.py",
        notebook_path,
        results_path,
    ]
    errors = [f"Missing required file: {path.relative_to(root)}"
              for path in required if not path.is_file()]
    if errors:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            "A/B TESTING VALIDATION: FAIL\n" + "\n".join(errors) + "\n",
            encoding="utf-8",
        )
        raise SystemExit(f"Validation failed; see {report_path}")

    source_paths = [
        *[raw / name for name in RAW_FILES],
        *[processed / name for name in CLEAN_FILES],
    ]
    hashes_before = {path: file_hash(path) for path in source_paths}
    checks: list[str] = []

    outlets = pd.read_csv(
        processed / "salon_outlets_cleaned.csv",
        dtype={"outlet_id": "string", "experiment_group": "string"},
    )
    appointments = pd.read_csv(
        processed / "salon_appointments_cleaned.csv",
        usecols=[
            "appointment_id", "appointment_date", "appointment_status",
            "total_revenue", "estimated_profit", "outlet_id", "experiment_group",
            "treatment_applied", "discount_percentage", "experiment_period",
        ],
        dtype={
            "appointment_id": "string", "outlet_id": "string",
            "experiment_group": "string", "experiment_period": "string",
        },
        parse_dates=["appointment_date"],
    )
    outlet_counts = outlets["experiment_group"].value_counts().to_dict()
    if len(outlets) != EXPECTED_OUTLETS or outlets["outlet_id"].nunique() != EXPECTED_OUTLETS:
        errors.append(f"Expected {EXPECTED_OUTLETS} unique outlets.")
    if outlet_counts != {"control": EXPECTED_PER_GROUP, "treatment": EXPECTED_PER_GROUP}:
        errors.append(f"Unexpected outlet group counts: {outlet_counts}")
    else:
        checks.append("Outlet allocation is 11 treatment / 11 control.")

    if appointments["appointment_id"].duplicated().any():
        errors.append("Appointment IDs are not unique.")
    if appointments["appointment_date"].isna().any():
        errors.append("Invalid appointment dates are present.")
    mapping = outlets.set_index("outlet_id")["experiment_group"]
    expected_group = appointments["outlet_id"].map(mapping)
    if expected_group.isna().any() or not expected_group.eq(appointments["experiment_group"]).all():
        errors.append("Appointment group assignments do not match outlet assignments.")
    if appointments["experiment_group"].isna().any():
        errors.append("Missing experiment group labels are present.")
    experiment = appointments.loc[appointments["experiment_period"].eq("experiment")]
    pre = appointments.loc[appointments["experiment_period"].eq("pre_experiment")]
    if experiment.empty or pre.empty:
        errors.append("Pre-experiment or experiment period has no records.")
    elif (
        experiment["appointment_date"].min() != pd.Timestamp("2025-07-01")
        or experiment["appointment_date"].max() != pd.Timestamp("2025-12-31")
        or pre["appointment_date"].min() != pd.Timestamp("2025-01-01")
        or pre["appointment_date"].max() != pd.Timestamp("2025-06-30")
    ):
        errors.append("Observed dates do not match the documented periods.")
    else:
        checks.append(
            "Dates verified: pre-period 2025-01-01 to 2025-06-30; "
            "experiment 2025-07-01 to 2025-12-31."
        )

    expected_treatment = (
        appointments["experiment_group"].eq("treatment")
        & appointments["experiment_period"].eq("experiment")
    )
    if not appointments["treatment_applied"].fillna(False).eq(expected_treatment).all():
        errors.append("treatment_applied does not match outlet group and experiment period.")
    elif not experiment["discount_percentage"].isin([0, 5, 10, 15]).all():
        errors.append("Unexpected discount values are present.")
    else:
        checks.append("Treatment flags and discount values are consistent with assignment.")

    if len(appointments) != 300_000:
        errors.append(f"Expected 300,000 appointments; found {len(appointments):,}.")
    if not {"control", "treatment"}.issubset(set(experiment["experiment_group"])):
        errors.append("Both treatment and control are not present in the experiment period.")
    status_zero = appointments["appointment_status"].isin(["cancelled", "no_show"])
    if not appointments.loc[status_zero, "total_revenue"].eq(0).all():
        errors.append("Cancelled/no-show records do not all have zero revenue.")
    else:
        checks.append(
            "Cancelled and no-show rows retain zero revenue and remain in the denominator."
        )

    group_file = tables_dir / "experiment_period_group_summary.csv"
    test_file = tables_dir / "revenue_test_results.csv"
    profit_file = tables_dir / "profit_comparison.csv"
    outlet_file = tables_dir / "outlet_level_experiment_results.csv"
    table_paths = [tables_dir / name for name in TABLES]
    chart_paths = [output / name for name in CHARTS]
    for path in chain(table_paths, chart_paths):
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f"Missing or empty output: {path.relative_to(root)}")
    if group_file.is_file():
        summary = pd.read_csv(group_file).set_index("experiment_group")
        if set(summary.index) != {"control", "treatment"}:
            errors.append("Group summary must contain treatment and control.")
        elif (
            int(summary.loc["control", "outlet_count"]) != 11
            or int(summary.loc["treatment", "outlet_count"]) != 11
            or int(summary["appointment_count"].sum()) != len(experiment)
        ):
            errors.append("Group counts do not reconcile with experiment appointments/outlets.")
        else:
            checks.append(
                f"Experiment-period counts reconcile: "
                f"{int(summary.loc['treatment', 'appointment_count']):,} treatment, "
                f"{int(summary.loc['control', 'appointment_count']):,} control."
            )
    if outlet_file.is_file():
        outlet_results = pd.read_csv(outlet_file)
        if len(outlet_results) != EXPECTED_OUTLETS:
            errors.append("Outlet-level results do not include all 22 outlets.")
    if test_file.is_file():
        tests = pd.read_csv(test_file)
        if tests["p_value"].isna().any() or not tests["p_value"].between(0, 1).all():
            errors.append("Revenue p-values must be finite values between 0 and 1.")
        confidence_rows = tests.dropna(subset=["ci_lower", "ci_upper"])
        if (
            confidence_rows.empty
            or not confidence_rows["ci_lower"].le(
                confidence_rows["difference_treatment_minus_control"]
            ).all()
            or not confidence_rows["ci_upper"].ge(
                confidence_rows["difference_treatment_minus_control"]
            ).all()
        ):
            errors.append("Revenue confidence intervals are invalid.")
        exact = tests.loc[tests["method"].str.startswith("Exact balanced")]
        if len(exact) != 1 or int(exact.iloc[0]["assignments_enumerated"]) != comb(22, 11):
            errors.append("Exact test did not enumerate all balanced 11-of-22 assignments.")
        if len(confidence_rows) >= 2:
            checks.append(
                "P-values are in [0, 1]; Welch confidence intervals are ordered "
                "and contain their estimates."
            )
    if profit_file.is_file():
        profit = pd.read_csv(profit_file)
        if profit["p_value"].isna().any() or not profit["p_value"].between(0, 1).all():
            errors.append("Profit p-values must be values between 0 and 1.")

    notebook = nbformat.read(notebook_path, as_version=4)
    code_cells = [cell for cell in notebook.cells if cell.cell_type == "code"]
    if not code_cells:
        errors.append("Notebook has no executable code cells.")
    if any(cell.execution_count is None for cell in code_cells):
        errors.append("At least one notebook code cell has not been executed.")
    if any(
        output.output_type == "error"
        for cell in code_cells for output in cell.get("outputs", [])
    ):
        errors.append("Notebook contains an execution error.")
    if any(
        "difference-in-differences" in cell.source.lower()
        or "cuped" in cell.source.lower()
        for cell in code_cells
    ):
        errors.append("Notebook code must not implement DiD or CUPED.")
    if not any(
        "No Difference-in-Differences or CUPED" in cell.source
        for cell in notebook.cells if cell.cell_type == "markdown"
    ):
        errors.append("Notebook must explicitly state that DiD and CUPED were not performed.")
    if not errors:
        checks.append(f"Notebook executed successfully: {len(code_cells)} code cells.")

    report_text = results_path.read_text(encoding="utf-8").lower()
    if "synthetic" not in report_text or "no difference-in-differences or cuped" not in report_text:
        errors.append("Results report must label data synthetic and state DiD/CUPED were not done.")

    hashes_after = {path: file_hash(path) for path in source_paths}
    hashes_unchanged = hashes_before == hashes_after
    if not hashes_unchanged:
        errors.append("Raw or cleaned input files changed during validation.")
    else:
        checks.append("Raw and cleaned source-file hashes are unchanged during validation.")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    status = "PASS" if not errors else "FAIL"
    lines = [
        f"A/B TESTING VALIDATION: {status}",
        "All analyzed data and results are synthetic/simulated.",
        f"Appointment records inspected: {len(appointments):,}",
        f"Outlets included: {outlets['outlet_id'].nunique()}",
        f"Control outlets: {outlet_counts.get('control', 0)}",
        f"Treatment outlets: {outlet_counts.get('treatment', 0)}",
        f"Pre-period appointments: {len(pre):,}",
        f"Experiment-period appointments: {len(experiment):,}",
        f"Charts present: {sum(path.is_file() and path.stat().st_size > 0 for path in chart_paths)}/{len(CHARTS)}",
        f"Tables present: {sum(path.is_file() and path.stat().st_size > 0 for path in table_paths)}/{len(TABLES)}",
        f"Notebook code cells: {len(code_cells)}; all executed: "
        f"{bool(code_cells) and all(cell.execution_count is not None for cell in code_cells)}",
        "Difference-in-Differences performed: No",
        "CUPED performed: No",
        f"Source hashes unchanged: {hashes_unchanged}",
        "",
        "CHECKS",
        *[f"- PASS: {check}" for check in checks],
    ]
    if errors:
        lines.extend(["", "ERRORS", *[f"- {error}" for error in errors]])
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if errors:
        raise SystemExit(f"Validation failed; see {report_path}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
