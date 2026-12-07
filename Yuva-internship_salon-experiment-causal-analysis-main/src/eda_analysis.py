"""Descriptive EDA for the cleaned synthetic salon datasets."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


CHUNK_SIZE = 25_000
CLEANED_DATASET_NAMES = [
    "salon_appointments_cleaned.csv",
    "salon_customers_cleaned.csv",
    "salon_outlets_cleaned.csv",
    "salon_stylists_cleaned.csv",
    "salon_services_cleaned.csv",
]
APPOINTMENT_USECOLS = [
    "appointment_id", "appointment_date", "appointment_status", "booking_channel",
    "is_walkin", "customer_id", "customer_age", "customer_gender",
    "customer_city", "customer_segment", "customer_previous_visits",
    "service_id", "service_name", "service_category", "service_duration_minutes",
    "service_price", "stylist_id", "stylist_experience_years", "outlet_id",
    "outlet_name", "outlet_location", "product_sold", "product_revenue",
    "service_revenue", "total_revenue", "estimated_service_cost",
    "estimated_product_cost", "estimated_profit", "experiment_group",
    "treatment_applied", "discount_percentage", "pre_experiment_revenue",
    "experiment_period", "record_review_flag", "revenue_validation_flag",
]
EXPECTED_CATEGORIES = {
    "appointment_status": {"completed", "cancelled", "no_show"},
    "booking_channel": {"Walk-in", "Website", "Phone", "App"},
    "experiment_group": {"control", "treatment"},
    "experiment_period": {"pre_experiment", "experiment"},
    "service_category": {
        "Haircut", "Hair Spa", "Facial", "Bridal", "Hair Coloring", "Skin Care",
    },
    "customer_segment": {"New", "Regular", "Loyal"},
    "customer_gender": {"Female", "Male", "Non-binary", "Prefer not to say"},
}
REVENUE_FIELDS = [
    "service_revenue", "product_revenue", "total_revenue", "estimated_profit",
]


def load_data(project_root: Path | None = None) -> dict[str, pd.DataFrame]:
    """Load only cleaned datasets, keeping the appointment frame focused."""
    root = project_root or Path(__file__).resolve().parents[1]
    processed = root / "data" / "processed"
    paths = {name: processed / name for name in CLEANED_DATASET_NAMES}
    missing = [str(path) for path in paths.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Required cleaned datasets are missing: " + ", ".join(missing))

    appointments = pd.read_csv(
        paths["salon_appointments_cleaned.csv"],
        usecols=APPOINTMENT_USECOLS,
        dtype={
            "appointment_id": "string",
            "appointment_status": "category",
            "booking_channel": "category",
            "is_walkin": "bool",
            "customer_id": "string",
            "customer_gender": "category",
            "customer_city": "category",
            "customer_segment": "category",
            "service_id": "string",
            "service_name": "category",
            "service_category": "category",
            "stylist_id": "string",
            "outlet_id": "string",
            "outlet_name": "category",
            "outlet_location": "category",
            "product_sold": "category",
            "experiment_group": "category",
            "treatment_applied": "bool",
            "experiment_period": "category",
            "record_review_flag": "bool",
            "revenue_validation_flag": "bool",
        },
        parse_dates=["appointment_date"],
    )
    customers = pd.read_csv(
        paths["salon_customers_cleaned.csv"],
        dtype={"customer_id": "string", "customer_gender": "category",
               "customer_city": "category", "customer_segment": "category"},
    )
    outlets = pd.read_csv(
        paths["salon_outlets_cleaned.csv"],
        dtype={"outlet_id": "string", "outlet_name": "category",
               "outlet_location": "category", "experiment_group": "category"},
    )
    stylists = pd.read_csv(
        paths["salon_stylists_cleaned.csv"],
        dtype={"stylist_id": "string", "outlet_id": "string"},
    )
    services = pd.read_csv(
        paths["salon_services_cleaned.csv"],
        dtype={"service_id": "string", "service_name": "category",
               "service_category": "category"},
    )
    return {
        "appointments": appointments,
        "customers": customers,
        "outlets": outlets,
        "stylists": stylists,
        "services": services,
        "paths": paths,
        "project_root": root,
    }


def missing_values_table(paths: dict[str, Path]) -> pd.DataFrame:
    rows = []
    for filename, path in paths.items():
        counts: dict[str, int] = {}
        row_count = 0
        for chunk in pd.read_csv(path, chunksize=CHUNK_SIZE):
            row_count += len(chunk)
            for column, count in chunk.isna().sum().items():
                counts[column] = counts.get(column, 0) + int(count)
        rows.extend({
            "dataset": filename,
            "column": column,
            "missing_count": count,
            "missing_percent": 100 * count / row_count if row_count else 0.0,
        } for column, count in counts.items())
    return pd.DataFrame(rows)


def dataset_overview(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    missing = missing_values_table(data["paths"])
    missing_by_file = missing.groupby("dataset")["missing_count"].sum().to_dict()
    frames = {
        "salon_appointments_cleaned.csv": data["appointments"],
        "salon_customers_cleaned.csv": data["customers"],
        "salon_outlets_cleaned.csv": data["outlets"],
        "salon_stylists_cleaned.csv": data["stylists"],
        "salon_services_cleaned.csv": data["services"],
    }
    rows = []
    for filename, path in data["paths"].items():
        header = pd.read_csv(path, nrows=0)
        frame = frames[filename]
        rows.append({
            "dataset": filename,
            "rows": len(frame),
            "columns": len(header.columns),
            "missing_cells": missing_by_file.get(filename, 0),
            "date_min": (
                data["appointments"]["appointment_date"].min().date().isoformat()
                if filename == "salon_appointments_cleaned.csv" else None
            ),
            "date_max": (
                data["appointments"]["appointment_date"].max().date().isoformat()
                if filename == "salon_appointments_cleaned.csv" else None
            ),
        })
    return pd.DataFrame(rows)


def _count_table(series: pd.Series, name: str) -> pd.DataFrame:
    counts = series.astype("string").fillna("<missing>").value_counts(dropna=False)
    return counts.rename_axis(name).reset_index(name="appointments").assign(
        percent=lambda frame: 100 * frame["appointments"] / frame["appointments"].sum()
    )


def _save_table(frame: pd.DataFrame, tables_dir: Path, filename: str) -> pd.DataFrame:
    frame.to_csv(tables_dir / filename, index=False)
    return frame


def _save_chart(fig: plt.Figure, charts_dir: Path, filename: str) -> str:
    fig.tight_layout()
    path = charts_dir / filename
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return filename


def _bar_chart(
    frame: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    xlabel: str,
    ylabel: str,
    charts_dir: Path,
    filename: str,
    horizontal: bool = False,
    rotate: int = 0,
) -> str:
    height = max(4.5, 0.32 * len(frame)) if horizontal else 5
    fig, axis = plt.subplots(figsize=(11, height))
    if horizontal:
        sns.barplot(data=frame, x=x, y=y, ax=axis, color="#4472C4")
    else:
        sns.barplot(data=frame, x=x, y=y, ax=axis, color="#4472C4")
        axis.tick_params(axis="x", labelrotation=rotate)
    axis.set(title=title, xlabel=xlabel, ylabel=ylabel)
    return _save_chart(fig, charts_dir, filename)


def _line_chart(
    frame: pd.DataFrame,
    x: str,
    y_columns: list[str],
    title: str,
    ylabel: str,
    charts_dir: Path,
    filename: str,
    rotate: int = 0,
) -> str:
    fig, axis = plt.subplots(figsize=(12, 5))
    for column in y_columns:
        axis.plot(frame[x], frame[column], marker="." if len(frame) < 40 else None,
                  linewidth=1.6, label=column.replace("_", " ").title())
    axis.set(title=title, xlabel=x.replace("_", " ").title(), ylabel=ylabel)
    axis.tick_params(axis="x", labelrotation=rotate)
    axis.legend()
    return _save_chart(fig, charts_dir, filename)


def _markdown_table(frame: pd.DataFrame, max_rows: int = 12) -> str:
    shown = frame.head(max_rows).copy()
    if shown.empty:
        return "_No rows._"
    headers = [str(column) for column in shown.columns]
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in shown.itertuples(index=False, name=None):
        cells = []
        for value in row:
            if pd.isna(value):
                text = ""
            elif isinstance(value, (float, np.floating)):
                text = f"{value:,.2f}"
            elif isinstance(value, (int, np.integer)):
                text = f"{value:,}"
            else:
                text = str(value)
            cells.append(text.replace("|", "\\|"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _safe_share(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return numerator.div(denominator.replace(0, np.nan)).fillna(0)


def run_eda(
    project_root: Path | None = None,
    data: dict[str, pd.DataFrame] | None = None,
) -> dict:
    """Run descriptive analysis, writing CSV tables, charts, and a summary report."""
    data = data or load_data(project_root)
    root = data["project_root"]
    output_dir = root / "outputs" / "eda"
    tables_dir = output_dir / "tables"
    charts_dir = output_dir / "charts"
    report_path = root / "reports" / "eda_summary.md"
    tables_dir.mkdir(parents=True, exist_ok=True)
    charts_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    appointments = data["appointments"]
    customers = data["customers"]
    outlets = data["outlets"]
    services = data["services"]
    total_appointments = len(appointments)
    chart_paths: list[str] = []
    tables: dict[str, pd.DataFrame] = {}

    # Dataset overview and missingness are calculated across all five cleaned files.
    tables["dataset_overview"] = _save_table(
        dataset_overview(data), tables_dir, "dataset_overview.csv",
    )
    tables["missing_values"] = _save_table(
        missing_values_table(data["paths"]), tables_dir, "missing_values.csv",
    )
    status = _count_table(appointments["appointment_status"], "appointment_status")
    tables["appointment_status"] = _save_table(
        status, tables_dir, "appointment_status_distribution.csv",
    )
    group_outlets = outlets["experiment_group"].value_counts().rename_axis(
        "experiment_group"
    ).reset_index(name="outlet_count")
    tables["outlet_group_counts"] = _save_table(
        group_outlets, tables_dir, "outlet_group_counts.csv",
    )

    # Appointment volume and booking patterns.
    walkin = _count_table(
        appointments["is_walkin"].map({True: "Walk-in", False: "Booked"}),
        "appointment_type",
    )
    channels = _count_table(appointments["booking_channel"], "booking_channel")
    month_key = appointments["appointment_date"].dt.to_period("M").astype(str)
    monthly_appointments = month_key.value_counts().sort_index().rename_axis(
        "month"
    ).reset_index(name="appointments")
    all_dates = pd.date_range(
        appointments["appointment_date"].min(),
        appointments["appointment_date"].max(),
        freq="D",
    )
    daily_appointments = (
        appointments.groupby(appointments["appointment_date"].dt.normalize())
        .size().reindex(all_dates, fill_value=0)
        .rename_axis("date").reset_index(name="appointments")
    )
    tables["walkin_booked"] = _save_table(
        walkin, tables_dir, "walkin_vs_booked.csv",
    )
    tables["booking_channels"] = _save_table(
        channels, tables_dir, "booking_channel_distribution.csv",
    )
    tables["monthly_appointments"] = _save_table(
        monthly_appointments, tables_dir, "monthly_appointments.csv",
    )
    tables["daily_appointments"] = _save_table(
        daily_appointments, tables_dir, "daily_appointments.csv",
    )
    chart_paths.append(_bar_chart(
        status, "appointment_status", "appointments", "Appointment status counts",
        "Status", "Appointments", charts_dir, "appointment_status.png",
    ))
    chart_paths.append(_bar_chart(
        walkin, "appointment_type", "appointments", "Walk-in and booked appointments",
        "Appointment type", "Appointments", charts_dir, "walkin_vs_booked.png",
    ))
    chart_paths.append(_bar_chart(
        channels, "booking_channel", "appointments", "Appointments by booking channel",
        "Booking channel", "Appointments", charts_dir, "booking_channels.png",
    ))
    chart_paths.append(_line_chart(
        monthly_appointments, "month", ["appointments"],
        "Monthly appointment counts", "Appointments", charts_dir,
        "monthly_appointments.png", rotate=45,
    ))
    chart_paths.append(_line_chart(
        daily_appointments, "date", ["appointments"],
        "Daily appointment counts", "Appointments", charts_dir,
        "daily_appointments.png", rotate=45,
    ))

    # Revenue is kept separate from estimated profit throughout the analysis.
    revenue_summary = pd.DataFrame([
        ("Service revenue (INR)", appointments["service_revenue"].sum()),
        ("Product revenue (INR)", appointments["product_revenue"].sum()),
        ("Total revenue (INR)", appointments["total_revenue"].sum()),
        ("Estimated profit (INR)", appointments["estimated_profit"].sum()),
        ("Average total revenue per appointment (INR)",
         appointments["total_revenue"].mean()),
    ], columns=["metric", "value"])
    monthly_revenue = (
        appointments.assign(month=month_key)
        .groupby("month", as_index=False, observed=True)[
            ["service_revenue", "product_revenue", "total_revenue", "estimated_profit"]
        ].sum()
    )
    revenue_by_outlet = (
        appointments.groupby(["outlet_id", "outlet_name"], observed=True, as_index=False)
        .agg(
            appointment_count=("appointment_id", "size"),
            total_revenue=("total_revenue", "sum"),
            estimated_profit=("estimated_profit", "sum"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    revenue_by_category = (
        appointments.groupby("service_category", observed=True, as_index=False)
        .agg(
            appointment_count=("appointment_id", "size"),
            service_revenue=("service_revenue", "sum"),
            product_revenue=("product_revenue", "sum"),
            total_revenue=("total_revenue", "sum"),
            estimated_profit=("estimated_profit", "sum"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    tables["revenue_summary"] = _save_table(
        revenue_summary, tables_dir, "revenue_summary.csv",
    )
    tables["monthly_revenue"] = _save_table(
        monthly_revenue, tables_dir, "monthly_revenue.csv",
    )
    tables["revenue_by_outlet"] = _save_table(
        revenue_by_outlet, tables_dir, "revenue_by_outlet.csv",
    )
    tables["revenue_by_service_category"] = _save_table(
        revenue_by_category, tables_dir, "revenue_by_service_category.csv",
    )
    fig, axis = plt.subplots(figsize=(12, 5))
    for field in ("service_revenue", "product_revenue", "total_revenue"):
        axis.plot(monthly_revenue["month"], monthly_revenue[field], marker="o",
                  linewidth=1.8, label=field.replace("_", " ").title())
    axis.set(title="Monthly simulated revenue", xlabel="Month", ylabel="INR")
    axis.tick_params(axis="x", labelrotation=45)
    axis.legend()
    chart_paths.append(_save_chart(fig, charts_dir, "monthly_revenue.png"))
    chart_paths.append(_bar_chart(
        revenue_by_outlet, "total_revenue", "outlet_name",
        "Total revenue by outlet (simulated)", "Total revenue (INR)", "Outlet",
        charts_dir, "outlet_revenue.png", horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        revenue_by_category, "total_revenue", "service_category",
        "Revenue by service category (simulated)", "Total revenue (INR)",
        "Service category", charts_dir, "service_category_revenue.png",
        horizontal=True,
    ))
    fig, axis = plt.subplots(figsize=(10, 5))
    sns.histplot(data=appointments, x="total_revenue", bins=45, ax=axis)
    axis.set(title="Appointment total revenue distribution (simulated)",
             xlabel="Total revenue per appointment (INR)", ylabel="Appointments")
    chart_paths.append(_save_chart(fig, charts_dir, "revenue_distribution.png"))

    # Customer attributes and observed repeat appointments use only known customer IDs.
    customer_age = pd.to_numeric(customers["customer_age"], errors="coerce").dropna()
    age_distribution = pd.cut(
        customer_age, bins=[17, 24, 34, 44, 54, 64, 75],
        labels=["18-24", "25-34", "35-44", "45-54", "55-64", "65-75"],
        include_lowest=True,
    ).value_counts(sort=False).rename_axis("age_band").reset_index(name="customers")
    customer_segments = _count_table(
        customers["customer_segment"], "customer_segment",
    ).rename(columns={"appointments": "customers"})
    previous_visits = pd.to_numeric(
        customers["customer_previous_visits"], errors="coerce",
    ).dropna()
    previous_distribution = previous_visits.value_counts().sort_index().rename_axis(
        "previous_visits"
    ).reset_index(name="customers")
    appointment_segment = appointments["customer_segment"].astype("string").fillna("<missing>")
    segment_summary = (
        appointments.assign(analysis_segment=appointment_segment)
        .groupby("analysis_segment", as_index=False, observed=True)
        .agg(
            appointment_count=("appointment_id", "size"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.eq("completed").sum())),
            identified_customer_appointments=("customer_id", "count"),
            total_revenue=("total_revenue", "sum"),
            estimated_profit=("estimated_profit", "sum"),
        )
    )
    segment_summary["average_revenue_per_completed_appointment"] = _safe_share(
        segment_summary["total_revenue"],
        segment_summary["completed_appointments"],
    )
    segment_summary["average_revenue_per_appointment"] = _safe_share(
        segment_summary["total_revenue"],
        segment_summary["appointment_count"],
    )
    completed_known = appointments.loc[
        appointments["appointment_status"].eq("completed")
        & appointments["customer_id"].notna()
    ]
    completed_visits_per_customer = completed_known.groupby("customer_id").size()
    repeat_distribution = pd.Series({
        "one completed appointment": int(completed_visits_per_customer.eq(1).sum()),
        "two or more completed appointments": int(completed_visits_per_customer.ge(2).sum()),
    }, name="identified_customers").rename_axis("observed_completed_appointment_pattern").reset_index()
    repeat_distribution["completed_appointments"] = [
        int(completed_visits_per_customer.eq(1).sum()),
        int(completed_visits_per_customer[completed_visits_per_customer.ge(2)].sum()),
    ]
    tables["customer_age_distribution"] = _save_table(
        age_distribution, tables_dir, "customer_age_distribution.csv",
    )
    tables["customer_segment_distribution"] = _save_table(
        customer_segments, tables_dir, "customer_segment_distribution.csv",
    )
    tables["previous_visits_distribution"] = _save_table(
        previous_distribution, tables_dir, "customer_previous_visits_distribution.csv",
    )
    tables["customer_segment_summary"] = _save_table(
        segment_summary, tables_dir, "revenue_by_customer_segment.csv",
    )
    tables["repeat_customer_patterns"] = _save_table(
        repeat_distribution, tables_dir, "identified_repeat_customer_patterns.csv",
    )
    chart_paths.append(_bar_chart(
        age_distribution, "age_band", "customers", "Customer age distribution",
        "Age band (years)", "Customers", charts_dir, "customer_age_distribution.png",
    ))
    chart_paths.append(_bar_chart(
        customer_segments, "customer_segment", "customers",
        "Customer segment distribution", "Segment", "Customers",
        charts_dir, "customer_segment_distribution.png",
    ))
    fig, axis = plt.subplots(figsize=(10, 5))
    sns.histplot(previous_visits, bins=20, ax=axis)
    axis.set(title="Reported previous visits among customers",
             xlabel="Previous visits (simulated field)", ylabel="Customers")
    chart_paths.append(_save_chart(fig, charts_dir, "customer_previous_visits.png"))
    chart_paths.append(_bar_chart(
        segment_summary, "total_revenue", "analysis_segment",
        "Total revenue by customer segment", "Total revenue (INR)", "Segment",
        charts_dir, "revenue_by_customer_segment.png", horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        segment_summary.sort_values("average_revenue_per_completed_appointment",
                                    ascending=False),
        "average_revenue_per_completed_appointment", "analysis_segment",
        "Average revenue per completed appointment by segment",
        "Revenue per completed appointment (INR)", "Segment",
        charts_dir, "average_revenue_by_customer_segment.png", horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        repeat_distribution, "identified_customers",
        "observed_completed_appointment_pattern",
        "Observed repeat patterns among identified customers",
        "Identified customers", "Completed-appointment pattern",
        charts_dir, "identified_repeat_customer_patterns.png", horizontal=True,
    ))

    # Service popularity and revenue use standardized service labels from the cleaned file.
    service_summary = (
        appointments.groupby(
            ["service_id", "service_name", "service_category"], as_index=False,
            observed=True,
        )
        .agg(
            appointment_count=("appointment_id", "size"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.eq("completed").sum())),
            average_service_price=("service_price", "mean"),
            average_duration_minutes=("service_duration_minutes", "mean"),
            service_revenue=("service_revenue", "sum"),
            total_revenue=("total_revenue", "sum"),
        )
        .sort_values(["completed_appointments", "service_id"], ascending=[False, True])
    )
    category_distribution = (
        appointments.groupby("service_category", observed=True, as_index=False)
        .agg(
            appointments=("appointment_id", "size"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.eq("completed").sum())),
        )
        .sort_values("appointments", ascending=False)
    )
    tables["service_summary"] = _save_table(
        service_summary, tables_dir, "service_summary.csv",
    )
    tables["service_category_distribution"] = _save_table(
        category_distribution, tables_dir, "service_category_distribution.csv",
    )
    chart_paths.append(_bar_chart(
        service_summary.nlargest(10, "completed_appointments").sort_values(
            "completed_appointments"
        ),
        "completed_appointments", "service_name",
        "Most popular services by completed appointments",
        "Completed appointments", "Service", charts_dir, "most_popular_services.png",
        horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        service_summary.nsmallest(10, "completed_appointments").sort_values(
            "completed_appointments"
        ),
        "completed_appointments", "service_name",
        "Least popular services by completed appointments",
        "Completed appointments", "Service", charts_dir, "least_popular_services.png",
        horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        service_summary.sort_values("total_revenue"),
        "total_revenue", "service_name", "Revenue by service",
        "Total revenue (INR)", "Service", charts_dir, "revenue_by_service.png",
        horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        category_distribution, "service_category", "appointments",
        "Appointment count by service category", "Category", "Appointments",
        charts_dir, "service_category_distribution.png",
    ))

    # Outlet-level comparisons are descriptive; no causal interpretation is made.
    outlet_performance = (
        appointments.groupby(["outlet_id", "outlet_name"], observed=True, as_index=False)
        .agg(
            appointment_count=("appointment_id", "size"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.eq("completed").sum())),
            cancelled_appointments=("appointment_status",
                                    lambda values: int(values.eq("cancelled").sum())),
            no_show_appointments=("appointment_status",
                                  lambda values: int(values.eq("no_show").sum())),
            total_revenue=("total_revenue", "sum"),
            estimated_profit=("estimated_profit", "sum"),
        )
    )
    outlet_performance["cancellation_rate"] = _safe_share(
        outlet_performance["cancelled_appointments"],
        outlet_performance["appointment_count"],
    )
    outlet_performance["no_show_rate"] = _safe_share(
        outlet_performance["no_show_appointments"],
        outlet_performance["appointment_count"],
    )
    outlet_performance["average_revenue_per_appointment"] = _safe_share(
        outlet_performance["total_revenue"], outlet_performance["appointment_count"],
    )
    outlet_performance = outlet_performance.sort_values("total_revenue", ascending=False)
    tables["outlet_performance"] = _save_table(
        outlet_performance, tables_dir, "outlet_performance.csv",
    )
    chart_paths.append(_bar_chart(
        outlet_performance.sort_values("appointment_count"),
        "appointment_count", "outlet_name", "Appointment count by outlet",
        "Appointments", "Outlet", charts_dir, "outlet_appointment_counts.png",
        horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        outlet_performance.sort_values("cancellation_rate"),
        "cancellation_rate", "outlet_name", "Cancellation rate by outlet",
        "Cancellation rate", "Outlet", charts_dir, "outlet_cancellation_rate.png",
        horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        outlet_performance.sort_values("no_show_rate"),
        "no_show_rate", "outlet_name", "No-show rate by outlet",
        "No-show rate", "Outlet", charts_dir, "outlet_no_show_rate.png",
        horizontal=True,
    ))
    chart_paths.append(_bar_chart(
        outlet_performance.sort_values("estimated_profit"),
        "estimated_profit", "outlet_name", "Estimated profit by outlet",
        "Estimated profit (INR)", "Outlet", charts_dir, "outlet_estimated_profit.png",
        horizontal=True,
    ))

    # Treatment/control comparisons are descriptive summaries only.
    group_summary = (
        appointments.groupby("experiment_group", observed=True, as_index=False)
        .agg(
            appointment_count=("appointment_id", "size"),
            completed_appointments=("appointment_status",
                                    lambda values: int(values.eq("completed").sum())),
            cancelled_appointments=("appointment_status",
                                    lambda values: int(values.eq("cancelled").sum())),
            no_show_appointments=("appointment_status",
                                  lambda values: int(values.eq("no_show").sum())),
            service_revenue=("service_revenue", "sum"),
            product_revenue=("product_revenue", "sum"),
            total_revenue=("total_revenue", "sum"),
            estimated_profit=("estimated_profit", "sum"),
            identified_customer_appointments=("customer_id", "count"),
            unique_identified_customers=("customer_id", "nunique"),
        )
    )
    outlet_counts_by_group = outlets["experiment_group"].astype(str).value_counts().to_dict()
    group_summary["outlet_count"] = (
        group_summary["experiment_group"].astype(str).map(outlet_counts_by_group)
    )
    group_summary["average_revenue_per_appointment"] = _safe_share(
        group_summary["total_revenue"], group_summary["appointment_count"],
    )
    group_status = (
        appointments.groupby(
            ["experiment_group", "appointment_status"], observed=True,
        ).size().rename("appointments").reset_index()
    )
    appointment_counts_by_group = (
        appointments["experiment_group"].astype(str).value_counts().to_dict()
    )
    group_status["within_group_percent"] = (
        group_status["appointments"].astype(float)
        / group_status["experiment_group"].astype(str)
        .map(appointment_counts_by_group).astype(float)
        * 100
    )
    tables["experiment_group_summary"] = _save_table(
        group_summary, tables_dir, "experiment_group_descriptive_summary.csv",
    )
    tables["experiment_status_distribution"] = _save_table(
        group_status, tables_dir, "experiment_group_status_distribution.csv",
    )
    chart_paths.append(_bar_chart(
        group_summary, "experiment_group", "average_revenue_per_appointment",
        "Descriptive average revenue per appointment by outlet group",
        "Outlet group", "Average revenue (INR)", charts_dir,
        "experiment_group_average_revenue.png",
    ))
    fig, axis = plt.subplots(figsize=(8, 5))
    status_pivot = group_status.pivot(
        index="experiment_group", columns="appointment_status",
        values="within_group_percent",
    ).fillna(0)
    status_pivot.plot(kind="bar", stacked=True, ax=axis)
    axis.set(title="Appointment status mix by outlet group (descriptive)",
             xlabel="Outlet group", ylabel="Percent of appointments")
    axis.legend(title="Status")
    chart_paths.append(_save_chart(fig, charts_dir, "experiment_group_status_mix.png"))

    # Data-quality review: keep every record and use IQR fences only as diagnostics.
    missing = tables["missing_values"]
    flagged_count = int(appointments["record_review_flag"].fillna(False).sum())
    revenue_flagged_count = int(
        appointments["revenue_validation_flag"].fillna(False).sum()
    )
    outlier_rows = []
    for column in REVENUE_FIELDS:
        values = pd.to_numeric(appointments[column], errors="coerce").dropna()
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        count = int(((values < lower) | (values > upper)).sum())
        outlier_rows.append({
            "field": column, "q1": q1, "q3": q3,
            "lower_iqr_fence": lower, "upper_iqr_fence": upper,
            "outside_fence_count": count,
            "note": "Descriptive flag only; no rows removed or changed.",
        })
    daily_values = daily_appointments["appointments"]
    daily_q1, daily_q3 = daily_values.quantile([0.25, 0.75])
    daily_iqr = daily_q3 - daily_q1
    unusual_days = int(
        ((daily_values < daily_q1 - 1.5 * daily_iqr)
         | (daily_values > daily_q3 + 1.5 * daily_iqr)).sum()
    )
    outlier_rows.append({
        "field": "daily_appointment_count", "q1": daily_q1, "q3": daily_q3,
        "lower_iqr_fence": daily_q1 - 1.5 * daily_iqr,
        "upper_iqr_fence": daily_q3 + 1.5 * daily_iqr,
        "outside_fence_count": unusual_days,
        "note": "Descriptive flag only; no dates removed or changed.",
    })
    outliers = pd.DataFrame(outlier_rows)
    unexpected_rows = []
    for column, expected in EXPECTED_CATEGORIES.items():
        values = appointments[column].astype("string").dropna()
        for value, count in values.value_counts().items():
            if str(value) not in expected:
                unexpected_rows.append({
                    "column": column, "unexpected_value": str(value),
                    "records": int(count),
                })
    canonical_service_labels = set(services["service_name"].astype(str))
    for value, count in appointments["service_name"].astype("string").value_counts().items():
        if value not in canonical_service_labels:
            unexpected_rows.append({
                "column": "service_name", "unexpected_value": str(value),
                "records": int(count),
            })
    unexpected = pd.DataFrame(
        unexpected_rows, columns=["column", "unexpected_value", "records"],
    )
    quality_summary = pd.DataFrame([
        ("Missing cells across all cleaned datasets", int(missing["missing_count"].sum())),
        ("Appointment records flagged for review", flagged_count),
        ("Records flagged for revenue validation", revenue_flagged_count),
        ("Revenue records with negative total revenue", int(appointments["total_revenue"].lt(0).sum())),
        ("Revenue records with missing total revenue", int(appointments["total_revenue"].isna().sum())),
        ("Days outside the 1.5 IQR appointment-count fence", unusual_days),
        ("Unexpected category values", len(unexpected_rows)),
    ], columns=["quality_check", "count"])
    tables["revenue_outlier_review"] = _save_table(
        outliers, tables_dir, "unusual_revenue_and_daily_counts.csv",
    )
    tables["unexpected_categories"] = _save_table(
        unexpected, tables_dir, "unexpected_categories.csv",
    )
    tables["data_quality_summary"] = _save_table(
        quality_summary, tables_dir, "data_quality_summary.csv",
    )

    # Summary report states findings as simulated and avoids causal language.
    status_lookup = status.set_index("appointment_status")["appointments"].to_dict()
    top_outlet = outlet_performance.iloc[0]
    top_category = revenue_by_category.iloc[0]
    top_service = service_summary.iloc[0]
    best_segment = segment_summary.sort_values(
        "average_revenue_per_completed_appointment", ascending=False,
    ).iloc[0]
    group_display = group_summary[[
        "experiment_group", "outlet_count", "appointment_count",
        "completed_appointments", "cancelled_appointments", "no_show_appointments",
        "total_revenue", "estimated_profit", "average_revenue_per_appointment",
        "identified_customer_appointments", "unique_identified_customers",
    ]]
    report = [
        "# Exploratory Data Analysis - Salon Experiment & Causal Analysis",
        "",
        "> **SYNTHETIC / SIMULATED DATA ONLY.** The findings below describe generated "
        "records, not actual salon performance or customers.",
        "",
        "## Scope",
        "",
        "This step is descriptive EDA only. It does not test statistical significance, "
        "estimate a treatment effect, or perform A/B testing, Difference-in-Differences, "
        "CUPED, machine learning, or dashboard work.",
        "",
        "## Dataset overview",
        "",
        _markdown_table(tables["dataset_overview"]),
        "",
        f"- Appointment date range: **{appointments['appointment_date'].min().date()} "
        f"to {appointments['appointment_date'].max().date()}**.",
        f"- Outlets: **{len(outlets)}**; customers: **{len(customers):,}**; "
        f"stylists: **{len(data['stylists']):,}**; services: **{len(services)}**.",
        f"- Missing cells across cleaned CSVs: **{int(missing['missing_count'].sum()):,}**.",
        "",
        "## Appointment patterns",
        "",
        f"- Synthetic status counts: **{status_lookup.get('completed', 0):,} completed**, "
        f"**{status_lookup.get('cancelled', 0):,} cancelled**, "
        f"**{status_lookup.get('no_show', 0):,} no-show**.",
        f"- Walk-in appointments: **{int((appointments['is_walkin']).sum()):,}**; "
        f"booked appointments: **{int((~appointments['is_walkin']).sum()):,}**.",
        "- Monthly and daily counts are available in the linked tables and charts; "
        "daily variation is descriptive and is not interpreted as causal.",
        "",
        "## Revenue and estimated profit",
        "",
        _markdown_table(revenue_summary),
        "",
        f"- Highest total-revenue outlet in this simulation: **{top_outlet['outlet_name']}** "
        f"(INR {top_outlet['total_revenue']:,.0f}).",
        f"- Highest-revenue category: **{top_category['service_category']}** "
        f"(INR {top_category['total_revenue']:,.0f}).",
        "- Revenue and estimated profit are reported separately; estimated profit is "
        "not presented as revenue.",
        "",
        "Charts: `monthly_revenue.png`, `outlet_revenue.png`, "
        "`service_category_revenue.png`, and `revenue_distribution.png`.",
        "",
        "## Customer and service insights",
        "",
        f"- The segment with the largest simulated average revenue per completed "
        f"appointment is **{best_segment['analysis_segment']}** "
        f"(INR {best_segment['average_revenue_per_completed_appointment']:,.0f}).",
        "- Repeat patterns count completed appointments only for nonmissing customer "
        "IDs. Missing IDs are not treated as customer identities; the patterns are "
        "limited to this simulated appointment period.",
        f"- Most popular service by completed appointment count: "
        f"**{top_service['service_name']}** "
        f"({int(top_service['completed_appointments']):,} completed appointments).",
        "- Service-level popularity and revenue are descriptive, based on the cleaned "
        "service labels and their stable service IDs.",
        "",
        "## Outlet comparisons",
        "",
        "Outlets differ in appointment volume, cancellation/no-show rates, revenue, "
        "and estimated profit in the generated data. These are descriptive differences "
        "only; they are not attributed to an outlet strategy or treated as causal.",
        "",
        _markdown_table(outlet_performance[[
            "outlet_name", "appointment_count", "completed_appointments",
            "cancellation_rate", "no_show_rate", "total_revenue",
            "estimated_profit", "average_revenue_per_appointment",
        ]], max_rows=22),
        "",
        "## Treatment and control: descriptive comparison only",
        "",
        "Outlet group summaries below are unadjusted descriptive totals/averages. "
        "They do not estimate a discount effect and do not establish that treatment "
        "caused any difference.",
        "",
        _markdown_table(group_display),
        "",
        "Appointment status by group is available in "
        "`experiment_group_status_distribution.csv`.",
        "",
        "## Data quality review",
        "",
        _markdown_table(quality_summary),
        "",
        "- Review flags and IQR fences are diagnostics; no flagged records or unusual "
        "values were dropped or winsorized.",
        "- Missing customer IDs for walk-ins remain unlinked. Other remaining missing "
        "fields include non-applicable fields and intentionally absent customer/outlet/"
        "stylist attributes.",
        "- Revenue validation flags come from the cleaning step; inspect the related "
        "cleaning report for their definitions.",
        "",
        "## Important charts",
        "",
    ]
    report.extend(f"- `../outputs/eda/charts/{filename}`" for filename in chart_paths)
    report.extend([
        "",
        "## Limitations",
        "",
        "- All records, locations/labels, counts, prices, revenue, and estimated costs "
        "are simulated. They are not observed business data.",
        "- Revenue reflects the generator's chosen pricing and discount assumptions; "
        "the simulation does not model an assumed demand response.",
        "- The 22 outlets are simulated and the outlet-level values should not be used "
        "to make operational decisions.",
        "- Missing customer IDs prevent linking some walk-in appointments; repeat "
        "patterns only cover identified synthetic IDs.",
        "- Group comparisons are descriptive only. No causal inference or significance "
        "testing has been performed.",
        "",
    ])
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    result = {
        **tables,
        "charts": chart_paths,
        "report_path": report_path,
        "output_dir": output_dir,
        "missing_values": tables["missing_values"],
    }
    print(f"EDA complete: {len(tables)} summary tables, {len(chart_paths)} charts.")
    print(f"Report: {report_path}")
    print(f"Tables: {tables_dir}")
    print(f"Charts: {charts_dir}")
    return result


if __name__ == "__main__":
    run_eda()
