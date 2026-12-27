
import numpy as np
import pandas as pd


def calculate_energy(
    data: pd.DataFrame,
    workload_started_at: float,
    workload_finished_at: float
) -> dict:
    """
    Estimate CPU package energy using complete measurement
    intervals contained within the workload execution window.

    Each CPU Power value is treated as the average power
    for the interval ending at its associated timestamp.
    """

    required_columns = ["Timestamp", "CPU Power"]

    missing_columns = [
        column for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if data.empty:
        raise ValueError("No measurement records available.")

    if not np.isfinite(workload_started_at) or not np.isfinite(
        workload_finished_at
    ):
        raise ValueError("Workload timestamps must be finite.")

    if workload_finished_at <= workload_started_at:
        raise ValueError(
            "Workload finish time must be later than start time."
        )

    measurements = data[required_columns].copy()

    for column in required_columns:
        measurements[column] = pd.to_numeric(
            measurements[column],
            errors="coerce"
        )

    values = measurements.to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError(
            "Measurements contain missing or invalid numeric values."
        )

    if (
        (measurements["Timestamp"] < 0).any()
        or (measurements["CPU Power"] < 0).any()
    ):
        raise ValueError(
            "Timestamps and CPU Power values must be non-negative."
        )

    timestamps = measurements["Timestamp"].to_numpy(dtype=float)
    cpu_power = measurements["CPU Power"].to_numpy(dtype=float)

    time_differences = np.diff(timestamps)

    if (time_differences <= 0).any():
        raise ValueError(
            "Timestamps must be unique and strictly increasing."
        )

    # Construct the measurement intervals.
    interval_starts = timestamps[:-1]
    interval_ends = timestamps[1:]

    # Each power reading represents the interval ending
    # at its associated timestamp.
    interval_power = cpu_power[1:]

    # Select only complete intervals within the workload window.
    selected_intervals = (
        (interval_starts >= workload_started_at)
        & (interval_ends <= workload_finished_at)
    )

    selected_durations = time_differences[selected_intervals]
    selected_power = interval_power[selected_intervals]

    if len(selected_durations) == 0:
        raise ValueError(
            "No complete measurement intervals fall within "
            "the workload execution window."
        )

    interval_energy = selected_power * selected_durations

    estimated_energy_joules = float(
        np.sum(interval_energy)
    )

    measurement_duration = float(
        np.sum(selected_durations)
    )

    workload_duration = float(
        workload_finished_at - workload_started_at
    )

    average_cpu_power = (
        estimated_energy_joules / measurement_duration
    )

    estimated_energy_kwh = (
        estimated_energy_joules / 3_600_000
    )

    return {
        "estimated_energy_joules": estimated_energy_joules,
        "estimated_energy_kwh": estimated_energy_kwh,
        "measurement_duration_seconds": measurement_duration,
        "workload_duration_seconds": workload_duration,
        "measurement_coverage_ratio": (
            measurement_duration / workload_duration
        ),
        "average_cpu_package_power_watts": float(
            average_cpu_power
        ),
        "measurement_intervals": len(selected_durations),
        "first_timestamp": float(
            interval_ends[selected_intervals][0]
        ),
        "last_timestamp": float(
            interval_ends[selected_intervals][-1]
        ),
        "calculation_method": (
            "Sum of interval-average CPU Power multiplied "
            "by actual elapsed interval duration. Only complete "
            "measurement intervals within the workload window "
            "are included."
        )
    }
