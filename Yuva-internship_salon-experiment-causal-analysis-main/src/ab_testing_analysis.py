"""Exploratory and outlet-aware analysis of the simulated discount experiment."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import t as student_t
from scipy.stats import ttest_ind


APPOINTMENT_FILE = "salon_appointments_cleaned.csv"
OUTLET_FILE = "salon_outlets_cleaned.csv"
PRE_PERIOD = "pre_experiment"
EXPERIMENT_PERIOD = "experiment"
GROUP_ORDER = ["control", "treatment"]
STATUS_ORDER = ["completed", "cancelled", "no_show"]
CHUNK_SIZE = 25_000
TREATMENT_DISCOUNTS = {5.0, 10.0, 15.0}

REQUIRED_COLUMNS = [
    "appointment_id", "appointment_date", "appointment_status", "customer_id",
    "customer_age", "service_revenue", "product_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost", "estimated_profit",
    "experiment_group", "treatment_applied", "discount_percentage",
    "experiment_period", "outlet_id", "outlet_name",
]


def load_inputs(project_root: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    root = project_root or Path(__file__).resolve().parents[1]
    processed = root / "data" / "processed"
    appointment_path = processed / APPOINTMENT_FILE
    outlet_path = processed / OUTLET_FILE
    for path in (appointment_path, outlet_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required cleaned input is missing: {path}")
    frame = pd.read_csv(
        appointment_path,
        usecols=REQUIRED_COLUMNS,
        dtype={
            "appointment_id": "string", "customer_id": "string",
            "appointment_status": "category", "experiment_group": "category",
            "experiment_period": "category", "outlet_id": "string",
            "outlet_name": "category", "treatment_applied": "bool",
        },
        parse_dates=["appointment_date"],
    )
    outlets = pd.read_csv(
        outlet_path,
        dtype={"outlet_id": "string", "experiment_group": "category"},
    )
    return frame, outlets


def _welch_comparison(
    treatment: np.ndarray, control: np.ndarray, outcome_name: str, method: str,
) -> dict:
    treatment = np.asarray(treatment, dtype=float)
    control = np.asarray(control, dtype=float)
    n_t, n_c = len(treatment), len(control)
    mean_t, mean_c = float(treatment.mean()), float(control.mean())
    var_t, var_c = float(treatment.var(ddof=1)), float(control.var(ddof=1))
    difference = mean_t - mean_c
    term_t, term_c = var_t / n_t, var_c / n_c
    standard_error = float(np.sqrt(term_t + term_c))
    denominator = term_t**2 / (n_t - 1) + term_c**2 / (n_c - 1)
    degrees_freedom = float((term_t + term_c) ** 2 / denominator)
    critical = float(student_t.ppf(0.975, degrees_freedom))
    test_statistic = difference / standard_error if standard_error else 0.0
    p_value = float(2 * student_t.sf(abs(test_statistic), degrees_freedom))
    return {
        "outcome": outcome_name,
        "method": method,
        "treatment_mean": mean_t,
        "control_mean": mean_c,
        "difference_treatment_minus_control": difference,
        "relative_difference_percent": (
            100 * difference / mean_c if mean_c else np.nan
        ),
        "standard_error": standard_error,
        "degrees_of_freedom": degrees_freedom,
        "confidence_level": 0.95,
        "ci_lower": difference - critical * standard_error,
        "ci_upper": difference + critical * standard_error,
        "test_statistic": test_statistic,
        "p_value": p_value,
        "treatment_n": n_t,
        "control_n": n_c,
    }


def _exact_balanced_randomization_p(
    outlet_table: pd.DataFrame,
    outcome: str,
    treatment_outlet_ids: set[str],
) -> dict:
    """Enumerate all balanced 11-of-22 assignments under a sharp-null scheme."""
    ordered = outlet_table.sort_values("outlet_id").reset_index(drop=True)
    values = ordered[outcome].to_numpy(dtype=float)
    ids = ordered["outlet_id"].astype(str).to_numpy()
    observed_mask = np.isin(ids, list(treatment_outlet_ids))
    n_treatment = int(observed_mask.sum())
    observed = float(values[observed_mask].mean() - values[~observed_mask].mean())
    total = float(values.sum())
    tolerance = 1e-12 * max(1.0, abs(observed))
    extreme = 0
    assignments = 0
    indices = range(len(values))
    for chosen in combinations(indices, n_treatment):
        treatment_sum = sum(values[index] for index in chosen)
        candidate = (
            treatment_sum / n_treatment
            - (total - treatment_sum) / (len(values) - n_treatment)
        )
        assignments += 1
        if abs(candidate) >= abs(observed) - tolerance:
            extreme += 1
    return {
        "outcome": outcome,
        "method": "Exact balanced outlet randomization (sharp-null test)",
        "difference_treatment_minus_control": observed,
        "p_value": extreme / assignments,
        "assignments_enumerated": assignments,
        "treatment_n": n_treatment,
        "control_n": len(values) - n_treatment,
    }


def _write_table(frame: pd.DataFrame, tables_dir: Path, filename: str) -> pd.DataFrame:
    frame.to_csv(tables_dir / filename, index=False)
    return frame


def _save_figure(fig: plt.Figure, output_dir: Path, filename: str) -> str:
    fig.tight_layout()
    fig.savefig(output_dir / filename, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return filename


def _markdown_table(frame: pd.DataFrame, max_rows: int = 24) -> str:
    shown = frame.head(max_rows)
    headers = [str(column) for column in shown.columns]
    rows = ["| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |"]
    for row in shown.itertuples(index=False, name=None):
        cells = []
        for value in row:
            if pd.isna(value):
                text = ""
            elif isinstance(value, (float, np.floating)):
                text = f"{value:,.3f}"
            elif isinstance(value, (int, np.integer)):
                text = f"{value:,}"
            else:
                text = str(value)
            cells.append(text.replace("|", "\\|"))
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join(rows)


def _effect_size(treatment: np.ndarray, control: np.ndarray) -> dict:
    treatment = np.asarray(treatment, dtype=float)
    control = np.asarray(control, dtype=float)
    n_t, n_c = len(treatment), len(control)
    degrees_freedom = n_t + n_c - 2
    pooled_sd = np.sqrt(
        ((n_t - 1) * treatment.var(ddof=1) + (n_c - 1) * control.var(ddof=1))
        / degrees_freedom
    )
    cohens_d = float((treatment.mean() - control.mean()) / pooled_sd)
    correction = 1 - 3 / (4 * degrees_freedom - 1)
    return {
        "effect_size": "Hedges' g (outlet mean revenue per appointment)",
        "value": cohens_d * correction,
        "cohens_d_before_correction": cohens_d,
        "pooled_outlet_sd": float(pooled_sd),
        "degrees_of_freedom": degrees_freedom,
        "note": "Standardized descriptive outlet-level difference; not a causal effect.",
    }


def run_analysis(project_root: Path | None = None) -> dict:
    root = project_root or Path(__file__).resolve().parents[1]
    output_dir = root / "outputs" / "ab_testing"
    tables_dir = output_dir / "tables"
    report_path = root / "reports" / "ab_testing_results.md"
    output_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    appointments, outlets = load_inputs(root)
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(appointments.columns))
    if missing_columns:
        raise ValueError(f"Required outcome/assignment columns are missing: {missing_columns}")
    valid_groups = {"control", "treatment"}
    if set(appointments["experiment_group"].dropna().astype(str)) != valid_groups:
        raise ValueError("Unexpected treatment/control group values.")
    if set(appointments["experiment_period"].dropna().astype(str)) != {
        "pre_experiment", "experiment",
    }:
        raise ValueError("Unexpected experiment_period values.")
    if appointments["appointment_date"].isna().any():
        raise ValueError("Invalid appointment dates are present in cleaned inputs.")

    outlet_assignment = outlets.set_index("outlet_id")["experiment_group"].astype(str).to_dict()
    if len(outlets) != 22 or outlets["outlet_id"].nunique() != 22:
        raise ValueError("Expected 22 uniquely identified outlets.")
    if outlets["experiment_group"].astype(str).value_counts().to_dict() != {
        "control": 11, "treatment": 11,
    }:
        raise ValueError("Expected 11 control and 11 treatment outlets.")
    if appointments["outlet_id"].map(outlet_assignment).ne(
        appointments["experiment_group"].astype(str)
    ).any():
        raise ValueError("Appointment group does not match its outlet assignment.")
    expected_treatment = (
        appointments["outlet_id"].map(outlet_assignment).eq("treatment")
        & appointments["experiment_period"].astype(str).eq(EXPERIMENT_PERIOD)
    )
    if appointments["treatment_applied"].ne(expected_treatment).any():
        raise ValueError("treatment_applied does not match outlet assignment and period.")

    experiment = appointments.loc[
        appointments["experiment_period"].astype(str).eq(EXPERIMENT_PERIOD)
    ].copy()
    pre = appointments.loc[
        appointments["experiment_period"].astype(str).eq(PRE_PERIOD)
    ].copy()
    date_ranges = appointments.groupby(
        appointments["experiment_period"].astype(str)
    )["appointment_date"].agg(["min", "max"])

    rows = []
    for group in GROUP_ORDER:
        frame = experiment.loc[experiment["experiment_group"].astype(str).eq(group)]
        counts = frame["appointment_status"].astype(str).value_counts()
        rows.append({
            "experiment_group": group,
            "outlet_count": int(outlets["experiment_group"].astype(str).eq(group).sum()),
            "appointment_count": len(frame),
            "mean_revenue_per_appointment": frame["total_revenue"].mean(),
            "median_revenue_per_appointment": frame["total_revenue"].median(),
            "sd_revenue_per_appointment": frame["total_revenue"].std(ddof=1),
            "min_revenue_per_appointment": frame["total_revenue"].min(),
            "max_revenue_per_appointment": frame["total_revenue"].max(),
            "total_revenue": frame["total_revenue"].sum(),
            "average_estimated_profit_per_appointment": frame["estimated_profit"].mean(),
            "total_estimated_profit": frame["estimated_profit"].sum(),
            "completed_appointments": int(counts.get("completed", 0)),
            "completed_rate": counts.get("completed", 0) / len(frame),
            "cancelled_appointments": int(counts.get("cancelled", 0)),
            "cancellation_rate": counts.get("cancelled", 0) / len(frame),
            "no_show_appointments": int(counts.get("no_show", 0)),
            "no_show_rate": counts.get("no_show", 0) / len(frame),
            "average_service_revenue_per_appointment": frame["service_revenue"].mean(),
            "average_product_revenue_per_appointment": frame["product_revenue"].mean(),
            "identified_customer_appointments": int(frame["customer_id"].notna().sum()),
            "unique_identified_customers": int(frame["customer_id"].nunique()),
        })
    group_summary = pd.DataFrame(rows)

    # Naive appointment-level Welch comparison: exploratory only; ignores outlet clustering.
    treatment_rows = experiment.loc[
        experiment["experiment_group"].astype(str).eq("treatment")
    ]
    control_rows = experiment.loc[
        experiment["experiment_group"].astype(str).eq("control")
    ]
    naive_revenue = _welch_comparison(
        treatment_rows["total_revenue"].to_numpy(),
        control_rows["total_revenue"].to_numpy(),
        "total_revenue_per_appointment",
        "Naive appointment-level Welch comparison (exploratory; ignores clustering)",
    )
    naive_revenue["p_value"] = float(ttest_ind(
        treatment_rows["total_revenue"].to_numpy(),
        control_rows["total_revenue"].to_numpy(),
        equal_var=False, alternative="two-sided",
    ).pvalue)

    naive_profit = _welch_comparison(
        treatment_rows["estimated_profit"].to_numpy(),
        control_rows["estimated_profit"].to_numpy(),
        "estimated_profit_per_appointment",
        "Naive appointment-level Welch comparison (exploratory; ignores clustering)",
    )

    # One observation per outlet for cluster-aware inference; each outlet gets equal weight.
    experiment_outlet = (
        experiment.groupby(["outlet_id", "outlet_name", "experiment_group"],
                           observed=True, as_index=False)
        .agg(
            appointment_count=("appointment_id", "size"),
            total_revenue=("total_revenue", "sum"),
            total_estimated_profit=("estimated_profit", "sum"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.astype(str).eq("completed").sum())),
            cancelled_appointments=("appointment_status",
                                    lambda values: int(values.astype(str).eq("cancelled").sum())),
            no_show_appointments=("appointment_status",
                                  lambda values: int(values.astype(str).eq("no_show").sum())),
        )
    )
    experiment_outlet["revenue_per_appointment"] = (
        experiment_outlet["total_revenue"] / experiment_outlet["appointment_count"]
    )
    experiment_outlet["estimated_profit_per_appointment"] = (
        experiment_outlet["total_estimated_profit"] / experiment_outlet["appointment_count"]
    )
    for col, numerator in (
        ("completed_rate", "completed_appointments"),
        ("cancellation_rate", "cancelled_appointments"),
        ("no_show_rate", "no_show_appointments"),
    ):
        experiment_outlet[col] = (
            experiment_outlet[numerator] / experiment_outlet["appointment_count"]
        )

    outlet_treatment = experiment_outlet.loc[
        experiment_outlet["experiment_group"].astype(str).eq("treatment")
    ]
    outlet_control = experiment_outlet.loc[
        experiment_outlet["experiment_group"].astype(str).eq("control")
    ]
    cluster_revenue = _welch_comparison(
        outlet_treatment["revenue_per_appointment"].to_numpy(),
        outlet_control["revenue_per_appointment"].to_numpy(),
        "outlet_mean_revenue_per_appointment",
        "Outlet-level Welch comparison (11 independent outlets per group)",
    )
    cluster_profit = _welch_comparison(
        outlet_treatment["estimated_profit_per_appointment"].to_numpy(),
        outlet_control["estimated_profit_per_appointment"].to_numpy(),
        "outlet_mean_estimated_profit_per_appointment",
        "Outlet-level Welch comparison (11 independent outlets per group)",
    )
    outlet_ids_treatment = set(
        outlets.loc[outlets["experiment_group"].astype(str).eq("treatment"),
                    "outlet_id"].astype(str)
    )
    exact_revenue = _exact_balanced_randomization_p(
        experiment_outlet, "revenue_per_appointment", outlet_ids_treatment,
    )
    exact_profit = _exact_balanced_randomization_p(
        experiment_outlet, "estimated_profit_per_appointment", outlet_ids_treatment,
    )
    test_results = pd.DataFrame([
        naive_revenue, cluster_revenue, exact_revenue,
    ])
    profit_results = pd.DataFrame([
        naive_profit, cluster_profit, exact_profit,
    ])
    effect_size = pd.DataFrame([
        _effect_size(
            outlet_treatment["revenue_per_appointment"].to_numpy(),
            outlet_control["revenue_per_appointment"].to_numpy(),
        )
    ])

    # Pre-period outlet-level baseline balance; no balance significance tests.
    pre_outlet = (
        pre.groupby(["outlet_id", "outlet_name", "experiment_group"],
                    observed=True, as_index=False)
        .agg(
            appointment_count=("appointment_id", "size"),
            total_revenue=("total_revenue", "sum"),
            estimated_profit=("estimated_profit", "sum"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.astype(str).eq("completed").sum())),
            cancelled_appointments=("appointment_status",
                                    lambda values: int(values.astype(str).eq("cancelled").sum())),
            no_show_appointments=("appointment_status",
                                  lambda values: int(values.astype(str).eq("no_show").sum())),
            mean_customer_age=("customer_age", "mean"),
            known_customer_appointment_share=("customer_id",
                                              lambda values: values.notna().mean()),
        )
    )
    pre_outlet["revenue_per_appointment"] = (
        pre_outlet["total_revenue"] / pre_outlet["appointment_count"]
    )
    pre_outlet["estimated_profit_per_appointment"] = (
        pre_outlet["estimated_profit"] / pre_outlet["appointment_count"]
    )
    for col, numerator in (
        ("completed_rate", "completed_appointments"),
        ("cancellation_rate", "cancelled_appointments"),
        ("no_show_rate", "no_show_appointments"),
    ):
        pre_outlet[col] = pre_outlet[numerator] / pre_outlet["appointment_count"]
    pre_group_balance = (
        pre_outlet.groupby("experiment_group", observed=True, as_index=False)
        .agg(
            outlet_count=("outlet_id", "nunique"),
            appointment_count=("appointment_count", "sum"),
            mean_outlet_appointment_count=("appointment_count", "mean"),
            min_outlet_appointment_count=("appointment_count", "min"),
            max_outlet_appointment_count=("appointment_count", "max"),
            mean_outlet_revenue_per_appointment=("revenue_per_appointment", "mean"),
            pooled_revenue_per_appointment=("total_revenue", "sum"),
            mean_outlet_estimated_profit_per_appointment=(
                "estimated_profit_per_appointment", "mean",
            ),
            mean_completed_rate=("completed_rate", "mean"),
            mean_cancellation_rate=("cancellation_rate", "mean"),
            mean_no_show_rate=("no_show_rate", "mean"),
            mean_customer_age=("mean_customer_age", "mean"),
            known_customer_appointment_share=("known_customer_appointment_share", "mean"),
        )
    )
    pre_group_balance["pooled_revenue_per_appointment"] = (
        pre_group_balance["pooled_revenue_per_appointment"]
        / pre_group_balance["appointment_count"]
    )

    appointment_allocation = experiment["experiment_group"].astype(str).value_counts()
    assignment_check = pd.DataFrame([
        {
            "check": "Outlet allocation",
            "control_count": int(outlets["experiment_group"].astype(str).eq("control").sum()),
            "treatment_count": int(outlets["experiment_group"].astype(str).eq("treatment").sum()),
            "control_share": float(outlets["experiment_group"].astype(str).eq("control").mean()),
            "treatment_share": float(outlets["experiment_group"].astype(str).eq("treatment").mean()),
            "interpretation": "11/11 outlets; allocation is balanced.",
        },
        {
            "check": "Experiment-period appointment allocation",
            "control_count": int(appointment_allocation.get("control", 0)),
            "treatment_count": int(appointment_allocation.get("treatment", 0)),
            "control_share": float(appointment_allocation.get("control", 0) / len(experiment)),
            "treatment_share": float(appointment_allocation.get("treatment", 0) / len(experiment)),
            "interpretation": "Descriptive appointment split; not a customer-level SRM test.",
        },
    ])

    repeat_rows = []
    completed_known = experiment.loc[
        experiment["appointment_status"].astype(str).eq("completed")
        & experiment["customer_id"].notna()
    ]
    visits_by_customer = completed_known.groupby(
        ["experiment_group", "customer_id"], observed=True,
    ).size().rename("completed_appointments").reset_index()
    for group in GROUP_ORDER:
        group_visits = visits_by_customer.loc[
            visits_by_customer["experiment_group"].astype(str).eq(group)
        ]
        repeat_rows.append({
            "experiment_group": group,
            "identified_customers": len(group_visits),
            "customers_with_2plus_completed_appointments": int(
                group_visits["completed_appointments"].ge(2).sum()
            ),
            "completed_appointments_for_identified_customers": int(
                group_visits["completed_appointments"].sum()
            ),
            "note": "Missing customer IDs are excluded, not treated as identities.",
        })
    repeat_summary = pd.DataFrame(repeat_rows)

    tables = {
        "experiment_period_group_summary": group_summary,
        "revenue_test_results": test_results,
        "profit_comparison": profit_results,
        "outlet_level_experiment_results": experiment_outlet,
        "preperiod_outlet_balance": pre_outlet,
        "preperiod_group_balance": pre_group_balance,
        "assignment_and_allocation_checks": assignment_check,
        "effect_size": effect_size,
        "repeat_customer_patterns": repeat_summary,
    }
    tables_dir.mkdir(parents=True, exist_ok=True)
    filenames = {
        "experiment_period_group_summary": "experiment_period_group_summary.csv",
        "revenue_test_results": "revenue_test_results.csv",
        "profit_comparison": "profit_comparison.csv",
        "outlet_level_experiment_results": "outlet_level_experiment_results.csv",
        "preperiod_outlet_balance": "preperiod_outlet_balance.csv",
        "preperiod_group_balance": "preperiod_group_balance.csv",
        "assignment_and_allocation_checks": "assignment_and_allocation_checks.csv",
        "effect_size": "effect_size.csv",
        "repeat_customer_patterns": "repeat_customer_patterns.csv",
    }
    for name, frame in tables.items():
        _write_table(frame, tables_dir, filenames[name])

    chart_paths = []
    fig, axis = plt.subplots(figsize=(8, 5))
    sns.barplot(
        data=group_summary, x="experiment_group",
        y="mean_revenue_per_appointment", order=GROUP_ORDER, ax=axis,
    )
    axis.set(title="Experiment-period mean revenue per appointment (simulated)",
             xlabel="Outlet group", ylabel="Mean revenue per appointment (INR)")
    chart_paths.append(_save_figure(fig, output_dir, "group_revenue_comparison.png"))

    fig, axis = plt.subplots(figsize=(9, 5))
    sns.histplot(
        data=experiment, x="total_revenue", hue="experiment_group",
        hue_order=GROUP_ORDER, bins=45, element="step", stat="count",
        common_norm=False, ax=axis,
    )
    axis.set(title="Experiment-period appointment revenue distribution (simulated)",
             xlabel="Total revenue per appointment (INR)", ylabel="Appointments")
    chart_paths.append(_save_figure(fig, output_dir, "revenue_distribution.png"))

    fig, axis = plt.subplots(figsize=(12, 6))
    sns.stripplot(
        data=experiment_outlet, x="experiment_group", y="revenue_per_appointment",
        hue="experiment_group", order=GROUP_ORDER, hue_order=GROUP_ORDER,
        jitter=0.16, size=7, ax=axis, legend=False,
    )
    sns.pointplot(
        data=experiment_outlet, x="experiment_group", y="revenue_per_appointment",
        order=GROUP_ORDER, errorbar=None, markers="D", linestyles="",
        color="black", ax=axis,
    )
    axis.set(title="Outlet-level revenue per appointment (22 assignment units)",
             xlabel="Outlet group", ylabel="Outlet mean revenue per appointment (INR)")
    chart_paths.append(_save_figure(fig, output_dir, "outlet_level_revenue_comparison.png"))

    ci_data = pd.DataFrame([
        {
            "method": "Naive appointment-level",
            "difference": naive_revenue["difference_treatment_minus_control"],
            "lower": naive_revenue["ci_lower"], "upper": naive_revenue["ci_upper"],
        },
        {
            "method": "Outlet-level Welch",
            "difference": cluster_revenue["difference_treatment_minus_control"],
            "lower": cluster_revenue["ci_lower"], "upper": cluster_revenue["ci_upper"],
        },
    ])
    fig, axis = plt.subplots(figsize=(9, 5))
    y = np.arange(len(ci_data))
    axis.errorbar(
        ci_data["difference"], y,
        xerr=[
            ci_data["difference"] - ci_data["lower"],
            ci_data["upper"] - ci_data["difference"],
        ],
        fmt="o", capsize=5,
    )
    axis.axvline(0, color="black", linewidth=1, linestyle="--")
    axis.set_yticks(y, ci_data["method"])
    axis.set(title="Treatment minus control revenue difference with 95% CIs",
             xlabel="Difference in mean revenue per appointment (INR)", ylabel="")
    chart_paths.append(_save_figure(fig, output_dir, "revenue_confidence_intervals.png"))

    status_long = group_summary.melt(
        id_vars="experiment_group",
        value_vars=["completed_rate", "cancellation_rate", "no_show_rate"],
        var_name="status_rate", value_name="rate",
    )
    fig, axis = plt.subplots(figsize=(9, 5))
    sns.barplot(
        data=status_long, x="status_rate", y="rate",
        hue="experiment_group", hue_order=GROUP_ORDER, ax=axis,
    )
    axis.set(title="Appointment status rates by group (descriptive)",
             xlabel="Status rate", ylabel="Share of appointments")
    axis.set_xticks(range(3), ["Completed", "Cancelled", "No-show"])
    chart_paths.append(_save_figure(fig, output_dir, "appointment_status_comparison.png"))

    profit_ci = pd.DataFrame([
        {
            "method": "Naive appointment-level",
            "difference": naive_profit["difference_treatment_minus_control"],
            "lower": naive_profit["ci_lower"], "upper": naive_profit["ci_upper"],
        },
        {
            "method": "Outlet-level Welch",
            "difference": cluster_profit["difference_treatment_minus_control"],
            "lower": cluster_profit["ci_lower"], "upper": cluster_profit["ci_upper"],
        },
    ])
    fig, axis = plt.subplots(figsize=(9, 5))
    y = np.arange(len(profit_ci))
    axis.errorbar(
        profit_ci["difference"], y,
        xerr=[
            profit_ci["difference"] - profit_ci["lower"],
            profit_ci["upper"] - profit_ci["difference"],
        ],
        fmt="o", capsize=5, color="#548235",
    )
    axis.axvline(0, color="black", linewidth=1, linestyle="--")
    axis.set_yticks(y, profit_ci["method"])
    axis.set(title="Treatment minus control estimated profit per appointment",
             xlabel="Difference (INR)", ylabel="")
    chart_paths.append(_save_figure(fig, output_dir, "estimated_profit_comparison.png"))

    # A concise result interpretation, explicitly limited to simulated observations.
    treatment_summary = group_summary.set_index("experiment_group").loc["treatment"]
    control_summary = group_summary.set_index("experiment_group").loc["control"]
    relative_diff = naive_revenue["relative_difference_percent"]
    ci_crosses_zero = cluster_revenue["ci_lower"] <= 0 <= cluster_revenue["ci_upper"]
    report = [
        "# A/B Testing and Statistical Analysis",
        "",
        "> **SYNTHETIC / SIMULATED RESULTS ONLY.** These comparisons are generated "
        "practice data, not evidence about actual salon outlets or customers.",
        "",
        "## Scope and metric",
        "",
        "The primary comparison uses only the simulated experiment period "
        "(2025-07-01 through 2025-12-31). The primary metric follows the approved "
        "design: mean `total_revenue` per appointment. Cancelled and no-show records "
        "remain in the denominator and have zero recorded revenue. The analysis does "
        "not alter raw or cleaned files.",
        "",
        "H0: the discount has no effect on average revenue per appointment. "
        "H1: it changes average revenue per appointment. The comparison is two-sided "
        "at alpha 0.05.",
        "",
        "## Experiment-period descriptive results",
        "",
        _markdown_table(group_summary[[
            "experiment_group", "outlet_count", "appointment_count",
            "mean_revenue_per_appointment", "median_revenue_per_appointment",
            "sd_revenue_per_appointment", "min_revenue_per_appointment",
            "max_revenue_per_appointment", "total_revenue",
            "average_estimated_profit_per_appointment", "completed_rate",
            "cancellation_rate", "no_show_rate",
        ]]),
        "",
        f"- Treatment: {int(treatment_summary['appointment_count']):,} appointments "
        f"across {int(treatment_summary['outlet_count'])} outlets; pooled mean "
        f"revenue per appointment INR {treatment_summary['mean_revenue_per_appointment']:,.2f}.",
        f"- Control: {int(control_summary['appointment_count']):,} appointments "
        f"across {int(control_summary['outlet_count'])} outlets; pooled mean "
        f"revenue per appointment INR {control_summary['mean_revenue_per_appointment']:,.2f}.",
        f"- Pooled appointment-level mean difference (treatment - control): "
        f"INR {naive_revenue['difference_treatment_minus_control']:,.2f} "
        f"({relative_diff:,.2f}% of the control mean).",
        "",
        "## Naive appointment-level comparison",
        "",
        f"- Difference: INR {naive_revenue['difference_treatment_minus_control']:,.2f}.",
        f"- 95% Welch confidence interval: "
        f"[INR {naive_revenue['ci_lower']:,.2f}, INR {naive_revenue['ci_upper']:,.2f}].",
        f"- Two-sided p-value: {naive_revenue['p_value']:.6g}.",
        "- This exploratory calculation treats appointment rows as independent. "
        "That assumption is not appropriate for definitive inference because all "
        "appointments at an outlet share the same assignment.",
        "",
        "## Outlet-level, cluster-aware comparison",
        "",
        "The primary cluster-aware summaries first calculate revenue per appointment "
        "within each outlet, then give each outlet equal weight. A Welch comparison of "
        "the 11 outlet means per group provides a small-sample approximate interval "
        "and p-value. An exact balanced randomization test enumerates every possible "
        "11-of-22 outlet assignment and tests the sharp null using the equal-weight "
        "outlet-mean difference. The exact test relies on the generator's balanced "
        "random assignment mechanism and no-interference/sharp-null assumptions.",
        "",
        f"- Outlet-mean difference (treatment - control): "
        f"INR {cluster_revenue['difference_treatment_minus_control']:,.2f}.",
        f"- Outlet-level Welch 95% CI: "
        f"[INR {cluster_revenue['ci_lower']:,.2f}, INR {cluster_revenue['ci_upper']:,.2f}].",
        f"- Outlet-level Welch two-sided p-value: {cluster_revenue['p_value']:.6g}.",
        f"- Exact balanced-assignment randomization p-value: {exact_revenue['p_value']:.6g} "
        f"({exact_revenue['assignments_enumerated']:,} assignments enumerated).",
        f"- The outlet-level Welch interval {'includes' if ci_crosses_zero else 'does not include'} "
        "zero. With only 22 outlets, estimates and uncertainty remain sensitive to "
        "individual outlets; neither method establishes robust real-world causality.",
        "",
        "The pooled appointment-level and equal-outlet estimates use different "
        "weighting: the first weights outlets by their appointment volumes, while "
        "the outlet-level analysis weights each randomized outlet equally.",
        "",
        "## Effect size",
        "",
        f"The outlet-level Hedges' g is **{effect_size.iloc[0]['value']:.3f}** "
        f"(Cohen's d before small-sample correction: "
        f"{effect_size.iloc[0]['cohens_d_before_correction']:.3f}). It standardizes "
        "the difference in outlet-average revenue per appointment by the pooled "
        "between-outlet standard deviation. The monetary difference is more directly "
        "business-interpretable. Statistical significance, if observed, would not "
        "by itself establish that a change is practically worthwhile. Practical "
        "business significance cannot be determined here because no minimum "
        "business-relevant effect or implementation-cost threshold was specified.",
        "",
        "## Estimated profit comparison",
        "",
        _markdown_table(profit_results[[
            "method", "treatment_mean", "control_mean",
            "difference_treatment_minus_control", "ci_lower", "ci_upper", "p_value",
        ]]),
        "",
        "Profit is not treated as revenue. These `estimated_profit` values subtract "
        "simulated estimated service and product costs. Consider the outlet-level "
        "estimate and interval rather than relying on the naive appointment-level "
        "p-value; this synthetic analysis does not prove a meaningful profit change.",
        "",
        "## Randomization and pre-period balance",
        "",
        _markdown_table(pre_group_balance),
        "",
        f"The outlet assignment is 11/11. In the experiment-period appointment rows, "
        f"control has {int(appointment_allocation.get('control', 0)):,} "
        f"({100 * appointment_allocation.get('control', 0) / len(experiment):.2f}%) "
        f"and treatment has {int(appointment_allocation.get('treatment', 0)):,} "
        f"({100 * appointment_allocation.get('treatment', 0) / len(experiment):.2f}%). "
        "This appointment split reflects outlet size and is not a customer-level "
        "sample-ratio-mismatch test.",
        "",
        "The pre-period outlet details are in `preperiod_outlet_balance.csv`. "
        "Group balance summaries are descriptive and are not balance hypothesis tests.",
        "",
        "## Secondary outcomes and customer IDs",
        "",
        _markdown_table(group_summary[[
            "experiment_group", "average_service_revenue_per_appointment",
            "average_product_revenue_per_appointment",
            "average_estimated_profit_per_appointment", "completed_rate",
            "cancellation_rate", "no_show_rate", "identified_customer_appointments",
            "unique_identified_customers",
        ]]),
        "",
        _markdown_table(repeat_summary),
        "",
        "Walk-in rows with missing customer IDs are not counted as separate customers. "
        "Repeat-visit results describe only identified synthetic IDs and are secondary.",
        "",
        "## Interpretation",
        "",
        f"1. Higher pooled mean: **{naive_revenue['treatment_mean'] > naive_revenue['control_mean'] and 'treatment' or 'control'}**.",
        f"2. Pooled difference: **INR {naive_revenue['difference_treatment_minus_control']:,.2f}** per appointment; "
        f"outlet-equal-weight difference: **INR {cluster_revenue['difference_treatment_minus_control']:,.2f}**.",
        f"3. Naive appointment-level comparison is "
        f"{'statistically significant' if naive_revenue['p_value'] < 0.05 else 'not statistically significant'} "
        f"at 0.05 (p={naive_revenue['p_value']:.6g}); it ignores clustering.",
        f"4. The outlet-level Welch interval "
        f"{'includes' if ci_crosses_zero else 'does not include'} zero; see the exact "
        "randomization p-value and small-cluster caveats above.",
        f"5. Outlet-level Welch is "
        f"{'statistically significant' if cluster_revenue['p_value'] < 0.05 else 'not statistically significant'} "
        f"at 0.05 (p={cluster_revenue['p_value']:.6g}); exact randomization p="
        f"{exact_revenue['p_value']:.6g}. These are tests of the simulated assignment only.",
        f"6. Outlet-level estimated profit difference: INR "
        f"{cluster_profit['difference_treatment_minus_control']:,.2f} per appointment "
        f"(95% CI INR {cluster_profit['ci_lower']:,.2f} to "
        f"INR {cluster_profit['ci_upper']:,.2f}; p={exact_profit['p_value']:.6g} "
        "for exact randomization). This is not proof of a meaningful profit improvement.",
        "7. Major limitations: synthetic outcomes and assignment, only 22 clusters, "
        "few outlets per arm, heterogeneous discount levels, possible cross-outlet "
        "spillovers, incomplete customer IDs, and a generated outcome model without "
        "demand response.",
        "",
        "## Limitations and methods not performed",
        "",
        "The exact balanced randomization p-value assumes the seeded balanced outlet "
        "assignment represents the randomization mechanism and tests a sharp null. "
        "The outlet-level Welch interval assumes independent outlet means and uses "
        "a small-sample t approximation; only 11 outlets are available per group. "
        "The naive appointment comparison is not definitive. Synthetic results are "
        "not actual business evidence. No Difference-in-Differences or CUPED analysis "
        "was performed.",
        "",
        "## Charts",
        "",
        *[f"- `../outputs/ab_testing/{name}`" for name in chart_paths],
    ]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    results = {
        **tables,
        "naive_revenue": naive_revenue,
        "cluster_revenue": cluster_revenue,
        "exact_revenue": exact_revenue,
        "naive_profit": naive_profit,
        "cluster_profit": cluster_profit,
        "exact_profit": exact_profit,
        "chart_paths": chart_paths,
        "report_path": report_path,
        "output_dir": output_dir,
        "pre_period_date_range": date_ranges.loc[PRE_PERIOD],
        "experiment_date_range": date_ranges.loc[EXPERIMENT_PERIOD],
    }
    print(
        f"Analysis complete: {len(tables)} tables, {len(chart_paths)} charts; "
        f"cluster-exact p={exact_revenue['p_value']:.6g}."
    )
    print(f"Results: {report_path}")
    return results


if __name__ == "__main__":
    run_analysis()
