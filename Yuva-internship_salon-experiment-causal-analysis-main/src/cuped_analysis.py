"""Customer-level CUPED diagnostics and outlet-aware CUPED sensitivity."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t as student_t


PRE_START = pd.Timestamp("2025-01-01")
PRE_END = pd.Timestamp("2025-06-30")
EXPERIMENT_START = pd.Timestamp("2025-07-01")
EXPERIMENT_END = pd.Timestamp("2025-12-31")
REQUIRED_COLUMNS = [
    "appointment_id", "appointment_date", "appointment_status", "customer_id",
    "total_revenue", "estimated_profit", "outlet_id", "outlet_name",
    "experiment_group", "experiment_period", "treatment_applied",
    "discount_percentage",
]
CHARTS = [
    "customer_pre_vs_post_revenue.png",
    "customer_revenue_distribution_before.png",
    "customer_revenue_distribution_after.png",
    "variance_comparison.png",
    "outlet_effect_unadjusted_vs_cuped.png",
    "outlet_treatment_control_adjusted_revenue.png",
]
TABLES = [
    "customer_level_cuped_records.csv",
    "customer_population_summary.csv",
    "customer_baseline_summary.csv",
    "customer_group_effects_descriptive.csv",
    "customer_assignment_diagnostics.csv",
    "missing_id_appointment_summary.csv",
    "outlet_period_metrics.csv",
    "outlet_level_cuped_records.csv",
    "outlet_level_cuped_effects.csv",
    "variance_reduction_summary.csv",
]
COLORS = {"control": "#4472C4", "treatment": "#ED7D31"}


def load_appointments(project_root: Path | None = None) -> pd.DataFrame:
    root = project_root or Path(__file__).resolve().parents[1]
    path = root / "data" / "processed" / "salon_appointments_cleaned.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Required cleaned dataset is missing: {path}")
    frame = pd.read_csv(
        path,
        usecols=REQUIRED_COLUMNS,
        dtype={
            "appointment_id": "string", "customer_id": "string",
            "outlet_id": "string", "outlet_name": "string",
            "experiment_group": "string", "experiment_period": "string",
            "appointment_status": "string",
        },
        parse_dates=["appointment_date"],
    )
    if frame["appointment_date"].isna().any():
        raise ValueError("Invalid appointment dates are present.")
    if frame["appointment_id"].duplicated().any():
        raise ValueError("Appointment IDs are not unique.")
    return frame


def prepare_periods(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    date = result["appointment_date"]
    result["period"] = np.select(
        [date.between(PRE_START, PRE_END), date.between(EXPERIMENT_START, EXPERIMENT_END)],
        ["pre", "experiment"],
        default="outside",
    )
    if result["period"].eq("outside").any():
        raise ValueError("Records outside the specified pre/experiment dates were found.")
    expected_period = result["period"].map({"pre": "pre_experiment", "experiment": "experiment"})
    if not result["experiment_period"].eq(expected_period).all():
        raise ValueError("Date-derived period disagrees with experiment_period.")
    if not result["experiment_group"].isin(["treatment", "control"]).all():
        raise ValueError("Unexpected treatment/control assignment.")
    assignment_count = result.groupby("outlet_id")["experiment_group"].nunique()
    if result["outlet_id"].nunique() != 22 or not assignment_count.eq(1).all():
        raise ValueError("Expected 22 outlets with a fixed assignment per outlet.")
    outlet_groups = result.groupby("outlet_id")["experiment_group"].first()
    if outlet_groups.value_counts().to_dict() != {"control": 11, "treatment": 11}:
        raise ValueError("Expected 11 treatment and 11 control outlets.")
    expected_treatment = (
        result["experiment_group"].eq("treatment")
        & result["period"].eq("experiment")
    )
    if not result["treatment_applied"].fillna(False).eq(expected_treatment).all():
        raise ValueError("Treatment flags do not match the existing outlet assignments.")
    if not result.loc[
        result["appointment_status"].isin(["cancelled", "no_show"]), "total_revenue"
    ].eq(0).all():
        raise ValueError("Cancelled/no-show appointments are expected to have zero revenue.")
    return result


def _customer_data(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    known = frame.loc[frame["customer_id"].notna()].copy()
    assignments = (
        known.groupby("customer_id")["experiment_group"]
        .agg(lambda values: tuple(sorted(set(values))))
        .rename("assignment_values")
    )
    assignment_summary = (
        known.groupby("customer_id")
        .agg(
            outlets_visited=("outlet_id", "nunique"),
            appointment_count=("appointment_id", "size"),
        )
    )
    pre = (
        known.loc[known["period"].eq("pre")]
        .groupby("customer_id")
        .agg(
            pre_revenue=("total_revenue", "sum"),
            pre_visit_count=("appointment_id", "size"),
        )
    )
    post = (
        known.loc[known["period"].eq("experiment")]
        .groupby("customer_id")
        .agg(
            experiment_revenue=("total_revenue", "sum"),
            experiment_visit_count=("appointment_id", "size"),
        )
    )
    customer = (
        pd.concat([assignments, assignment_summary, pre, post], axis=1)
        .fillna({
            "pre_revenue": 0.0, "pre_visit_count": 0,
            "experiment_revenue": 0.0, "experiment_visit_count": 0,
        })
        .reset_index()
    )
    customer["pre_visit_count"] = customer["pre_visit_count"].astype(int)
    customer["experiment_visit_count"] = customer["experiment_visit_count"].astype(int)
    customer["assignment_consistent"] = customer["assignment_values"].map(len).eq(1)
    customer["experiment_group"] = customer["assignment_values"].map(
        lambda values: values[0] if len(values) == 1 else "mixed"
    )
    customer["visits_multiple_outlets"] = customer["outlets_visited"].gt(1)
    customer["period_presence"] = np.select(
        [
            customer["pre_visit_count"].gt(0) & customer["experiment_visit_count"].gt(0),
            customer["pre_visit_count"].gt(0),
            customer["experiment_visit_count"].gt(0),
        ],
        ["both_periods", "pre_only", "experiment_only"],
        default="no_visits",
    )
    customer["cuped_eligible"] = (
        customer["pre_visit_count"].gt(0)
        & customer["assignment_consistent"]
    )
    customer["cuped_adjusted_experiment_revenue"] = np.nan
    eligible = customer.loc[customer["cuped_eligible"]]
    if len(eligible) < 2:
        raise ValueError("Fewer than two consistent baseline customers are eligible for CUPED.")
    x = eligible["pre_revenue"].to_numpy(dtype=float)
    y = eligible["experiment_revenue"].to_numpy(dtype=float)
    variance_x = float(np.var(x, ddof=1))
    if variance_x <= 0:
        raise ValueError("Pre-experiment customer revenue has zero variance.")
    theta = float(np.cov(y, x, ddof=1)[0, 1] / variance_x)
    adjusted = y - theta * (x - float(x.mean()))
    customer.loc[customer["cuped_eligible"], "cuped_adjusted_experiment_revenue"] = adjusted
    customer["cuped_theta"] = theta

    customer = customer.sort_values("customer_id").reset_index(drop=True)
    population = pd.DataFrame([
        {"population": "All unique customers with a nonmissing ID", "customer_count": len(customer)},
        {"population": "Customers present in both periods", "customer_count": int(customer["period_presence"].eq("both_periods").sum())},
        {"population": "Customers present only in pre-period", "customer_count": int(customer["period_presence"].eq("pre_only").sum())},
        {"population": "Customers present only in experiment period", "customer_count": int(customer["period_presence"].eq("experiment_only").sum())},
        {"population": "Customers visiting multiple outlets", "customer_count": int(customer["visits_multiple_outlets"].sum())},
        {"population": "Customers with treatment assignment inconsistent across visits", "customer_count": int((~customer["assignment_consistent"]).sum())},
        {"population": "CUPED-eligible baseline customers with consistent assignment", "customer_count": int(customer["cuped_eligible"].sum())},
        {"population": "Known customers excluded from customer-level CUPED", "customer_count": int((~customer["cuped_eligible"]).sum())},
    ])
    return customer, population


def _customer_summaries(
    customers: pd.DataFrame, frame: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    eligible = customers.loc[customers["cuped_eligible"]].copy()
    x = eligible["pre_revenue"].to_numpy(dtype=float)
    y = eligible["experiment_revenue"].to_numpy(dtype=float)
    adjusted = eligible["cuped_adjusted_experiment_revenue"].to_numpy(dtype=float)
    theta = float(eligible["cuped_theta"].iloc[0])
    formula_check = y - theta * (x - x.mean())
    if not np.allclose(adjusted, formula_check, rtol=0, atol=1e-10):
        raise ValueError("Customer-level CUPED outcome does not match the formula.")
    original_variance = float(np.var(y, ddof=1))
    adjusted_variance = float(np.var(adjusted, ddof=1))
    variance_reduction = (
        100 * (original_variance - adjusted_variance) / original_variance
        if original_variance > 0 else np.nan
    )
    baseline = pd.DataFrame([
        {
            "metric": "Pre-experiment revenue per eligible customer",
            "mean": float(x.mean()), "variance": float(np.var(x, ddof=1)),
            "standard_deviation": float(np.std(x, ddof=1)),
        },
        {
            "metric": "Experiment-period revenue per eligible customer",
            "mean": float(y.mean()), "variance": original_variance,
            "standard_deviation": float(np.std(y, ddof=1)),
        },
        {
            "metric": "CUPED-adjusted experiment revenue per eligible customer",
            "mean": float(adjusted.mean()), "variance": adjusted_variance,
            "standard_deviation": float(np.std(adjusted, ddof=1)),
        },
    ])
    baseline["pre_post_correlation"] = np.nan
    baseline.loc[0, "pre_post_correlation"] = float(np.corrcoef(x, y)[0, 1])
    customer_variance = {
        "analysis_level": "Customer-level baseline cohort (descriptive)",
        "eligible_units": len(eligible),
        "theta": theta,
        "original_outcome_variance": original_variance,
        "adjusted_outcome_variance": adjusted_variance,
        "absolute_variance_reduction": original_variance - adjusted_variance,
        "variance_reduction_percent": variance_reduction,
        "formula_max_abs_error": float(np.max(np.abs(adjusted - formula_check))),
        "pre_post_correlation": float(np.corrcoef(x, y)[0, 1]),
    }

    group_rows = []
    for group in ("control", "treatment"):
        subset = eligible.loc[eligible["experiment_group"].eq(group)]
        if subset.empty:
            raise ValueError(f"No eligible baseline customers in {group}.")
        group_rows.append({
            "experiment_group": group,
            "eligible_customers": len(subset),
            "mean_pre_revenue_per_customer": subset["pre_revenue"].mean(),
            "mean_experiment_revenue_per_customer": subset["experiment_revenue"].mean(),
            "mean_cuped_adjusted_experiment_revenue_per_customer": (
                subset["cuped_adjusted_experiment_revenue"].mean()
            ),
        })
    customer_group = pd.DataFrame(group_rows)
    group_indexed = customer_group.set_index("experiment_group")
    customer_group_effects = pd.DataFrame([{
        "outcome": "Experiment-period revenue per eligible baseline customer",
        "treatment_eligible_customers": int(group_indexed.loc["treatment", "eligible_customers"]),
        "control_eligible_customers": int(group_indexed.loc["control", "eligible_customers"]),
        "treatment_unadjusted_mean": float(
            group_indexed.loc["treatment", "mean_experiment_revenue_per_customer"]
        ),
        "control_unadjusted_mean": float(
            group_indexed.loc["control", "mean_experiment_revenue_per_customer"]
        ),
        "treatment_adjusted_mean": float(
            group_indexed.loc[
                "treatment", "mean_cuped_adjusted_experiment_revenue_per_customer"
            ]
        ),
        "control_adjusted_mean": float(
            group_indexed.loc[
                "control", "mean_cuped_adjusted_experiment_revenue_per_customer"
            ]
        ),
        "unadjusted_treatment_minus_control": float(
            group_indexed.loc["treatment", "mean_experiment_revenue_per_customer"]
            - group_indexed.loc["control", "mean_experiment_revenue_per_customer"]
        ),
        "cuped_adjusted_treatment_minus_control": float(
            group_indexed.loc[
                "treatment", "mean_cuped_adjusted_experiment_revenue_per_customer"
            ]
            - group_indexed.loc[
                "control", "mean_cuped_adjusted_experiment_revenue_per_customer"
            ]
        ),
        "inference": "Descriptive only; customers are not independent randomized units.",
    }])
    missing_rows = []
    for period in ("pre", "experiment"):
        subset = frame.loc[frame["period"].eq(period)]
        missing_rows.append({
            "period": period,
            "appointments": len(subset),
            "appointments_without_customer_id": int(subset["customer_id"].isna().sum()),
            "appointments_with_customer_id": int(subset["customer_id"].notna().sum()),
            "missing_customer_id_share": float(subset["customer_id"].isna().mean()),
            "handling": "Excluded from customer-level CUPED; retained in outlet-level appointment metric.",
        })
    missing_summary = pd.DataFrame(missing_rows)
    return (
        baseline,
        pd.DataFrame([customer_variance]),
        customer_group_effects,
        missing_summary,
    )


def _outlet_level_cuped(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    status = frame["appointment_status"]
    outlet_period = (
        frame.assign(
            completed=status.eq("completed").astype(int),
            cancelled=status.eq("cancelled").astype(int),
            no_show=status.eq("no_show").astype(int),
        )
        .groupby(
            ["outlet_id", "outlet_name", "experiment_group", "period"],
            as_index=False,
            observed=True,
        )
        .agg(
            appointment_count=("appointment_id", "size"),
            total_revenue=("total_revenue", "sum"),
            total_estimated_profit=("estimated_profit", "sum"),
            completed_count=("completed", "sum"),
            cancelled_count=("cancelled", "sum"),
            no_show_count=("no_show", "sum"),
        )
    )
    outlet_period["revenue_per_appointment"] = (
        outlet_period["total_revenue"] / outlet_period["appointment_count"]
    )
    outlet_period["profit_per_appointment"] = (
        outlet_period["total_estimated_profit"] / outlet_period["appointment_count"]
    )
    for metric, numerator in (
        ("completed_rate", "completed_count"),
        ("cancellation_rate", "cancelled_count"),
        ("no_show_rate", "no_show_count"),
    ):
        outlet_period[metric] = outlet_period[numerator] / outlet_period["appointment_count"]

    wide = outlet_period.pivot(
        index=["outlet_id", "outlet_name", "experiment_group"],
        columns="period",
        values=["appointment_count", "revenue_per_appointment", "profit_per_appointment"],
    )
    wide.columns = [f"{value}_{period}" for value, period in wide.columns]
    outlets = wide.reset_index()
    x = outlets["revenue_per_appointment_pre"].to_numpy(dtype=float)
    y = outlets["revenue_per_appointment_experiment"].to_numpy(dtype=float)
    variance_x = float(np.var(x, ddof=1))
    if variance_x <= 0:
        raise ValueError("Outlet pre-period revenue per appointment has zero variance.")
    theta = float(np.cov(y, x, ddof=1)[0, 1] / variance_x)
    outlets["cuped_adjusted_revenue_per_appointment"] = (
        y - theta * (x - x.mean())
    )
    adjusted = outlets["cuped_adjusted_revenue_per_appointment"].to_numpy(dtype=float)
    check = y - theta * (x - x.mean())
    if not np.allclose(adjusted, check, rtol=0, atol=1e-10):
        raise ValueError("Outlet-level CUPED outcome does not match the formula.")

    original_variance = float(np.var(y, ddof=1))
    adjusted_variance = float(np.var(adjusted, ddof=1))
    variance_row = {
        "analysis_level": "Outlet-level revenue per appointment (cluster-aware sensitivity)",
        "eligible_units": len(outlets),
        "theta": theta,
        "original_outcome_variance": original_variance,
        "adjusted_outcome_variance": adjusted_variance,
        "absolute_variance_reduction": original_variance - adjusted_variance,
        "variance_reduction_percent": (
            100 * (original_variance - adjusted_variance) / original_variance
            if original_variance > 0 else np.nan
        ),
        "formula_max_abs_error": float(np.max(np.abs(adjusted - check))),
        "pre_post_correlation": float(np.corrcoef(x, y)[0, 1]),
    }
    effect_rows = []
    for outcome, label in (
        ("revenue_per_appointment_experiment", "Unadjusted post revenue per appointment"),
        ("cuped_adjusted_revenue_per_appointment", "CUPED-adjusted post revenue per appointment"),
    ):
        effect_rows.append({
            "outcome": label,
            **_welch_effect(outlets, outcome),
            "exact_randomization_p_value": _exact_balanced_p(outlets, outcome),
            "exact_randomization_assignments": 705432,
            "assignment_units": int(outlets["outlet_id"].nunique()),
            "treatment_outlets": int(outlets["experiment_group"].eq("treatment").sum()),
            "control_outlets": int(outlets["experiment_group"].eq("control").sum()),
            "note": "Welch CI/p use 11 outlets per group; exact test assumes balanced random assignment and sharp null.",
        })
    return outlet_period, outlets, (pd.DataFrame(effect_rows), variance_row)


def _welch_effect(outlets: pd.DataFrame, outcome: str) -> dict:
    treatment = outlets.loc[
        outlets["experiment_group"].eq("treatment"), outcome
    ].to_numpy(dtype=float)
    control = outlets.loc[
        outlets["experiment_group"].eq("control"), outcome
    ].to_numpy(dtype=float)
    n_t, n_c = len(treatment), len(control)
    mean_t, mean_c = float(treatment.mean()), float(control.mean())
    term_t = float(treatment.var(ddof=1)) / n_t
    term_c = float(control.var(ddof=1)) / n_c
    standard_error = float(np.sqrt(term_t + term_c))
    degrees_freedom = float(
        (term_t + term_c) ** 2
        / (term_t**2 / (n_t - 1) + term_c**2 / (n_c - 1))
    )
    estimate = mean_t - mean_c
    t_statistic = estimate / standard_error
    critical = float(student_t.ppf(0.975, degrees_freedom))
    return {
        "treatment_mean": mean_t,
        "control_mean": mean_c,
        "treatment_minus_control": estimate,
        "standard_error": standard_error,
        "ci_lower_95": estimate - critical * standard_error,
        "ci_upper_95": estimate + critical * standard_error,
        "p_value": float(2 * student_t.sf(abs(t_statistic), degrees_freedom)),
        "degrees_of_freedom": degrees_freedom,
    }


def _exact_balanced_p(outlets: pd.DataFrame, outcome: str) -> float:
    ordered = outlets.sort_values("outlet_id").reset_index(drop=True)
    values = ordered[outcome].to_numpy(dtype=float)
    treated = ordered["experiment_group"].eq("treatment").to_numpy()
    n_treated = int(treated.sum())
    observed = float(values[treated].mean() - values[~treated].mean())
    total = float(values.sum())
    tolerance = 1e-12 * max(1.0, abs(observed))
    extreme = 0
    assignments = 0
    indices = range(len(values))
    for selected in combinations(indices, n_treated):
        treatment_sum = float(values[list(selected)].sum())
        difference = (
            treatment_sum / n_treated
            - (total - treatment_sum) / (len(values) - n_treated)
        )
        assignments += 1
        if abs(difference) >= abs(observed) - tolerance:
            extreme += 1
    if assignments != 705432:
        raise ValueError(f"Expected 705,432 balanced assignments; found {assignments}.")
    return extreme / assignments


def _assignment_diagnostics(customers: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "diagnostic": "Unique nonmissing customer IDs",
            "count": len(customers),
            "interpretation": "Identified synthetic customer records only.",
        },
        {
            "diagnostic": "Customers visiting multiple outlets",
            "count": int(customers["visits_multiple_outlets"].sum()),
            "interpretation": "Includes multiple outlets within the same assigned group.",
        },
        {
            "diagnostic": "Customers whose treatment assignment changes across visits",
            "count": int((~customers["assignment_consistent"]).sum()),
            "interpretation": "Mixed treatment/control outlet assignments; not forced into one group.",
        },
        {
            "diagnostic": "Baseline customers excluded for inconsistent assignment",
            "count": int((customers["pre_visit_count"].gt(0) & ~customers["assignment_consistent"]).sum()),
            "interpretation": "Excluded from customer-level treatment/control CUPED comparison.",
        },
        {
            "diagnostic": "Experiment-only customers excluded from baseline CUPED cohort",
            "count": int(customers["period_presence"].eq("experiment_only").sum()),
            "interpretation": "No pre-period covariate; included in population counts but not CUPED fitting.",
        },
    ])


def _make_charts(
    customers: pd.DataFrame,
    variance: pd.DataFrame,
    effect: pd.DataFrame,
    outlets: pd.DataFrame,
    output_dir: Path,
) -> None:
    eligible = customers.loc[customers["cuped_eligible"]]
    theta = float(eligible["cuped_theta"].iloc[0])

    fig, axis = plt.subplots(figsize=(8, 6))
    for group, rows in eligible.groupby("experiment_group"):
        axis.scatter(
            rows["pre_revenue"], rows["experiment_revenue"],
            s=10, alpha=0.25, color=COLORS[group], label=group.title(),
        )
    max_value = float(max(eligible["pre_revenue"].max(), eligible["experiment_revenue"].max()))
    axis.plot([0, max_value], [0, max_value], color="black", linestyle="--", linewidth=1)
    axis.set(
        title="Customer pre-period vs experiment-period revenue (identified baseline cohort)",
        xlabel="Pre-period customer revenue (INR)",
        ylabel="Experiment-period customer revenue (INR)",
    )
    axis.legend(title="Consistent outlet assignment")
    fig.tight_layout()
    fig.savefig(output_dir / CHARTS[0], dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    axis.hist(eligible["experiment_revenue"], bins=50, color="#4472C4", alpha=0.8)
    axis.set(
        title="Customer experiment-period revenue before CUPED",
        xlabel="Revenue per identified baseline customer (INR)",
        ylabel="Customers",
    )
    fig.tight_layout()
    fig.savefig(output_dir / CHARTS[1], dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    axis.hist(
        eligible["cuped_adjusted_experiment_revenue"],
        bins=50, color="#70AD47", alpha=0.8,
    )
    axis.axvline(0, color="black", linewidth=0.8)
    axis.set(
        title="Customer experiment-period revenue after CUPED adjustment",
        xlabel="CUPED-adjusted revenue per identified baseline customer (INR)",
        ylabel="Customers",
    )
    fig.tight_layout()
    fig.savefig(output_dir / CHARTS[2], dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for axis, (_, row) in zip(axes, variance.iterrows()):
        axis.bar(
            ["Original", "CUPED-adjusted"],
            [row["original_outcome_variance"], row["adjusted_outcome_variance"]],
            color=["#A5A5A5", "#70AD47"],
        )
        axis.set_title(str(row["analysis_level"]).replace(" (cluster-aware sensitivity)", ""))
        axis.set_ylabel("Sample variance")
        axis.ticklabel_format(axis="y", style="sci", scilimits=(0, 0))
    fig.suptitle("Outcome variance before and after CUPED")
    fig.tight_layout()
    fig.savefig(output_dir / CHARTS[3], dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(9, 5))
    x_pos = np.arange(len(effect))
    estimate = effect["treatment_minus_control"].to_numpy(dtype=float)
    lower = effect["ci_lower_95"].to_numpy(dtype=float)
    upper = effect["ci_upper_95"].to_numpy(dtype=float)
    axis.errorbar(
        estimate, x_pos,
        xerr=[estimate - lower, upper - estimate],
        fmt="o", capsize=5, color="#548235",
    )
    axis.axvline(0, color="black", linestyle="--", linewidth=1)
    axis.set_yticks(x_pos, effect["outcome"])
    axis.set(
        title="Outlet-level unadjusted vs CUPED-adjusted treatment-control effects",
        xlabel="Difference in post revenue per appointment (INR)",
        ylabel="",
    )
    fig.tight_layout()
    fig.savefig(output_dir / CHARTS[4], dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    for group, rows in outlets.groupby("experiment_group"):
        x_pos = 0 if group == "control" else 1
        jitter = np.linspace(-0.09, 0.09, len(rows))
        axis.scatter(
            x_pos + jitter, rows["cuped_adjusted_revenue_per_appointment"],
            color=COLORS[group], alpha=0.8, label=group.title(),
        )
        axis.scatter(
            [x_pos], [rows["cuped_adjusted_revenue_per_appointment"].mean()],
            color="black", marker="D", s=65, zorder=4,
        )
    axis.set_xticks([0, 1], ["Control", "Treatment"])
    axis.set(
        title="Outlet-level CUPED-adjusted post revenue per appointment",
        ylabel="Adjusted revenue per appointment (INR)",
    )
    axis.legend(title="Group")
    fig.tight_layout()
    fig.savefig(output_dir / CHARTS[5], dpi=160, bbox_inches="tight")
    plt.close(fig)


def _report(
    root: Path,
    frame: pd.DataFrame,
    customers: pd.DataFrame,
    population: pd.DataFrame,
    baseline: pd.DataFrame,
    customer_variance: pd.DataFrame,
    customer_effect: pd.DataFrame,
    assignment: pd.DataFrame,
    missing: pd.DataFrame,
    outlet_variance: dict,
    outlet_effect: pd.DataFrame,
) -> Path:
    report_path = root / "reports" / "cuped_analysis_report.md"
    total_missing = int(frame["customer_id"].isna().sum())
    treatment_customer_effect = customer_effect.iloc[0]
    eligible_count = int(customers["cuped_eligible"].sum())
    all_id_count = int(customers["customer_id"].nunique())
    excluded_count = all_id_count - eligible_count
    customer_variance = customer_variance.iloc[0]
    outlet_effect_revenue = outlet_effect.loc[
        outlet_effect["outcome"].eq("CUPED-adjusted post revenue per appointment")
    ].iloc[0]
    unadjusted_outlet_effect = outlet_effect.loc[
        outlet_effect["outcome"].eq("Unadjusted post revenue per appointment")
    ].iloc[0]
    period_range = frame.groupby("period")["appointment_date"].agg(["min", "max", "count"])

    lines = [
        "# CUPED Variance Reduction Analysis",
        "",
        "> **SYNTHETIC / SIMULATED DATA ONLY.** The records and all results are generated for practice, not actual salon business evidence.",
        "",
        "## 1. CUPED in simple terms",
        "",
        "CUPED means **Controlled-experiment Using Pre-Experiment Data**. It uses a measurement from before treatment that predicts the later outcome to remove some predictable variation. Less outcome variation can make an estimate more precise, but CUPED does not automatically remove selection bias, time trends, spillovers, measurement errors, or a mismatch between the adjustment population and the target population.",
        "",
        "`Adjusted Outcome = Y - θ(X - mean(X))`, where `Y` is the experiment-period outcome, `X` is a pre-period covariate, and `θ = Covariance(Y, X) / Variance(X)`. If pre-period revenue predicts experiment-period revenue, this subtracts the part of `Y` associated with a customer's or outlet's unusually high/low baseline.",
        "",
        "## 2. Data periods and primary outcome",
        "",
        f"Only the cleaned appointment dataset was used. Pre-period: {period_range.loc['pre', 'min'].date()} through {period_range.loc['pre', 'max'].date()} ({int(period_range.loc['pre', 'count']):,} appointments). Experiment period: {period_range.loc['experiment', 'min'].date()} through {period_range.loc['experiment', 'max'].date()} ({int(period_range.loc['experiment', 'count']):,} appointments). Outlet assignments were kept unchanged at 11 treatment and 11 control.",
        "",
        "The approved primary metric is total revenue per appointment, including cancelled and no-show rows with zero revenue in the appointment denominator. Customer-level CUPED below uses **sum of revenue per identified customer**, so it is a different estimand and is not a substitute for the approved appointment-level primary metric.",
        "",
        "## 3. Customer population, eligibility, and exclusions",
        "",
        "Customer-level records are built from the union of nonmissing customer IDs in either period. Customers seen in only one period are kept in the audit table; missing-period revenue and visits are zero. CUPED is fit to baseline customers who had at least one pre-period appointment and whose visits all map to the same treatment/control assignment. Experiment-only IDs have no baseline covariate and are excluded from fitting. Customers visiting both treatment and control outlets have an inconsistent assignment and are flagged, not assigned to a single group.",
        "",
        _markdown_table(population),
        "",
        _markdown_table(assignment),
        "",
        _markdown_table(missing),
        "",
        f"Customer-level CUPED includes {eligible_count:,} of {all_id_count:,} unique identified customer IDs; {excluded_count:,} known IDs are excluded or flagged. There are {total_missing:,} appointment records with missing customer IDs across both periods. Missing-ID records remain included in the outlet-level appointment metric but cannot be identified for customer-level CUPED.",
        "",
        "The eligible population is not representative of all appointments: walk-ins without IDs are excluded; customers are weighted equally despite different visit counts; post-only customers are excluded because they lack a pre covariate; and inconsistent-assignment customers are excluded from customer treatment/control summaries. The CUPED baseline cohort also conditions on pre-period attendance and does not represent newly acquired post-period customers.",
        "",
        "## 4. Customer-level baseline statistics and CUPED",
        "",
        _markdown_table(baseline),
        "",
        f"Customer-level θ = **{customer_variance['theta']:.6f}**; the pre/post customer-revenue correlation is {customer_variance['pre_post_correlation']:.5f}. For this baseline cohort, original experiment-period outcome variance is **INR² {customer_variance['original_outcome_variance']:,.2f}** and adjusted variance is **INR² {customer_variance['adjusted_outcome_variance']:,.2f}**. Absolute variance reduction is INR² {customer_variance['absolute_variance_reduction']:,.2f}, or **{customer_variance['variance_reduction_percent']:.4f}%**. The formula was independently re-evaluated with maximum absolute error {customer_variance['formula_max_abs_error']:.3g}.",
        "",
        "The customer-level variance reduction is negligible at this precision, so it is not evidence of a practically useful CUPED gain. Variance reduction alone does not show that treatment caused an effect or that all appointments are represented.",
        "",
        "## 5. Customer-level group comparison (descriptive only)",
        "",
        _markdown_table(customer_effect),
        "",
        f"Unadjusted customer-level treatment-control difference is INR {treatment_customer_effect['unadjusted_treatment_minus_control']:,.2f}; after CUPED it is INR {treatment_customer_effect['cuped_adjusted_treatment_minus_control']:,.2f}. These are descriptive customer-total revenue differences. No customer-level p-value or confidence interval is reported because customers are not independently randomized; assignment is shared within only 22 outlets.",
        "",
        "## 6. Outlet-level CUPED and assignment-aware comparison",
        "",
        "To connect variance reduction to the primary appointment metric without treating customers as randomized, a separate sensitivity applies CUPED to each outlet's pre- and experiment-period revenue per appointment. θ is estimated across 22 outlets. The outcome is then compared across 11 treatment and 11 control outlets. Welch intervals/p-values use outlet-level observations; exact balanced randomization p-values enumerate all 705,432 11-of-22 assignments under a sharp-null assumption. With only 22 outlets these checks remain small-sample and assumption-sensitive; the Welch interval also does not account for uncertainty in the estimated θ.",
        "",
        _markdown_table(pd.DataFrame([outlet_variance])),
        "",
        _markdown_table(outlet_effect[[
            "outcome", "treatment_mean", "control_mean",
            "treatment_minus_control", "standard_error", "ci_lower_95",
            "ci_upper_95", "p_value", "exact_randomization_p_value",
            "assignment_units",
        ]]),
        "",
        f"Outlet-level unadjusted effect is INR {unadjusted_outlet_effect['treatment_minus_control']:,.2f} (95% CI INR {unadjusted_outlet_effect['ci_lower_95']:,.2f} to INR {unadjusted_outlet_effect['ci_upper_95']:,.2f}; p={unadjusted_outlet_effect['p_value']:.6g}). CUPED-adjusted effect is INR {outlet_effect_revenue['treatment_minus_control']:,.2f} (95% CI INR {outlet_effect_revenue['ci_lower_95']:,.2f} to INR {outlet_effect_revenue['ci_upper_95']:,.2f}; p={outlet_effect_revenue['p_value']:.6g}; exact randomization p={outlet_effect_revenue['exact_randomization_p_value']:.6g}). This outlet-level result is more aligned with the assignment unit, but CUPED does not fix a failed parallel-trends assumption or establish causal impact.",
        "",
        "## 7. Interpretation and limitations",
        "",
        f"1. Customer-level original outcome variance: INR² {customer_variance['original_outcome_variance']:,.2f}.",
        f"2. Customer-level CUPED-adjusted variance: INR² {customer_variance['adjusted_outcome_variance']:,.2f}.",
        f"3. Customer-level variance reduction: {customer_variance['variance_reduction_percent']:.4f}%.",
        f"4. Customer-level θ: {customer_variance['theta']:.6f}.",
        f"5. The customer-level treatment-control difference changed from INR {treatment_customer_effect['unadjusted_treatment_minus_control']:,.2f} to INR {treatment_customer_effect['cuped_adjusted_treatment_minus_control']:,.2f}; this is descriptive, not a valid customer-randomized effect.",
        f"6. Outlet-level standard error changed from INR {unadjusted_outlet_effect['standard_error']:,.2f} to INR {outlet_effect_revenue['standard_error']:,.2f}; it increased despite a {outlet_variance['variance_reduction_percent']:.2f}% reduction in across-outlet outcome variance. These results use 11 outlets per arm and are sensitive to small-cluster assumptions.",
        "7. Customer-level CUPED excludes missing IDs and experiment-only customers, excludes mixed-assignment customers from group comparisons, and weights customers rather than appointments.",
        "8. Effective independent assignment units are 22 outlets, not the number of customers or appointment records. Customers can share outlet-level treatment and may visit multiple outlets.",
        "9. These synthetic analyses do not establish real-world causal impact or prove that CUPED is beneficial for the business decision.",
        "",
        "Important remaining issues include only 22 outlets, unequal outlet sizes, heterogeneous treatment discounts, missing customer identities, possible cross-outlet spillovers, seasonality, baseline selection, and generated outcomes. The prior DiD analysis found a detectable pre-period trend difference; CUPED does not repair that parallel-trends concern. No raw or cleaned files were changed. No claim is made that CUPED proves causality.",
        "",
        "## Charts",
        "",
        *[f"- `../outputs/cuped/{name}`" for name in CHARTS],
        "",
        "No final project documentation or later analysis step is included.",
    ]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def _markdown_table(frame: pd.DataFrame) -> str:
    columns = list(frame.columns)
    lines = [
        "| " + " | ".join(str(column) for column in columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for values in frame.itertuples(index=False, name=None):
        cells = []
        for column, value in zip(columns, values):
            if pd.isna(value):
                text = ""
            elif isinstance(value, (float, np.floating)):
                text = f"{value:.3g}" if "p_value" in str(column).lower() else f"{value:,.3f}"
            elif isinstance(value, (int, np.integer)):
                text = f"{value:,}"
            else:
                text = str(value)
            cells.append(text.replace("|", "\\|"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run_analysis(project_root: Path | None = None) -> dict:
    root = project_root or Path(__file__).resolve().parents[1]
    output_dir = root / "outputs" / "cuped"
    tables_dir = output_dir / "tables"
    output_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    frame = prepare_periods(load_appointments(root))
    customers, population = _customer_data(frame)
    baseline, customer_variance, customer_group_effects, missing = (
        _customer_summaries(customers, frame)
    )
    assignment = _assignment_diagnostics(customers)
    outlet_period, outlet_records, outlet_results = _outlet_level_cuped(frame)
    outlet_effects, outlet_variance = outlet_results
    variance = pd.concat(
        [customer_variance, pd.DataFrame([outlet_variance])],
        ignore_index=True,
    )
    if len(outlet_effects) != 2 or not outlet_effects["p_value"].between(0, 1).all():
        raise ValueError("Outlet-level inference produced invalid p-values.")

    tables = {
        "customer_level_cuped_records": customers,
        "customer_population_summary": population,
        "customer_baseline_summary": baseline,
        "customer_group_effects_descriptive": customer_group_effects,
        "customer_assignment_diagnostics": assignment,
        "missing_id_appointment_summary": missing,
        "outlet_period_metrics": outlet_period,
        "outlet_level_cuped_records": outlet_records,
        "outlet_level_cuped_effects": outlet_effects,
        "variance_reduction_summary": variance,
    }
    for name, table in tables.items():
        table.to_csv(tables_dir / f"{name}.csv", index=False)
    _make_charts(customers, variance, outlet_effects, outlet_records, output_dir)
    report_path = _report(
        root, frame, customers, population, baseline, customer_variance,
        customer_group_effects, assignment, missing, outlet_variance,
        outlet_effects,
    )
    customer_row = customer_variance.iloc[0]
    print(
        f"CUPED complete: {int(customers['cuped_eligible'].sum()):,} eligible customers; "
        f"customer variance reduction={customer_row['variance_reduction_percent']:.4f}%; "
        f"theta={customer_row['theta']:.6f}."
    )
    print(f"Charts={len(CHARTS)}, tables={len(TABLES)}; report={report_path}")
    return {
        **tables,
        "charts": CHARTS,
        "report_path": report_path,
        "output_dir": output_dir,
    }


if __name__ == "__main__":
    run_analysis()
