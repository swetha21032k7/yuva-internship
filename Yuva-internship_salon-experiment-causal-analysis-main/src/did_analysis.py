"""Outlet-level Difference-in-Differences analysis for synthetic salon data."""

from __future__ import annotations

from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import t as student_t


APPOINTMENT_FILE = "salon_appointments_cleaned.csv"
PRE_START = pd.Timestamp("2025-01-01")
PRE_END = pd.Timestamp("2025-06-30")
POST_START = pd.Timestamp("2025-07-01")
POST_END = pd.Timestamp("2025-12-31")
GROUPS = ("control", "treatment")
OUTCOMES = {
    "Average revenue per appointment": "revenue_per_appointment",
    "Estimated profit per appointment": "profit_per_appointment",
    "Completed appointment rate": "completed_rate",
}
REQUIRED_COLUMNS = [
    "appointment_id", "appointment_date", "appointment_status", "customer_id",
    "service_revenue", "product_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost", "estimated_profit",
    "outlet_id", "outlet_name", "experiment_group", "experiment_period",
    "treatment_applied", "discount_percentage",
]
CHARTS = [
    "revenue_pre_post_by_group.png",
    "preperiod_parallel_trends.png",
    "outlet_revenue_change.png",
    "profit_pre_post_by_group.png",
    "completion_rate_pre_post_by_group.png",
    "did_effects.png",
]
TABLES = [
    "outlet_period_metrics.csv",
    "group_period_did_comparison.csv",
    "outlet_period_changes.csv",
    "did_inference_results.csv",
    "appointment_weighted_did_sensitivity.csv",
    "preperiod_monthly_outlet_revenue.csv",
    "preperiod_monthly_group_trends.csv",
    "preperiod_trend_test.csv",
    "discount_diagnostics.csv",
    "customer_identity_diagnostics.csv",
]


def load_appointments(project_root: Path | None = None) -> pd.DataFrame:
    root = project_root or Path(__file__).resolve().parents[1]
    path = root / "data" / "processed" / APPOINTMENT_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Required cleaned dataset is missing: {path}")
    frame = pd.read_csv(
        path,
        usecols=REQUIRED_COLUMNS,
        dtype={
            "appointment_id": "string",
            "customer_id": "string",
            "outlet_id": "string",
            "outlet_name": "string",
            "experiment_group": "string",
            "experiment_period": "string",
            "appointment_status": "string",
        },
        parse_dates=["appointment_date"],
    )
    if frame[REQUIRED_COLUMNS].isna().all(axis=1).any():
        raise ValueError("Fully empty appointment records are not expected.")
    if frame["appointment_date"].isna().any():
        raise ValueError("Invalid appointment dates are present.")
    return frame


def _periodize(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    date = result["appointment_date"]
    result["period"] = np.select(
        [
            date.between(PRE_START, PRE_END),
            date.between(POST_START, POST_END),
        ],
        ["pre", "post"],
        default="outside",
    )
    outside = result["period"].eq("outside")
    if outside.any():
        raise ValueError(f"{int(outside.sum())} appointments fall outside the specified periods.")
    result["post"] = result["period"].eq("post").astype(int)
    result["treatment"] = result["experiment_group"].eq("treatment").astype(int)
    result["treatment_post"] = result["treatment"] * result["post"]
    result["month"] = result["appointment_date"].dt.to_period("M").dt.to_timestamp()
    return result


def _validate_assignments(frame: pd.DataFrame) -> None:
    if frame["outlet_id"].nunique() != 22:
        raise ValueError(f"Expected 22 outlets; found {frame['outlet_id'].nunique()}.")
    if frame["experiment_group"].isna().any():
        raise ValueError("Missing experiment-group assignments are present.")
    outlet_groups = frame.groupby("outlet_id")["experiment_group"].nunique()
    if not outlet_groups.eq(1).all():
        raise ValueError("At least one outlet has inconsistent treatment/control assignment.")
    assignments = frame.groupby("outlet_id")["experiment_group"].first()
    if assignments.value_counts().to_dict() != {"control": 11, "treatment": 11}:
        raise ValueError("Expected 11 control and 11 treatment outlets.")
    if not frame["experiment_group"].isin(GROUPS).all():
        raise ValueError("Unexpected experiment group value.")
    if not frame["experiment_period"].isin(["pre_experiment", "experiment"]).all():
        raise ValueError("Unexpected experiment_period value.")
    expected_period = np.where(frame["period"].eq("pre"), "pre_experiment", "experiment")
    if not frame["experiment_period"].eq(expected_period).all():
        raise ValueError("Date-derived period disagrees with experiment_period.")
    expected_treatment = frame["experiment_group"].eq("treatment") & frame["period"].eq("post")
    if not frame["treatment_applied"].fillna(False).eq(expected_treatment).all():
        raise ValueError("treatment_applied is inconsistent with group and post period.")
    if not frame.loc[
        frame["appointment_status"].isin(["cancelled", "no_show"]), "total_revenue"
    ].eq(0).all():
        raise ValueError("Cancelled/no-show appointments must have zero revenue for this metric.")
    if not frame["appointment_id"].is_unique:
        raise ValueError("Appointment IDs are not unique.")


def _outlet_period_metrics(frame: pd.DataFrame) -> pd.DataFrame:
    status = frame["appointment_status"]
    metrics = (
        frame.assign(
            completed=status.eq("completed").astype(int),
            cancelled=status.eq("cancelled").astype(int),
            no_show=status.eq("no_show").astype(int),
        )
        .groupby(
            ["outlet_id", "outlet_name", "experiment_group", "period"],
            observed=True,
            as_index=False,
        )
        .agg(
            appointment_count=("appointment_id", "size"),
            total_revenue=("total_revenue", "sum"),
            total_estimated_profit=("estimated_profit", "sum"),
            completed_appointments=("completed", "sum"),
            cancelled_appointments=("cancelled", "sum"),
            no_show_appointments=("no_show", "sum"),
            mean_discount_percentage=("discount_percentage", "mean"),
        )
    )
    metrics["revenue_per_appointment"] = (
        metrics["total_revenue"] / metrics["appointment_count"]
    )
    metrics["profit_per_appointment"] = (
        metrics["total_estimated_profit"] / metrics["appointment_count"]
    )
    for metric, numerator in (
        ("completed_rate", "completed_appointments"),
        ("cancellation_rate", "cancelled_appointments"),
        ("no_show_rate", "no_show_appointments"),
    ):
        metrics[metric] = metrics[numerator] / metrics["appointment_count"]
    if len(metrics) != 44 or metrics.duplicated(["outlet_id", "period"]).any():
        raise ValueError("Expected one outlet-period metric row for all 22 outlets and both periods.")
    return metrics.sort_values(["outlet_id", "period"]).reset_index(drop=True)


def _group_comparison(metrics: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for label, column in OUTCOMES.items():
        group_means = (
            metrics.groupby(["experiment_group", "period"], observed=True)[column]
            .mean()
        )
        for group in GROUPS:
            pre = float(group_means.loc[(group, "pre")])
            post = float(group_means.loc[(group, "post")])
            rows.append({
                "outcome": label,
                "experiment_group": group,
                "pre_period_mean": pre,
                "post_period_mean": post,
                "change_post_minus_pre": post - pre,
            })
    return pd.DataFrame(rows)


def _outlet_changes(metrics: pd.DataFrame) -> pd.DataFrame:
    index = ["outlet_id", "outlet_name", "experiment_group"]
    value_columns = list(OUTCOMES.values()) + [
        "appointment_count", "total_revenue", "total_estimated_profit",
    ]
    wide = metrics.pivot(index=index, columns="period", values=value_columns)
    wide.columns = [f"{value}_{period}" for value, period in wide.columns]
    wide = wide.reset_index()
    for column in OUTCOMES.values():
        wide[f"{column}_change"] = wide[f"{column}_post"] - wide[f"{column}_pre"]
    wide["appointment_count_change"] = (
        wide["appointment_count_post"] - wide["appointment_count_pre"]
    )
    return wide


def _did_model(metrics: pd.DataFrame, outcome: str, label: str) -> dict:
    model_data = metrics.assign(
        post=metrics["period"].eq("post").astype(int),
        treatment_post=(
            metrics["experiment_group"].eq("treatment")
            & metrics["period"].eq("post")
        ).astype(int),
    )
    model = smf.ols(
        f"{outcome} ~ C(outlet_id) + post + treatment_post",
        data=model_data,
    ).fit(
        cov_type="cluster",
        cov_kwds={
            "groups": model_data["outlet_id"],
            "use_correction": True,
            "df_correction": True,
        },
        use_t=True,
    )
    lower, upper = model.conf_int(alpha=0.05).loc["treatment_post"].astype(float)
    return {
        "outcome": label,
        "model": "Outlet and period fixed effects; outlet-clustered CRV1 SE with finite-sample correction",
        "did_estimate": float(model.params["treatment_post"]),
        "standard_error": float(model.bse["treatment_post"]),
        "ci_lower_95": float(lower),
        "ci_upper_95": float(upper),
        "p_value": float(model.pvalues["treatment_post"]),
        "inference_df": float(getattr(model, "df_resid_inference", model.df_resid)),
        "outlet_count": int(metrics["outlet_id"].nunique()),
        "outlet_period_observations": int(len(metrics)),
        "model_parameters": int(model.df_model + 1),
    }


def _welch_change_test(changes: pd.DataFrame, outcome: str, label: str) -> dict:
    treatment = changes.loc[
        changes["experiment_group"].eq("treatment"), outcome
    ].to_numpy(dtype=float)
    control = changes.loc[
        changes["experiment_group"].eq("control"), outcome
    ].to_numpy(dtype=float)
    n_t, n_c = len(treatment), len(control)
    mean_t, mean_c = float(treatment.mean()), float(control.mean())
    term_t = float(treatment.var(ddof=1)) / n_t
    term_c = float(control.var(ddof=1)) / n_c
    standard_error = float(np.sqrt(term_t + term_c))
    df = float((term_t + term_c) ** 2 / (
        term_t**2 / (n_t - 1) + term_c**2 / (n_c - 1)
    ))
    statistic = (mean_t - mean_c) / standard_error
    p_value = float(2 * student_t.sf(abs(statistic), df))
    critical = float(student_t.ppf(0.975, df))
    return {
        "outcome": label,
        "did_estimate": mean_t - mean_c,
        "standard_error": standard_error,
        "ci_lower_95": mean_t - mean_c - critical * standard_error,
        "ci_upper_95": mean_t - mean_c + critical * standard_error,
        "p_value": p_value,
        "inference_df": df,
        "treatment_outlets": n_t,
        "control_outlets": n_c,
        "method": "Welch t comparison of outlet-level pre-to-post changes (Satterthwaite df)",
    }


def _exact_randomization_test(changes: pd.DataFrame, outcome: str) -> dict:
    ordered = changes.sort_values("outlet_id").reset_index(drop=True)
    values = ordered[outcome].to_numpy(dtype=float)
    treatment_mask = ordered["experiment_group"].eq("treatment").to_numpy()
    n_treatment = int(treatment_mask.sum())
    observed = float(values[treatment_mask].mean() - values[~treatment_mask].mean())
    total = float(values.sum())
    tolerance = 1e-12 * max(1.0, abs(observed))
    extreme = 0
    assignments = 0
    for selected in combinations(range(len(values)), n_treatment):
        treatment_sum = float(values[list(selected)].sum())
        candidate = (
            treatment_sum / n_treatment
            - (total - treatment_sum) / (len(values) - n_treatment)
        )
        assignments += 1
        if abs(candidate) >= abs(observed) - tolerance:
            extreme += 1
    return {
        "did_estimate": observed,
        "p_value": extreme / assignments,
        "assignments_enumerated": assignments,
        "method": "Exact balanced 11-of-22 outlet randomization test (sharp null)",
    }


def _inference_tables(
    metrics: pd.DataFrame, changes: pd.DataFrame,
) -> pd.DataFrame:
    rows = []
    for label, outcome in OUTCOMES.items():
        model = _did_model(metrics, outcome, label)
        welch = _welch_change_test(changes, f"{outcome}_change", label)
        exact = _exact_randomization_test(changes, f"{outcome}_change")
        model.update({
            "outlet_change_welch_estimate": welch["did_estimate"],
            "outlet_change_welch_se": welch["standard_error"],
            "outlet_change_welch_ci_lower_95": welch["ci_lower_95"],
            "outlet_change_welch_ci_upper_95": welch["ci_upper_95"],
            "outlet_change_welch_p_value": welch["p_value"],
            "outlet_change_welch_df": welch["inference_df"],
            "exact_randomization_p_value": exact["p_value"],
            "exact_randomization_assignments": exact["assignments_enumerated"],
        })
        rows.append(model)
    return pd.DataFrame(rows)


def _appointment_weighted_sensitivity(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for label, column in (
        ("Average revenue per appointment", "total_revenue"),
        ("Estimated profit per appointment", "estimated_profit"),
    ):
        grouped = (
            frame.groupby(["experiment_group", "period"], observed=True)
            .agg(value_sum=(column, "sum"), appointments=("appointment_id", "size"))
        )
        means = grouped["value_sum"] / grouped["appointments"]
        treatment_change = float(means.loc[("treatment", "post")] - means.loc[("treatment", "pre")])
        control_change = float(means.loc[("control", "post")] - means.loc[("control", "pre")])
        rows.append({
            "outcome": label,
            "treatment_pre_appointment_weighted_mean": float(means.loc[("treatment", "pre")]),
            "treatment_post_appointment_weighted_mean": float(means.loc[("treatment", "post")]),
            "control_pre_appointment_weighted_mean": float(means.loc[("control", "pre")]),
            "control_post_appointment_weighted_mean": float(means.loc[("control", "post")]),
            "treatment_change": treatment_change,
            "control_change": control_change,
            "appointment_weighted_did": treatment_change - control_change,
            "weighting_note": "Each appointment is equally weighted; outlet volume is not equalized.",
        })
    return pd.DataFrame(rows)


def _preperiod_trends(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    pre = frame.loc[frame["period"].eq("pre")].copy()
    pre["month_index"] = (
        (pre["month"].dt.year - PRE_START.year) * 12
        + pre["month"].dt.month - PRE_START.month
    )
    status = pre["appointment_status"]
    pre = pre.assign(completed=status.eq("completed").astype(int))
    monthly_outlet = (
        pre.groupby(
            ["outlet_id", "outlet_name", "experiment_group", "month", "month_index"],
            observed=True,
            as_index=False,
        )
        .agg(
            appointment_count=("appointment_id", "size"),
            total_revenue=("total_revenue", "sum"),
        )
    )
    monthly_outlet["revenue_per_appointment"] = (
        monthly_outlet["total_revenue"] / monthly_outlet["appointment_count"]
    )
    monthly_group = (
        monthly_outlet.groupby(["experiment_group", "month"], observed=True)
        .agg(
            mean_outlet_revenue_per_appointment=("revenue_per_appointment", "mean"),
            median_outlet_revenue_per_appointment=("revenue_per_appointment", "median"),
            mean_monthly_appointments_per_outlet=("appointment_count", "mean"),
            outlet_count=("outlet_id", "nunique"),
        )
        .reset_index()
    )
    monthly_group["month"] = monthly_group["month"].dt.strftime("%Y-%m")
    monthly_outlet["treatment_month"] = (
        monthly_outlet["experiment_group"].eq("treatment").astype(int)
        * monthly_outlet["month_index"]
    )
    trend_model = smf.ols(
        "revenue_per_appointment ~ C(outlet_id) + month_index + treatment_month",
        data=monthly_outlet,
    ).fit(
        cov_type="cluster",
        cov_kwds={
            "groups": monthly_outlet["outlet_id"],
            "use_correction": True,
            "df_correction": True,
        },
        use_t=True,
    )
    lower, upper = trend_model.conf_int(alpha=0.05).loc["treatment_month"].astype(float)
    trend_result = {
        "outcome": "Monthly outlet mean revenue per appointment",
        "preperiod_start": str(PRE_START.date()),
        "preperiod_end": str(PRE_END.date()),
        "treatment_minus_control_slope_per_month": float(trend_model.params["treatment_month"]),
        "standard_error": float(trend_model.bse["treatment_month"]),
        "ci_lower_95": float(lower),
        "ci_upper_95": float(upper),
        "p_value": float(trend_model.pvalues["treatment_month"]),
        "inference_df": float(getattr(trend_model, "df_resid_inference", trend_model.df_resid)),
        "outlet_month_observations": int(len(monthly_outlet)),
        "outlets": int(monthly_outlet["outlet_id"].nunique()),
        "method": "Outlet fixed effects and linear month trend; outlet-clustered CRV1 SE with finite-sample correction",
        "interpretation_note": "A non-significant test cannot establish parallel trends.",
    }
    return monthly_outlet, monthly_group, trend_result


def _diagnostic_tables(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    discounts = (
        frame.groupby(["experiment_group", "period"], observed=True)
        .agg(
            appointment_count=("appointment_id", "size"),
            mean_discount_percentage=("discount_percentage", "mean"),
            minimum_discount_percentage=("discount_percentage", "min"),
            maximum_discount_percentage=("discount_percentage", "max"),
            distinct_discount_values=("discount_percentage", "nunique"),
        )
        .reset_index()
    )
    identified = frame.loc[frame["customer_id"].notna()]
    customer_outlets = identified.groupby("customer_id")["outlet_id"].nunique()
    multi_outlet = int(customer_outlets.gt(1).sum())
    customer_summary = (
        frame.groupby(["experiment_group", "period"], observed=True)
        .agg(
            appointment_count=("appointment_id", "size"),
            missing_customer_id_appointments=("customer_id", lambda values: int(values.isna().sum())),
            identified_customer_appointments=("customer_id", lambda values: int(values.notna().sum())),
            identified_customer_ids=("customer_id", "nunique"),
        )
        .reset_index()
    )
    customer_summary["missing_customer_id_share"] = (
        customer_summary["missing_customer_id_appointments"]
        / customer_summary["appointment_count"]
    )
    customer_summary["identified_ids_appearing_at_multiple_outlets_all_periods"] = multi_outlet
    customer_summary["identity_limit"] = (
        "Only nonmissing IDs are counted; cross-outlet IDs indicate possible movement, not proven spillover."
    )
    return discounts, customer_summary


def _save_table(frame: pd.DataFrame, directory: Path, filename: str) -> None:
    frame.to_csv(directory / filename, index=False)


def _save_figure(fig: plt.Figure, directory: Path, filename: str) -> None:
    fig.tight_layout()
    fig.savefig(directory / filename, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _markdown_table(frame: pd.DataFrame) -> str:
    rows = [
        "| " + " | ".join(str(column) for column in frame.columns) + " |",
        "| " + " | ".join("---" for _ in frame.columns) + " |",
    ]
    for values in frame.itertuples(index=False, name=None):
        cells = []
        for column, value in zip(frame.columns, values):
            if pd.isna(value):
                text = ""
            elif isinstance(value, (float, np.floating)):
                if "p_value" in str(column).lower():
                    text = f"{value:.3g}"
                else:
                    text = f"{value:,.3f}"
            elif isinstance(value, (int, np.integer)):
                text = f"{value:,}"
            else:
                text = str(value)
            cells.append(text.replace("|", "\\|"))
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join(rows)


def _make_charts(
    metrics: pd.DataFrame,
    changes: pd.DataFrame,
    monthly_group: pd.DataFrame,
    inference: pd.DataFrame,
    output_dir: Path,
) -> None:
    colors = {"control": "#4472C4", "treatment": "#ED7D31"}
    labels = {"pre": "Pre", "post": "Post"}

    def period_chart(outcome: str, title: str, ylabel: str, filename: str) -> None:
        fig, axis = plt.subplots(figsize=(8, 5))
        for group in GROUPS:
            rows = (
                metrics.loc[metrics["experiment_group"].eq(group)]
                .groupby("period")[outcome].mean()
                .reindex(["pre", "post"])
            )
            axis.plot(
                ["Pre", "Post"], rows.to_numpy(), marker="o", linewidth=2.2,
                color=colors[group], label=group.title(),
            )
        axis.set(title=title, xlabel="Period", ylabel=ylabel)
        axis.legend(title="Outlet group")
        _save_figure(fig, output_dir, filename)

    period_chart(
        "revenue_per_appointment",
        "Mean outlet revenue per appointment, pre and post (simulated)",
        "INR per appointment", CHARTS[0],
    )

    fig, axis = plt.subplots(figsize=(10, 5))
    monthly_group = monthly_group.copy()
    monthly_group["month_date"] = pd.to_datetime(monthly_group["month"])
    for group in GROUPS:
        rows = monthly_group.loc[monthly_group["experiment_group"].eq(group)]
        axis.plot(
            rows["month_date"], rows["mean_outlet_revenue_per_appointment"],
            marker="o", color=colors[group], label=group.title(),
        )
    axis.set(
        title="Pre-period monthly revenue trends by assigned group",
        xlabel="Pre-period month", ylabel="Mean outlet revenue per appointment (INR)",
    )
    axis.legend(title="Outlet group")
    axis.grid(alpha=0.25)
    _save_figure(fig, output_dir, CHARTS[1])

    fig, axis = plt.subplots(figsize=(13, 6))
    ordered = changes.sort_values(["experiment_group", "revenue_per_appointment_change"])
    axis.bar(
        ordered["outlet_id"],
        ordered["revenue_per_appointment_change"],
        color=[colors[group] for group in ordered["experiment_group"]],
    )
    axis.axhline(0, color="black", linewidth=0.9)
    axis.set(
        title="Outlet-level change in revenue per appointment (post minus pre)",
        xlabel="Outlet", ylabel="Change in INR per appointment",
    )
    axis.tick_params(axis="x", rotation=55)
    _save_figure(fig, output_dir, CHARTS[2])

    period_chart(
        "profit_per_appointment",
        "Mean outlet estimated profit per appointment, pre and post (simulated)",
        "INR estimated profit per appointment", CHARTS[3],
    )
    period_chart(
        "completed_rate",
        "Mean outlet appointment completion rate, pre and post",
        "Completed share of all appointments", CHARTS[4],
    )

    fig, axis = plt.subplots(figsize=(9, 5))
    positions = np.arange(len(inference))
    estimates = inference["did_estimate"].to_numpy()
    lower = inference["ci_lower_95"].to_numpy()
    upper = inference["ci_upper_95"].to_numpy()
    axis.errorbar(
        estimates, positions,
        xerr=[estimates - lower, upper - estimates],
        fmt="o", capsize=5, color="#548235",
    )
    axis.axvline(0, color="black", linestyle="--", linewidth=1)
    axis.set_yticks(positions, inference["outcome"])
    axis.set(title="Outlet-clustered DiD estimates with 95% CIs", xlabel="DiD estimate", ylabel="")
    _save_figure(fig, output_dir, CHARTS[5])


def _write_report(
    root: Path,
    metrics: pd.DataFrame,
    comparison: pd.DataFrame,
    changes: pd.DataFrame,
    inference: pd.DataFrame,
    weighted: pd.DataFrame,
    monthly_group: pd.DataFrame,
    trend: dict,
    discounts: pd.DataFrame,
    customer_diagnostics: pd.DataFrame,
) -> Path:
    report_path = root / "reports" / "did_analysis_report.md"
    revenue = inference.loc[inference["outcome"].eq("Average revenue per appointment")].iloc[0]
    profit = inference.loc[inference["outcome"].eq("Estimated profit per appointment")].iloc[0]
    completion = inference.loc[inference["outcome"].eq("Completed appointment rate")].iloc[0]
    trend_word = "different" if trend["p_value"] < 0.05 else "not detectably different"
    revenue_changes = comparison.loc[
        comparison["outcome"].eq("Average revenue per appointment")
    ].set_index("experiment_group")
    treatment_change = float(revenue_changes.loc["treatment", "change_post_minus_pre"])
    control_change = float(revenue_changes.loc["control", "change_post_minus_pre"])
    outlet_size_summary = (
        metrics.groupby(["experiment_group", "period"], observed=True)
        .agg(
            mean_appointments_per_outlet=("appointment_count", "mean"),
            minimum_appointments=("appointment_count", "min"),
            maximum_appointments=("appointment_count", "max"),
        )
        .reset_index()
    )
    relative_weighted_diff = float(
        weighted.loc[
            weighted["outcome"].eq("Average revenue per appointment"),
            "appointment_weighted_did",
        ].iloc[0]
    )
    customer_missing = customer_diagnostics.groupby("experiment_group")[
        "missing_customer_id_appointments"
    ].sum()
    rows = [
        "# Difference-in-Differences (DiD) Analysis",
        "",
        "> **SYNTHETIC / SIMULATED DATA ONLY.** The assigned groups, records, outcomes, and findings are generated for practice and are not actual salon business evidence.",
        "",
        "## Executive summary and metric",
        "",
        "This analysis compares the simulated 2025-01-01 to 2025-06-30 pre-period with the 2025-07-01 to 2025-12-31 post/experiment period. The primary metric is total revenue divided by all appointment rows for each outlet-period. Cancelled and no-show rows remain in the denominator and have zero recorded revenue. The analysis retains outlet identity and gives outlets equal weight for its primary DiD estimand.",
        "",
        f"There are {metrics['outlet_id'].nunique()} outlets (11 treatment, 11 control) and {len(metrics)} outlet-period observations. The estimated outlet-clustered DiD for revenue per appointment is INR {revenue['did_estimate']:,.2f} (95% CI INR {revenue['ci_lower_95']:,.2f} to INR {revenue['ci_upper_95']:,.2f}; p={revenue['p_value']:.6g}). However, the pre-period test detects different linear trends (p={trend['p_value']:.6g}), which weakens the parallel-trends assumption and makes a causal interpretation especially uncertain.",
        "",
        "## Outlet-level pre/post outcomes and DiD arithmetic",
        "",
        "Each outlet-period row includes appointment count, total revenue, revenue per appointment, estimated profit per appointment, and completion/cancellation/no-show rates. See `outputs/did/tables/outlet_period_metrics.csv` for all 44 outlet-period records.",
        "",
        _markdown_table(comparison),
        "",
        "DiD is calculated as (treatment post - treatment pre) - (control post - control pre).",
        "",
        "### Outlet appointment volume",
        "",
        _markdown_table(outlet_size_summary),
        "",
        "Outlet volumes are not equal. The outlet-level primary estimator gives each outlet equal weight; the appointment-weighted sensitivity below gives larger outlets more influence.",
        "",
        "## Fixed-effects model and inference",
        "",
        "For each outcome, the outlet-period model is `outcome ~ outlet fixed effects + post + treatment × post`. The coefficient on `treatment × post` is the DiD estimate. Standard errors use outlet-clustered CRV1 with finite-sample correction; t-based intervals and p-values use 21 cluster degrees of freedom. There are 44 outlet-period observations and 22 outlet clusters. With only 22 clusters, even corrected cluster-robust inference can remain unreliable.",
        "",
        _markdown_table(inference[[
            "outcome", "did_estimate", "standard_error", "ci_lower_95",
            "ci_upper_95", "p_value", "inference_df", "outlet_count",
            "outlet_period_observations",
        ]]),
        "",
        "A second small-sample check compares the 11 outlet-level changes in each arm using Welch's t method and Satterthwaite degrees of freedom. The exact 11-of-22 balanced randomization test enumerates every possible assignment and tests the sharp null. Its p-value assumes the synthetic balanced assignment mechanism and no interference; it is not a confidence interval. All inference is conditional on the simulated assignment and strong assumptions.",
        "",
        _markdown_table(inference[[
            "outcome", "outlet_change_welch_estimate",
            "outlet_change_welch_se", "outlet_change_welch_ci_lower_95",
            "outlet_change_welch_ci_upper_95", "outlet_change_welch_p_value",
            "outlet_change_welch_df", "exact_randomization_p_value",
            "exact_randomization_assignments",
        ]]),
        "",
        "## Parallel trends assessment",
        "",
        "Pre-period monthly revenue per appointment is first calculated for each outlet and month, then summarized as the equal-outlet mean within each group. The monthly chart and outlet-month data use only January through June 2025; no post-period observations enter this diagnostic.",
        "",
        _markdown_table(monthly_group.drop(columns=["month"], errors="ignore").groupby("experiment_group", observed=True).agg(
            months=("outlet_count", "size"),
            mean_monthly_outlet_revenue=("mean_outlet_revenue_per_appointment", "mean"),
            min_monthly_outlet_revenue=("mean_outlet_revenue_per_appointment", "min"),
            max_monthly_outlet_revenue=("mean_outlet_revenue_per_appointment", "max"),
        ).reset_index()),
        "",
        f"The pre-period fixed-effects linear trend model estimates a treatment-minus-control slope difference of INR {trend['treatment_minus_control_slope_per_month']:,.2f} per month (95% CI INR {trend['ci_lower_95']:,.2f} to INR {trend['ci_upper_95']:,.2f}; p={trend['p_value']:.6g}; 22 outlet clusters). The estimated group slopes are {trend_word} at the 0.05 level under this model. A non-significant test does not prove parallel trends, and six pre-period months provide limited evidence. Visual and statistical diagnostics cannot establish the assumption.",
        "",
        "## Appointment-weighted sensitivity",
        "",
        "The primary estimator weights each outlet equally. This sensitivity table weights each appointment equally within each group-period, so larger outlets contribute more. A difference between these estimands reflects weighting as well as outcome changes; neither weighting scheme is universally correct without a target population decision.",
        "",
        _markdown_table(weighted),
        "",
        f"For revenue, the appointment-weighted DiD is INR {relative_weighted_diff:,.2f} per appointment, compared with the equal-outlet estimate of INR {revenue['did_estimate']:,.2f}.",
        "",
        "## Discount, customer, and design diagnostics",
        "",
        _markdown_table(discounts),
        "",
        _markdown_table(customer_diagnostics[[
            "experiment_group", "period", "appointment_count",
            "missing_customer_id_appointments", "identified_customer_appointments",
            "identified_customer_ids", "missing_customer_id_share",
        ]]),
        "",
        f"Across both periods, {customer_diagnostics['identified_ids_appearing_at_multiple_outlets_all_periods'].iloc[0]:,} identified customer IDs appear at more than one outlet. This may indicate customer movement, but incomplete IDs and synthetic assignments prevent this from proving treatment spillover. Missing IDs total {int(customer_missing.sum()):,} appointments.",
        "",
        "Treatment discount values vary (5%, 10%, and 15%), so the treatment is not a single uniform version. Outlet sizes are unequal; appointment-weighted and equal-outlet results answer different questions. Seasonal effects are a concern because pre and post periods are sequential halves of the year. Customer movement, customer mix, and spillover may violate no-interference assumptions; missing customer IDs limit identification. Pre-existing outlet differences are absorbed as time-invariant fixed effects, but changing outlet-specific factors can still bias DiD.",
        "",
        "## Interpretation",
        "",
        f"1. Treatment revenue per appointment changed by INR {treatment_change:,.2f} from pre to post.",
        f"2. Control revenue per appointment changed by INR {control_change:,.2f}.",
        f"3. Equal-outlet revenue DiD: INR {revenue['did_estimate']:,.2f} per appointment (model p={revenue['p_value']:.6g}; exact randomization p={revenue['exact_randomization_p_value']:.6g}).",
        f"4. Pre-trend test slope difference: INR {trend['treatment_minus_control_slope_per_month']:,.2f} per month (p={trend['p_value']:.6g}), statistically different at 0.05 in this model and a warning against assuming parallel trends; this cannot prove or disprove the assumption by itself.",
        f"5. Under the finite-sample-corrected cluster-robust model, revenue DiD is {'statistically significant' if revenue['p_value'] < 0.05 else 'not statistically significant'} at 0.05; only 22 clusters are available.",
        f"6. Estimated profit DiD: INR {profit['did_estimate']:,.2f} per appointment (95% CI INR {profit['ci_lower_95']:,.2f} to INR {profit['ci_upper_95']:,.2f}; p={profit['p_value']:.6g}). Profit is analyzed separately from revenue and is simulated.",
        f"7. Completion-rate DiD: {completion['did_estimate']:.4f} (95% CI {completion['ci_lower_95']:.4f} to {completion['ci_upper_95']:.4f}; p={completion['p_value']:.6g}).",
        "8. This analysis cannot support a real-world business decision: all data are synthetic, the detectable pre-period trend difference weakens the parallel-trends assumption, treatment timing is confounded with calendar time, discount versions differ, outlets are few, and interference/outlet-specific time changes cannot be ruled out.",
        "",
        "## Limitations and methods not performed",
        "",
        "The difference-in-differences interpretation requires parallel untreated trends, no anticipation, stable group composition, no spillover/interference, and no other treatment-correlated changes. The pre-trend check is only diagnostic; it cannot verify these assumptions. Conventional cluster-robust standard errors with 22 outlets have small-cluster limitations despite finite-sample correction. Welch inference assumes independent outlet changes and uses only 11 outlets per arm. Exact randomization inference assumes a balanced random assignment mechanism and a sharp null. No CUPED analysis was performed.",
        "",
        "## Charts",
        "",
        *[f"- `../outputs/did/{name}`" for name in CHARTS],
    ]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return report_path


def run_analysis(project_root: Path | None = None) -> dict:
    root = project_root or Path(__file__).resolve().parents[1]
    output_dir = root / "outputs" / "did"
    tables_dir = output_dir / "tables"
    output_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    frame = _periodize(load_appointments(root))
    _validate_assignments(frame)
    metrics = _outlet_period_metrics(frame)
    comparison = _group_comparison(metrics)
    changes = _outlet_changes(metrics)
    inference = _inference_tables(metrics, changes)
    weighted = _appointment_weighted_sensitivity(frame)
    monthly_outlet, monthly_group, trend = _preperiod_trends(frame)
    discounts, customer_diagnostics = _diagnostic_tables(frame)

    for metric in inference.itertuples(index=False):
        for name in ("did_estimate", "standard_error", "ci_lower_95", "ci_upper_95", "p_value"):
            value = getattr(metric, name)
            if not np.isfinite(value):
                raise ValueError(f"Nonfinite {name} for {metric.outcome}.")
        if not 0 <= metric.p_value <= 1:
            raise ValueError(f"Invalid p-value for {metric.outcome}.")
        if metric.ci_lower_95 > metric.did_estimate or metric.ci_upper_95 < metric.did_estimate:
            raise ValueError(f"Confidence interval does not contain estimate for {metric.outcome}.")

    tables = {
        "outlet_period_metrics": metrics,
        "group_period_did_comparison": comparison,
        "outlet_period_changes": changes,
        "did_inference_results": inference,
        "appointment_weighted_did_sensitivity": weighted,
        "preperiod_monthly_outlet_revenue": monthly_outlet,
        "preperiod_monthly_group_trends": monthly_group,
        "preperiod_trend_test": pd.DataFrame([trend]),
        "discount_diagnostics": discounts,
        "customer_identity_diagnostics": customer_diagnostics,
    }
    for name, table in tables.items():
        _save_table(table, tables_dir, f"{name}.csv")

    _make_charts(metrics, changes, monthly_group, inference, output_dir)
    report_path = _write_report(
        root, metrics, comparison, changes, inference, weighted,
        monthly_group, trend, discounts, customer_diagnostics,
    )
    print(
        f"DiD complete: {len(metrics)} outlet-period rows, "
        f"{len(inference)} outcomes, {len(CHARTS)} charts, {len(TABLES)} tables."
    )
    print(f"Revenue DiD={inference.iloc[0]['did_estimate']:.3f}; "
          f"clustered p={inference.iloc[0]['p_value']:.6g}; "
          f"report={report_path}")
    return {
        **tables,
        "charts": CHARTS,
        "report_path": report_path,
        "output_dir": output_dir,
    }


if __name__ == "__main__":
    run_analysis()
