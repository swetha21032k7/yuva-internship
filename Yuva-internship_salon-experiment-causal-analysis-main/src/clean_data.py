"""Inspect and clean the synthetic salon datasets without altering raw files."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd


CHUNK_SIZE = 25_000
APPOINTMENT_CATEGORICALS = [
    "appointment_status", "booking_channel", "is_walkin", "service_name",
    "service_category", "experiment_group", "experiment_period",
    "cancellation_reason", "outlet_id",
]
OTHER_CATEGORICALS = {
    "salon_customers_synthetic.csv": [
        "customer_gender", "customer_city", "customer_segment",
    ],
    "salon_outlets_synthetic.csv": ["outlet_location", "experiment_group"],
    "salon_stylists_synthetic.csv": ["outlet_id"],
    "salon_services_synthetic.csv": ["service_name", "service_category"],
}
ID_COLUMNS = {
    "appointment_id": r"APT\d{9}",
    "customer_id": r"CUS\d{6}",
    "service_id": r"SVC\d{3}",
    "stylist_id": r"STY\d{4}",
    "outlet_id": r"OUT\d{2}",
}
REVENUE_COLUMNS = [
    "service_revenue", "product_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost", "estimated_profit",
]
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
RAW_FILES = [
    "salon_appointments_synthetic.csv",
    "salon_customers_synthetic.csv",
    "salon_outlets_synthetic.csv",
    "salon_stylists_synthetic.csv",
    "salon_services_synthetic.csv",
]


def _read_csv(path: Path, chunksize: int | None = None):
    kwargs = {
        "dtype": {
            "appointment_id": str, "customer_id": str, "service_id": str,
            "stylist_id": str, "outlet_id": str,
        },
    }
    if chunksize is not None:
        kwargs["chunksize"] = chunksize
    return pd.read_csv(path, **kwargs)


def inspect_dimension(path: Path, categorical_columns: list[str]) -> dict:
    frame = _read_csv(path)
    categorical = {}
    for column in categorical_columns:
        if column in frame.columns:
            categorical[column] = sorted(
                {"<missing>" if pd.isna(value) else str(value)
                 for value in frame[column].unique()}
            )
    id_column = next(
        (column for column in ("customer_id", "stylist_id", "service_id", "outlet_id")
         if column in frame.columns),
        None,
    )
    return {
        "name": path.name,
        "rows": len(frame),
        "columns": list(frame.columns),
        "dtypes": {column: str(dtype) for column, dtype in frame.dtypes.items()},
        "missing": frame.isna().sum().to_dict(),
        "duplicate_rows": int(frame.duplicated().sum()),
        "duplicate_ids": int(frame[id_column].duplicated().sum()) if id_column else None,
        "categorical": categorical,
    }


def inspect_appointments(path: Path) -> dict:
    rows = 0
    columns: list[str] = []
    dtypes: dict[str, str] = {}
    missing: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    categorical_values: dict[str, set[str]] = {
        column: set() for column in APPOINTMENT_CATEGORICALS
    }
    seen_ids: set[str] = set()
    duplicate_ids: set[str] = set()
    seen_hashes: set[int] = set()
    duplicate_hashes: set[int] = set()
    duplicate_row_count = 0

    for chunk in _read_csv(path, chunksize=CHUNK_SIZE):
        if rows == 0:
            columns = list(chunk.columns)
            dtypes = {column: str(dtype) for column, dtype in chunk.dtypes.items()}
        rows += len(chunk)
        missing.update(chunk.isna().sum().to_dict())
        status_counts.update(
            chunk["appointment_status"].fillna("<missing>").value_counts().to_dict()
        )
        for column, values in categorical_values.items():
            if column in chunk.columns:
                values.update(
                    "<missing>" if pd.isna(value) else str(value)
                    for value in chunk[column].unique()
                )
        ids = chunk["appointment_id"].dropna()
        counts = ids.value_counts()
        duplicate_ids.update(counts[counts > 1].index.tolist())
        duplicate_ids.update(set(ids).intersection(seen_ids))
        seen_ids.update(ids)

        hashes = pd.util.hash_pandas_object(chunk, index=False).to_numpy(dtype=np.uint64)
        hash_counts = Counter(map(int, hashes))
        repeated_here = {value for value, count in hash_counts.items() if count > 1}
        repeated_before = set(hash_counts).intersection(seen_hashes)
        duplicate_hashes.update(repeated_here | repeated_before)
        duplicate_row_count += sum(
            max(0, count - 1) + int(value in seen_hashes)
            for value, count in hash_counts.items()
        )
        seen_hashes.update(hash_counts)

    return {
        "name": path.name,
        "rows": rows,
        "columns": columns,
        "dtypes": dtypes,
        "missing": dict(missing),
        "status_counts": dict(status_counts),
        "duplicate_rows": duplicate_row_count,
        "duplicate_ids": len(duplicate_ids),
        "duplicate_id_values": duplicate_ids,
        "duplicate_hash_values": duplicate_hashes,
        "categorical": {
            column: sorted(values) for column, values in categorical_values.items()
        },
    }


def format_overview(info: dict) -> list[str]:
    lines = [
        f"### `{info['name']}`",
        "",
        f"- Raw dimensions: **{info['rows']:,} rows × {len(info['columns'])} columns**",
        f"- Duplicate full rows: **{info['duplicate_rows']:,}**",
    ]
    if info["duplicate_ids"] is not None:
        lines.append(f"- Duplicate ID values: **{info['duplicate_ids']:,}**")
    lines.extend(["", "| Column | Raw CSV type | Missing |", "|---|---|---:|"])
    lines.extend(
        f"| `{column}` | `{info['dtypes'].get(column, 'unknown')}` | "
        f"{info['missing'].get(column, 0):,} |"
        for column in info["columns"]
    )
    lines.extend(["", "Unique values in important categorical columns:"])
    if info["categorical"]:
        for column, values in info["categorical"].items():
            lines.append(f"- `{column}` ({len(values)}): " + ", ".join(values))
    else:
        lines.append("- None selected.")
    lines.append("")
    return lines


def _append_reason(reasons: pd.Series, mask: pd.Series, label: str) -> pd.Series:
    if mask.any():
        existing = reasons.loc[mask]
        reasons.loc[mask] = np.where(existing.eq(""), label, existing + "; " + label)
    return reasons


def clean_appointments(
    raw_path: Path,
    clean_path: Path,
    canonical_service_names: dict[str, str],
    duplicate_ids: set[str],
    duplicate_hashes: set[int],
) -> dict:
    totals: Counter[str] = Counter()
    missing_after: Counter[str] = Counter()
    standardized_names: Counter[str] = Counter()
    status_after: Counter[str] = Counter()
    raw_rows = 0
    clean_rows = 0

    for chunk in _read_csv(raw_path, chunksize=CHUNK_SIZE):
        raw_rows += len(chunk)
        original_hashes = pd.util.hash_pandas_object(chunk, index=False).to_numpy(dtype=np.uint64)
        row_duplicate_mask = pd.Series(
            [int(value) in duplicate_hashes for value in original_hashes],
            index=chunk.index,
        )
        id_duplicate_mask = chunk["appointment_id"].isin(duplicate_ids)
        chunk["appointment_status_original"] = chunk["appointment_status"]
        chunk["service_name_original"] = chunk["service_name"]

        marker = chunk["cancellation_reason"].eq(NO_SHOW_MARKER).fillna(False)
        status_correction = (
            marker & chunk["appointment_status"].eq("cancelled").fillna(False)
        )
        chunk.loc[status_correction, "appointment_status"] = "no_show"
        chunk["appointment_status_corrected"] = status_correction.astype(bool)
        status_after.update(chunk["appointment_status"].value_counts().to_dict())

        original_service = chunk["service_name"].astype("string")
        mapped_service = original_service.replace(SERVICE_ALIASES)
        standardized_mask = mapped_service.ne(original_service).fillna(False)
        for value, count in original_service.loc[standardized_mask].value_counts().items():
            standardized_names[str(value)] += int(count)
        chunk["service_name"] = mapped_service.astype(object)
        canonical = chunk["service_id"].map(canonical_service_names)
        unknown_service = chunk["service_name"].ne(canonical).fillna(True)

        numeric = {}
        for column in REVENUE_COLUMNS + ["service_price"]:
            numeric[column] = pd.to_numeric(chunk[column], errors="raise")
        revenue_missing = chunk[REVENUE_COLUMNS].isna().any(axis=1)
        revenue_negative = pd.Series(False, index=chunk.index)
        for column in REVENUE_COLUMNS + ["service_price"]:
            revenue_negative |= numeric[column].lt(0)
        total_mismatch = ~np.isclose(
            numeric["total_revenue"].to_numpy(dtype=float),
            (numeric["service_revenue"] + numeric["product_revenue"]).to_numpy(dtype=float),
            rtol=1e-9, atol=1e-6, equal_nan=True,
        )
        profit_mismatch = ~np.isclose(
            numeric["estimated_profit"].to_numpy(dtype=float),
            (
                numeric["total_revenue"]
                - numeric["estimated_service_cost"]
                - numeric["estimated_product_cost"]
            ).to_numpy(dtype=float),
            rtol=1e-9, atol=1e-6, equal_nan=True,
        )
        revenue_math_mismatch = pd.Series(
            total_mismatch | profit_mismatch, index=chunk.index,
        )
        revenue_flag = revenue_missing | revenue_negative | revenue_math_mismatch
        totals["missing_financial_rows"] += int(revenue_missing.sum())
        totals["negative_financial_values"] += int(revenue_negative.sum())
        totals["revenue_calculation_mismatches"] += int(revenue_math_mismatch.sum())

        date_values = pd.to_datetime(chunk["appointment_date"], errors="raise")
        chunk["appointment_date"] = date_values
        time_missing = chunk["appointment_time"].isna()
        time_valid = chunk["appointment_time"].astype("string").str.fullmatch(
            r"(?:[01]\d|2[0-3]):[0-5]\d", na=False,
        )
        time_invalid = ~time_missing & ~time_valid
        nonwalkin_missing_customer = (
            chunk["customer_id"].isna() & ~chunk["is_walkin"].fillna(False)
        )
        status_review = (
            chunk["appointment_status"].eq("cancelled")
            & (
                chunk["cancellation_reason"].isna()
                | chunk["cancellation_reason"].eq("Other")
            )
        )
        invalid_ids = pd.Series(False, index=chunk.index)
        for column, pattern in ID_COLUMNS.items():
            values = chunk[column].astype("string")
            invalid_ids |= values.notna() & ~values.str.fullmatch(pattern, na=False)

        reasons = pd.Series("", index=chunk.index, dtype="string")
        reasons = _append_reason(reasons, time_missing, "appointment_time missing")
        reasons = _append_reason(reasons, time_invalid, "invalid appointment_time")
        reasons = _append_reason(reasons, nonwalkin_missing_customer, "non-walk-in customer_id missing")
        reasons = _append_reason(reasons, status_review, "cancelled status reason needs review")
        reasons = _append_reason(reasons, unknown_service, "service label does not match service_id")
        reasons = _append_reason(reasons, invalid_ids, "ID format invalid")
        reasons = _append_reason(reasons, id_duplicate_mask, "duplicate appointment_id")
        reasons = _append_reason(reasons, row_duplicate_mask, "duplicate full raw row")
        reasons = _append_reason(reasons, revenue_flag, "revenue validation issue")
        chunk["appointment_status_review_flag"] = status_review.astype(bool)
        chunk["revenue_validation_flag"] = revenue_flag.astype(bool)
        chunk["record_review_flag"] = reasons.ne("").astype(bool)
        chunk["record_review_reasons"] = reasons.replace("", "none")

        totals["status_corrected_rows"] += int(status_correction.sum())
        totals["service_labels_standardized"] += int(standardized_mask.sum())
        totals["status_review_rows"] += int(status_review.sum())
        totals["time_missing_rows"] += int(time_missing.sum())
        totals["time_invalid_rows"] += int(time_invalid.sum())
        totals["nonwalkin_missing_customer_rows"] += int(nonwalkin_missing_customer.sum())
        totals["invalid_id_rows"] += int(invalid_ids.sum())
        totals["manual_review_rows"] += int(chunk["record_review_flag"].sum())
        missing_after.update(chunk.isna().sum().to_dict())
        clean_rows += len(chunk)
        chunk.to_csv(
            clean_path,
            mode="w" if clean_rows == len(chunk) else "a",
            header=clean_rows == len(chunk),
            index=False,
            date_format="%Y-%m-%d",
        )

    if raw_rows != clean_rows:
        raise RuntimeError(f"Cleaning changed row count: raw={raw_rows}, clean={clean_rows}")
    totals["raw_rows"] = raw_rows
    totals["cleaned_rows"] = clean_rows
    totals["missing_after"] = missing_after
    totals["standardized_names"] = standardized_names
    totals["status_after"] = dict(status_after)
    return totals


def clean_dimension_file(raw_path: Path, clean_path: Path) -> dict:
    frame = _read_csv(raw_path)
    for column in ("customer_id", "outlet_id", "stylist_id", "service_id"):
        if column in frame.columns:
            frame[column] = frame[column].astype("string")
    for column in (
        "customer_age", "customer_previous_visits",
        "stylist_experience_years", "service_duration_minutes", "service_price",
    ):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="raise")
    frame.to_csv(clean_path, index=False)
    return {
        "rows": len(frame),
        "columns": len(frame.columns),
        "missing": frame.isna().sum().to_dict(),
    }


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_dir = project_root / "data" / "raw"
    processed_dir = project_root / "data" / "processed"
    report_path = project_root / "reports" / "data_cleaning_report.md"
    processed_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    raw_paths = {name: raw_dir / name for name in RAW_FILES}
    missing_files = [name for name, path in raw_paths.items() if not path.is_file()]
    if missing_files:
        raise FileNotFoundError("Required raw datasets missing: " + ", ".join(missing_files))

    appointment_info = inspect_appointments(raw_paths["salon_appointments_synthetic.csv"])
    dimension_infos = {
        name: inspect_dimension(path, OTHER_CATEGORICALS[name])
        for name, path in raw_paths.items()
        if name != "salon_appointments_synthetic.csv"
    }
    raw_missing_total = sum(sum(info["missing"].values()) for info in [
        appointment_info, *dimension_infos.values(),
    ])
    service_dimension = _read_csv(raw_paths["salon_services_synthetic.csv"])
    canonical_service_names = service_dimension.set_index("service_id")["service_name"].to_dict()

    report = [
        "# Data Cleaning and Preprocessing Report",
        "",
        "> All source records are SYNTHETIC / SIMULATED. Raw files were read only; "
        "they were not modified or overwritten.",
        "",
        "## 1. Raw dataset overview",
        "",
    ]
    report.extend(format_overview(appointment_info))
    for name in RAW_FILES:
        if name != "salon_appointments_synthetic.csv":
            report.extend(format_overview(dimension_infos[name]))

    report.extend([
        "## 2. Missing values",
        "",
        f"Total missing cells across the five raw datasets: **{raw_missing_total:,}**.",
        "The raw missing-value counts above list every column. Missing fields are "
        "not imputed: missing walk-in customer IDs remain missing, and missing "
        "demographics, appointment time, location, stylist experience, and "
        "non-applicable cancellation/product fields are preserved. No customer "
        "information is invented. Missing appointment times and unresolved "
        "non-walk-in customer IDs are flagged for review.",
        "",
        "The cleaned appointment CSV adds audit columns; its missing values are "
        "reported in the final cleaned dimensions section. Existing missingness "
        "is otherwise retained.",
        "",
        "## 3. Duplicate records",
        "",
        f"- Raw appointment duplicate IDs: **{appointment_info['duplicate_ids']:,}**.",
        f"- Raw exact duplicate appointment rows: **{appointment_info['duplicate_rows']:,}**.",
        "- No rows are removed automatically. Any duplicate IDs/full rows are retained "
        "and flagged for review; the current raw data contains none.",
        "- Dimension duplicates are shown in the raw overview. No dimension rows are removed.",
        "",
        "## 4. Service-name standardization",
        "",
        "`service_name_original` preserves the raw label. Only these explicitly "
        "equivalent aliases are normalized; all other unknown labels are retained "
        "and flagged. `service_id` remains the stable join key.",
        "",
        "| Original alias | Standard service name | Occurrences |",
        "|---|---|---:|",
    ])
    original_labels = appointment_info["categorical"].get("service_name", [])
    alias_counts: Counter[str] = Counter()
    for chunk in _read_csv(
        raw_paths["salon_appointments_synthetic.csv"], chunksize=CHUNK_SIZE,
    ):
        for alias, count in chunk["service_name"].value_counts().items():
            if alias in SERVICE_ALIASES:
                alias_counts[str(alias)] += int(count)
    for alias, canonical in SERVICE_ALIASES.items():
        report.append(f"| `{alias}` | `{canonical}` | {alias_counts.get(alias, 0):,} |")
    report.extend([
        "",
        f"Unique raw service labels observed: {len(original_labels)}. "
        "Distinct service IDs/categories are not merged.",
        "",
        "## 5. Appointment-status review",
        "",
        f"- Raw status values: {', '.join(appointment_info['categorical'].get('appointment_status', []))}.",
        f"- **{NO_SHOW_MARKER}** is an explicit supporting column value in this simulated "
        "dataset. Rows with that exact cancellation reason and raw status `cancelled` "
        "are reclassified to `no_show`.",
        "- `appointment_status_original` retains the source label and "
        "`appointment_status_corrected` records whether the rule changed it.",
        "- Other cancelled records remain cancelled. A cancelled row with a missing or "
        "`Other` reason is preserved and gets `appointment_status_review_flag=true`; "
        "no status is inferred from incomplete evidence.",
        "- Raw status counts: "
        + "; ".join(
            f"{status}={count:,}"
            for status, count in sorted(appointment_info["status_counts"].items())
        ),
        "",
        "## 6. Revenue validation findings",
        "",
        "The script checks missing and negative financial values and compares "
        "`total_revenue` with service plus product revenue, and `estimated_profit` "
        "with total revenue less the two estimated costs. Financial values are not "
        "silently changed. Any detected issue is retained, flagged in "
        "`revenue_validation_flag` and `record_review_reasons`, and summarized below.",
        "",
        "## 7. Cleaning decisions and reasons",
        "",
        "- Appointment dates are parsed as dates and written as ISO `YYYY-MM-DD`; "
        "unparseable dates stop the script rather than being silently nulled.",
        "- Appointment times are validated as 24-hour `HH:MM`. Missing or malformed "
        "times remain unchanged and are flagged.",
        "- Numeric financial and dimension fields are parsed strictly; invalid "
        "numeric text raises an error instead of being silently coerced.",
        "- IDs are read as strings and checked against the generated ID formats. "
        "They are not rewritten.",
        "- The only status correction uses the explicit no-show marker. The only "
        "service-label changes use the documented exact alias map.",
        "- Cleaned dimension files preserve all rows and values; identifiers and "
        "numeric columns are kept as appropriate types.",
        "",
        "## 8. Records removed",
        "",
        "**0 records removed.** Duplicate records, if present in another input, "
        "are retained and flagged rather than automatically deleted.",
        "",
        "## 9. Records flagged for manual review",
        "",
        "A record is flagged for a missing/invalid appointment time, a missing "
        "customer ID on a non-walk-in, an ambiguous cancellation reason, an "
        "unknown service label, invalid/duplicate IDs or full rows, or a financial "
        "validation issue. Missing walk-in customer IDs are allowed and not flagged "
        "for that reason. See `record_review_reasons` in the cleaned appointment file.",
        "",
        "## 10. Final cleaned dataset dimensions and missing values",
        "",
        "| Cleaned file | Rows | Columns |",
        "|---|---:|---:|",
    ])

    appointment_stats = clean_appointments(
        raw_paths["salon_appointments_synthetic.csv"],
        processed_dir / "salon_appointments_cleaned.csv",
        canonical_service_names,
        appointment_info["duplicate_id_values"],
        appointment_info["duplicate_hash_values"],
    )
    cleaned_dimensions: dict[str, dict] = {}
    for raw_name in RAW_FILES:
        if raw_name == "salon_appointments_synthetic.csv":
            cleaned_name = "salon_appointments_cleaned.csv"
            rows = appointment_stats["cleaned_rows"]
            columns = len(appointment_info["columns"]) + 7
            missing = appointment_stats["missing_after"]
        else:
            cleaned_name = raw_name.replace("_synthetic.csv", "_cleaned.csv")
            cleaned_dimensions[cleaned_name] = clean_dimension_file(
                raw_paths[raw_name], processed_dir / cleaned_name,
            )
            rows = cleaned_dimensions[cleaned_name]["rows"]
            columns = cleaned_dimensions[cleaned_name]["columns"]
            missing = cleaned_dimensions[cleaned_name]["missing"]
        report.append(f"| `{cleaned_name}` | {rows:,} | {columns} |")
        report.append("")
        report.append(f"Missing values in `{cleaned_name}`:")
        report.extend(
            f"- `{column}`: {count:,}"
            for column, count in missing.items()
        )
        report.append("")

    cleaned_missing_total = sum(appointment_stats["missing_after"].values()) + sum(
        sum(info["missing"].values()) for info in cleaned_dimensions.values()
    )
    report.extend([
        "## 11. Remaining data-quality limitations",
        "",
        f"- Appointment rows retained: **{appointment_stats['raw_rows']:,} raw → "
        f"{appointment_stats['cleaned_rows']:,} cleaned**.",
        f"- Service labels standardized: **{appointment_stats['service_labels_standardized']:,}**.",
        f"- Explicitly marked no-shows reclassified: **{appointment_stats['status_corrected_rows']:,}**.",
        "- Cleaned status counts: "
        + "; ".join(
            f"{status}={count:,}"
            for status, count in sorted(appointment_stats["status_after"].items())
        ),
        f"- Appointment rows flagged for review: **{appointment_stats['manual_review_rows']:,}**.",
        f"- Total missing cells across the five cleaned datasets: **{cleaned_missing_total:,}**.",
        f"- Missing appointment times: **{appointment_stats['time_missing_rows']:,}**; "
        f"invalid nonmissing times: **{appointment_stats['time_invalid_rows']:,}**.",
        f"- Non-walk-in records missing customer IDs: "
        f"**{appointment_stats['nonwalkin_missing_customer_rows']:,}**.",
        f"- Rows with missing financial fields: **{appointment_stats['missing_financial_rows']:,}**; "
        f"rows with negative financial values: **{appointment_stats['negative_financial_values']:,}**; "
        f"rows with calculation inconsistencies: **{appointment_stats['revenue_calculation_mismatches']:,}**.",
        "- Some customer attributes, appointment times, stylist experience, and outlet "
        "locations remain missing. The data is simulated; corrected labels and "
        "financial estimates do not establish real business facts.",
        "",
        "No EDA, A/B testing, Difference-in-Differences, CUPED, machine learning, "
        "or dashboard work is performed in this step.",
    ])
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    print("Cleaning completed; raw files were not modified.")
    print(f"Appointments: {appointment_stats['raw_rows']:,} raw -> "
          f"{appointment_stats['cleaned_rows']:,} cleaned; 0 records removed.")
    print(f"Service labels standardized: {appointment_stats['service_labels_standardized']:,}")
    print(f"No-show status corrections: {appointment_stats['status_corrected_rows']:,}")
    print(f"Rows flagged for manual review: {appointment_stats['manual_review_rows']:,}")
    print(f"Cleaning report: {report_path}")
    print(f"Processed datasets: {processed_dir}")


if __name__ == "__main__":
    main()
