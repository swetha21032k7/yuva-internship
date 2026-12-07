"""Generate reproducible, explicitly synthetic salon appointment data."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


SEED = 20250308
N_APPOINTMENTS = 300_000
N_CUSTOMERS = 40_000
N_OUTLETS = 22
STYLISTS_PER_OUTLET = 8
CHUNK_SIZE = 25_000
PRE_START = pd.Timestamp("2025-01-01")
PRE_END = pd.Timestamp("2025-06-30")
EXPERIMENT_START = pd.Timestamp("2025-07-01")
EXPERIMENT_END = pd.Timestamp("2025-12-31")

OUTLET_LOCATIONS = [
    "Gandhipuram", "RS Puram", "Peelamedu", "Saibaba Colony",
    "Race Course", "Town Hall", "Singanallur", "Saravanampatti",
    "Vadavalli", "Koundampalayam", "Ramanathapuram", "Ukkadam",
    "Kuniyamuthur", "Ganapathy", "Hope College", "Sitra",
    "Thudiyalur", "Kalapatti", "Podanur", "Sulur",
    "Perur", "Kovaipudur",
]

SERVICES = [
    ("SVC001", "Haircut - Classic", "Haircut", 30, 350),
    ("SVC002", "Haircut - Styling", "Haircut", 45, 650),
    ("SVC003", "Haircut - Kids", "Haircut", 25, 300),
    ("SVC004", "Hair Spa - Express", "Hair Spa", 45, 900),
    ("SVC005", "Hair Spa - Deep Conditioning", "Hair Spa", 75, 1800),
    ("SVC006", "Hair Spa - Scalp Therapy", "Hair Spa", 60, 1500),
    ("SVC007", "Facial - Classic", "Facial", 60, 1400),
    ("SVC008", "Facial - Hydrating", "Facial", 75, 2200),
    ("SVC009", "Facial - Premium", "Facial", 90, 3200),
    ("SVC010", "Bridal - Consultation", "Bridal", 45, 1200),
    ("SVC011", "Bridal - Makeup", "Bridal", 150, 8500),
    ("SVC012", "Bridal - Package", "Bridal", 240, 15000),
    ("SVC013", "Hair Coloring - Root Touch-up", "Hair Coloring", 90, 2200),
    ("SVC014", "Hair Coloring - Global", "Hair Coloring", 150, 4800),
    ("SVC015", "Hair Coloring - Highlights", "Hair Coloring", 180, 6800),
    ("SVC016", "Skin Care - Cleanup", "Skin Care", 45, 800),
    ("SVC017", "Skin Care - Detan", "Skin Care", 60, 1300),
    ("SVC018", "Skin Care - Consultation", "Skin Care", 30, 500),
]

PRODUCTS = [
    "Shampoo", "Conditioner", "Hair Serum", "Hair Mask",
    "Face Cleanser", "Moisturizer", "Sunscreen",
]

APPOINTMENT_COLUMNS = [
    "appointment_id", "appointment_date", "appointment_time",
    "appointment_status", "booking_channel", "is_walkin",
    "cancellation_reason", "customer_id", "customer_age",
    "customer_gender", "customer_city", "customer_segment",
    "customer_previous_visits", "service_id", "service_name",
    "service_category", "service_duration_minutes", "service_price",
    "stylist_id", "stylist_experience_years", "outlet_id",
    "outlet_name", "outlet_location", "product_sold",
    "product_revenue", "service_revenue", "total_revenue",
    "estimated_service_cost", "estimated_product_cost",
    "estimated_profit", "experiment_group", "treatment_applied",
    "discount_percentage", "pre_experiment_revenue", "experiment_period",
]


def build_dimensions(rng: np.random.Generator) -> tuple[pd.DataFrame, ...]:
    """Create the synthetic customer, outlet, stylist, and service dimensions."""
    outlet_ids = [f"OUT{i:02d}" for i in range(1, N_OUTLETS + 1)]
    shuffled = rng.permutation(outlet_ids)
    groups = {outlet_id: ("treatment" if i < N_OUTLETS // 2 else "control")
              for i, outlet_id in enumerate(shuffled)}
    outlets = pd.DataFrame({
        "outlet_id": outlet_ids,
        "outlet_name": [f"Coimbatore Salon Studio {i:02d}" for i in range(1, N_OUTLETS + 1)],
        "outlet_location": OUTLET_LOCATIONS,
        "experiment_group": [groups[outlet_id] for outlet_id in outlet_ids],
    })

    customer_age = rng.integers(18, 76, size=N_CUSTOMERS)
    customer_gender = rng.choice(
        ["Female", "Male", "Non-binary", "Prefer not to say"],
        size=N_CUSTOMERS, p=[0.57, 0.39, 0.01, 0.03],
    ).astype(object)
    customer_city = rng.choice(
        ["Coimbatore", "Pollachi", "Tiruppur", "Mettupalayam", "Other"],
        size=N_CUSTOMERS, p=[0.78, 0.08, 0.08, 0.04, 0.02],
    ).astype(object)
    customer_segment = rng.choice(
        ["New", "Regular", "Loyal"], size=N_CUSTOMERS, p=[0.25, 0.50, 0.25],
    ).astype(object)
    customer_previous_visits = rng.integers(0, 61, size=N_CUSTOMERS)

    def set_missing(values: np.ndarray, rate: float) -> None:
        values[rng.random(N_CUSTOMERS) < rate] = None

    set_missing(customer_gender, 0.01)
    set_missing(customer_city, 0.015)
    set_missing(customer_segment, 0.01)
    age_missing = rng.random(N_CUSTOMERS) < 0.02
    visits_missing = rng.random(N_CUSTOMERS) < 0.02
    customers = pd.DataFrame({
        "customer_id": [f"CUS{i:06d}" for i in range(1, N_CUSTOMERS + 1)],
        "customer_age": pd.array(
            [pd.NA if missing else int(age) for age, missing in zip(customer_age, age_missing)],
            dtype="Int64",
        ),
        "customer_gender": customer_gender,
        "customer_city": customer_city,
        "customer_segment": customer_segment,
        "customer_previous_visits": pd.array(
            [pd.NA if missing else int(visits) for visits, missing
             in zip(customer_previous_visits, visits_missing)],
            dtype="Int64",
        ),
    })

    stylist_rows = []
    for outlet_index, outlet_id in enumerate(outlet_ids):
        for stylist_number in range(1, STYLISTS_PER_OUTLET + 1):
            stylist_rows.append({
                "stylist_id": f"STY{outlet_index + 1:02d}{stylist_number:02d}",
                "outlet_id": outlet_id,
                "stylist_experience_years": int(rng.integers(1, 21)),
            })
    stylists = pd.DataFrame(stylist_rows)

    services = pd.DataFrame(
        SERVICES,
        columns=[
            "service_id", "service_name", "service_category",
            "service_duration_minutes", "service_price",
        ],
    )
    return customers, outlets, stylists, services


def weighted_dates(
    rng: np.random.Generator, start: pd.Timestamp, end: pd.Timestamp, size: int,
) -> np.ndarray:
    dates = pd.date_range(start, end, freq="D")
    weights = np.where(dates.day_of_week >= 5, 1.35, 1.0).astype(float)
    weights /= weights.sum()
    return dates.to_numpy()[rng.choice(len(dates), size=size, p=weights)]


def make_appointment_chunk(
    rng: np.random.Generator,
    count: int,
    dates: np.ndarray,
    first_appointment_number: int,
    customers: pd.DataFrame,
    outlets: pd.DataFrame,
    stylists: pd.DataFrame,
    services: pd.DataFrame,
    outlet_probabilities: np.ndarray,
    pre_revenue_by_outlet: dict[str, float] | None,
    period: str,
) -> pd.DataFrame:
    outlet_indexes = rng.choice(N_OUTLETS, size=count, p=outlet_probabilities)
    outlet_ids = outlets["outlet_id"].to_numpy()[outlet_indexes]
    service_indexes = rng.integers(0, len(services), size=count)
    customer_indexes = rng.integers(0, N_CUSTOMERS, size=count)
    customer_rows = customers.iloc[customer_indexes]

    channels = rng.choice(
        ["Walk-in", "Website", "Phone", "App"],
        size=count, p=[0.28, 0.23, 0.18, 0.31],
    )
    is_walkin = channels == "Walk-in"
    customer_id = customer_rows["customer_id"].to_numpy(dtype=object)
    unlinked_walkin = is_walkin & (rng.random(count) < 0.14)
    customer_id[unlinked_walkin] = None

    true_status = rng.choice(
        ["completed", "cancelled", "no_show"],
        size=count, p=[0.86, 0.09, 0.05],
    ).astype(object)
    misrecorded_no_show = (true_status == "no_show") & (rng.random(count) < 0.18)
    appointment_status = true_status.copy()
    appointment_status[misrecorded_no_show] = "cancelled"

    outlet_group = outlets["experiment_group"].to_numpy()[outlet_indexes]
    treatment_applied = (outlet_group == "treatment") & (period == "experiment")
    discount_percentage = np.zeros(count, dtype=float)
    discount_percentage[treatment_applied] = rng.choice(
        [5.0, 10.0, 15.0], size=int(treatment_applied.sum()), p=[0.45, 0.40, 0.15],
    )

    service_price = services["service_price"].to_numpy(dtype=float)[service_indexes]
    completed = appointment_status == "completed"
    service_revenue = np.where(
        completed, service_price * (1 - discount_percentage / 100), 0.0,
    )
    product_sold_mask = completed & (rng.random(count) < 0.22)
    product_sold = np.full(count, None, dtype=object)
    product_sold[product_sold_mask] = rng.choice(
        PRODUCTS, size=int(product_sold_mask.sum()),
    )
    product_revenue = np.zeros(count, dtype=float)
    product_revenue[product_sold_mask] = rng.choice(
        [350.0, 550.0, 800.0, 1200.0], size=int(product_sold_mask.sum()),
        p=[0.30, 0.35, 0.25, 0.10],
    )
    total_revenue = service_revenue + product_revenue
    estimated_service_cost = service_revenue * rng.uniform(0.28, 0.42, size=count)
    estimated_product_cost = product_revenue * rng.uniform(0.50, 0.68, size=count)
    estimated_profit = total_revenue - estimated_service_cost - estimated_product_cost

    cancellation_reason = np.full(count, None, dtype=object)
    cancelled = appointment_status == "cancelled"
    cancellation_reason[cancelled & misrecorded_no_show] = "No-show (misrecorded as cancelled)"
    regular_cancellations = cancelled & ~misrecorded_no_show
    cancellation_reason[regular_cancellations] = rng.choice(
        ["Customer schedule", "Service unavailable", "Other"],
        size=int(regular_cancellations.sum()),
    )
    cancellation_reason[appointment_status == "no_show"] = "No-show"

    service_names = services["service_name"].to_numpy(dtype=object)[service_indexes].copy()
    inconsistent_labels = {
        0: ("Hair Cut - Classic", "Haircut Classic"),
        4: ("Hair Spa - Deep Condition", "Deep Conditioning Hair Spa"),
        10: ("Bridal Makeup", "Bridal - Make Up"),
        13: ("Hair Colouring - Global", "Global Hair Color"),
    }
    for service_index, aliases in inconsistent_labels.items():
        alias_mask = (service_indexes == service_index) & (outlet_indexes % 3 == 0)
        if alias_mask.any():
            alias_choice = rng.integers(0, len(aliases), size=int(alias_mask.sum()))
            service_names[alias_mask] = np.asarray(aliases, dtype=object)[alias_choice]

    stylist_indexes = outlet_indexes * STYLISTS_PER_OUTLET + rng.integers(
        0, STYLISTS_PER_OUTLET, size=count,
    )
    location = outlets["outlet_location"].to_numpy(dtype=object)[outlet_indexes].copy()
    location[rng.random(count) < 0.003] = None
    experience = stylists["stylist_experience_years"].to_numpy()[stylist_indexes].astype(float)
    experience[rng.random(count) < 0.005] = np.nan

    if period == "experiment":
        pre_experiment_revenue = np.array(
            [pre_revenue_by_outlet[outlet_id] for outlet_id in outlet_ids],
            dtype=float,
        )
    else:
        pre_experiment_revenue = np.full(count, np.nan)

    hours = rng.integers(9, 21, size=count)
    minutes = rng.choice([0, 15, 30, 45], size=count)
    appointment_time = np.array(
        [f"{hour:02d}:{minute:02d}" for hour, minute in zip(hours, minutes)],
        dtype=object,
    )
    appointment_time[rng.random(count) < 0.002] = None

    return pd.DataFrame({
        "appointment_id": [
            f"APT{i:09d}" for i in range(
                first_appointment_number, first_appointment_number + count,
            )
        ],
        "appointment_date": pd.to_datetime(dates).strftime("%Y-%m-%d"),
        "appointment_time": appointment_time,
        "appointment_status": appointment_status,
        "booking_channel": channels,
        "is_walkin": is_walkin,
        "cancellation_reason": cancellation_reason,
        "customer_id": customer_id,
        "customer_age": customer_rows["customer_age"].to_numpy(),
        "customer_gender": customer_rows["customer_gender"].to_numpy(),
        "customer_city": customer_rows["customer_city"].to_numpy(),
        "customer_segment": customer_rows["customer_segment"].to_numpy(),
        "customer_previous_visits": customer_rows["customer_previous_visits"].to_numpy(),
        "service_id": services["service_id"].to_numpy()[service_indexes],
        "service_name": service_names,
        "service_category": services["service_category"].to_numpy()[service_indexes],
        "service_duration_minutes": services["service_duration_minutes"].to_numpy()[service_indexes],
        "service_price": service_price,
        "stylist_id": stylists["stylist_id"].to_numpy()[stylist_indexes],
        "stylist_experience_years": experience,
        "outlet_id": outlet_ids,
        "outlet_name": outlets["outlet_name"].to_numpy()[outlet_indexes],
        "outlet_location": location,
        "product_sold": product_sold,
        "product_revenue": product_revenue,
        "service_revenue": service_revenue,
        "total_revenue": total_revenue,
        "estimated_service_cost": estimated_service_cost,
        "estimated_product_cost": estimated_product_cost,
        "estimated_profit": estimated_profit,
        "experiment_group": outlet_group,
        "treatment_applied": treatment_applied,
        "discount_percentage": discount_percentage,
        "pre_experiment_revenue": pre_experiment_revenue,
        "experiment_period": period,
    }, columns=APPOINTMENT_COLUMNS)


def write_period(
    output_path: Path,
    rng: np.random.Generator,
    period: str,
    total_count: int,
    start_number: int,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
    customers: pd.DataFrame,
    outlets: pd.DataFrame,
    stylists: pd.DataFrame,
    services: pd.DataFrame,
    outlet_probabilities: np.ndarray,
    pre_revenue_by_outlet: dict[str, float] | None,
) -> dict[str, float]:
    outlet_revenue: dict[str, float] = {key: 0.0 for key in outlets["outlet_id"]}
    written = 0
    while written < total_count:
        count = min(CHUNK_SIZE, total_count - written)
        chunk = make_appointment_chunk(
            rng=rng,
            count=count,
            dates=weighted_dates(rng, start_date, end_date, count),
            first_appointment_number=start_number + written,
            customers=customers,
            outlets=outlets,
            stylists=stylists,
            services=services,
            outlet_probabilities=outlet_probabilities,
            pre_revenue_by_outlet=pre_revenue_by_outlet,
            period=period,
        )
        chunk.to_csv(
            output_path,
            mode="w" if start_number + written == 1 else "a",
            header=start_number + written == 1,
            index=False,
        )
        if period == "pre_experiment":
            totals = chunk.groupby("outlet_id", sort=False)["total_revenue"].sum()
            for outlet_id, revenue in totals.items():
                outlet_revenue[outlet_id] += float(revenue)
        written += count
    if period == "pre_experiment":
        n_days = (end_date - start_date).days + 1
        return {outlet_id: revenue / n_days for outlet_id, revenue in outlet_revenue.items()}
    return {}


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_dir = project_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    customers, outlets, stylists, services = build_dimensions(rng)

    customers.to_csv(raw_dir / "salon_customers_synthetic.csv", index=False)
    outlets.to_csv(raw_dir / "salon_outlets_synthetic.csv", index=False)
    stylists.to_csv(raw_dir / "salon_stylists_synthetic.csv", index=False)
    services.to_csv(raw_dir / "salon_services_synthetic.csv", index=False)

    outlet_probabilities = rng.lognormal(mean=0.0, sigma=0.22, size=N_OUTLETS)
    outlet_probabilities /= outlet_probabilities.sum()
    appointments_path = raw_dir / "salon_appointments_synthetic.csv"
    pre_count = N_APPOINTMENTS // 2
    experiment_count = N_APPOINTMENTS - pre_count
    pre_revenue_by_outlet = write_period(
        appointments_path, rng, "pre_experiment", pre_count, 1,
        PRE_START, PRE_END, customers, outlets, stylists, services,
        outlet_probabilities, None,
    )
    write_period(
        appointments_path, rng, "experiment", experiment_count, pre_count + 1,
        EXPERIMENT_START, EXPERIMENT_END, customers, outlets, stylists, services,
        outlet_probabilities, pre_revenue_by_outlet,
    )

    print(f"SYNTHETIC data generated with seed {SEED}.")
    for path in sorted(raw_dir.glob("*_synthetic.csv")):
        print(f"{path.name}: {path.stat().st_size:,} bytes")
    print(
        f"Appointments: {N_APPOINTMENTS:,}; customers: {len(customers):,}; "
        f"outlets: {len(outlets)}; stylists: {len(stylists)}; services: {len(services)}"
    )


if __name__ == "__main__":
    main()
