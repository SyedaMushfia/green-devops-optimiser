import numpy as np
import pandas as pd


def calculate_energy(data: pd.DataFrame) -> dict:
    """
    Estimate CPU package energy from PowerJoular measurements.

    Each CPU Power value is treated as the average power for the
    interval ending at its associated timestamp.

    The first reading is excluded because no preceding timestamp
    is available to establish its measurement interval.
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

    measurements = data[required_columns].copy()

    # Convert values to numeric.
    for column in required_columns:
        measurements[column] = pd.to_numeric(
            measurements[column],
            errors="coerce"
        )

    values = measurements.to_numpy(dtype=float)

    # Reject missing, infinite or non-numeric values.
    if not np.isfinite(values).all():
        raise ValueError(
            "Measurements contain missing or invalid numeric values."
        )

    # Power and timestamps must be non-negative.
    if (
        (measurements["Timestamp"] < 0).any()
        or (measurements["CPU Power"] < 0).any()
    ):
        raise ValueError(
            "Timestamps and CPU Power values must be non-negative."
        )

    timestamps = measurements["Timestamp"].to_numpy(dtype=float)
    cpu_power = measurements["CPU Power"].to_numpy(dtype=float)

    # Ensure timestamps are strictly increasing.
    time_differences = np.diff(timestamps)

    if (time_differences <= 0).any():
        raise ValueError(
            "Timestamps must be unique and strictly increasing."
        )

    # Do not silently estimate energy across missing intervals.
    if (time_differences > 1).any():
        raise ValueError(
            "Timestamp gaps detected. Energy calculation requires "
            "a continuous sequence of one-second measurements."
        )

    # The first reading has no preceding interval.
    # Each subsequent reading represents the interval ending
    # at its associated timestamp.
    interval_energy = cpu_power[1:] * time_differences

    estimated_energy_joules = float(
        np.sum(interval_energy)
    )

    measurement_duration = float(
        timestamps[-1] - timestamps[0]
    )

    if measurement_duration <= 0:
        raise ValueError(
            "Measurement duration must be greater than zero."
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
        "average_cpu_package_power_watts": float(
            average_cpu_power
        ),
        "measurement_intervals": len(interval_energy),
        "first_timestamp": float(timestamps[0]),
        "last_timestamp": float(timestamps[-1]),
        "calculation_method": (
            "Sum of interval-average CPU Power multiplied "
            "by elapsed time. First reading excluded."
        )
    }