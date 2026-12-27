
import numpy as np
import pandas as pd


NUMERIC_COLUMNS = [
    "Timestamp",
    "CPU Usage",
    "Total Power",
    "CPU Power",
    "GPU Power"
]


def validate_measurements(data: pd.DataFrame) -> dict:
    """Validate PowerJoular readings and report data quality."""

    if data.empty:
        return {
            "valid": False,
            "issues": ["No measurement records found."],
            "warnings": [],
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "duplicate_timestamps": 0,
            "out_of_order_timestamps": 0,
            "timestamp_gaps": []
        }

    missing_columns = [
        column for column in NUMERIC_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    data = data.copy()

    for column in NUMERIC_COLUMNS:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    issues = []
    warnings = []

    timestamps = data["Timestamp"].to_numpy(dtype=float)
    finite_timestamps = timestamps[np.isfinite(timestamps)]

    # Check duplicate timestamps.
    duplicate_count = int(
        pd.Series(finite_timestamps).duplicated().sum()
    )

    if duplicate_count:
        issues.append(
            f"{duplicate_count} duplicate timestamps found."
        )

    # Check whether timestamps are out of chronological order.
    timestamp_differences = np.diff(finite_timestamps)

    out_of_order_count = int(
        (timestamp_differences < 0).sum()
    )

    if out_of_order_count:
        issues.append(
            f"{out_of_order_count} out-of-order timestamp "
            "transitions found."
        )

    # Identify invalid numeric values and negative power.
    numeric_values = data[NUMERIC_COLUMNS].to_numpy(dtype=float)

    finite_rows = np.isfinite(numeric_values).all(axis=1)

    non_negative_power = (
        (data["Total Power"] >= 0)
        & (data["CPU Power"] >= 0)
        & (data["GPU Power"] >= 0)
    )

    valid_rows = finite_rows & non_negative_power

    invalid_records = int((~valid_rows).sum())

    if invalid_records:
        issues.append(
            f"{invalid_records} records contain invalid "
            "numeric values or negative power readings."
        )

    valid_data = data.loc[valid_rows].copy()

    # Preserve the original chronological sequence.
    valid_timestamps = valid_data["Timestamp"].to_numpy(dtype=float)

    differences = np.diff(valid_timestamps)

    # Record longer measurement intervals as warnings.
    timestamp_gaps = [
        float(difference)
        for difference in differences
        if difference > 1
    ]

    if timestamp_gaps:
        warnings.append(
            f"{len(timestamp_gaps)} measurement intervals "
            "exceed one second. Actual elapsed intervals "
            "will be considered during energy calculation."
        )

    if not valid_data.empty:
        if (valid_data["CPU Power"] == 0).any():
            warnings.append(
                "Zero CPU Power readings detected; "
                "these require investigation."
            )

    return {
        "valid": (
            invalid_records == 0
            and duplicate_count == 0
            and out_of_order_count == 0
        ),
        "issues": issues,
        "warnings": warnings,
        "total_records": len(data),
        "valid_records": len(valid_data),
        "invalid_records": invalid_records,
        "duplicate_timestamps": duplicate_count,
        "out_of_order_timestamps": out_of_order_count,
        "timestamp_gaps": timestamp_gaps,
        "first_timestamp": (
            float(valid_timestamps[0])
            if len(valid_timestamps) else None
        ),
        "last_timestamp": (
            float(valid_timestamps[-1])
            if len(valid_timestamps) else None
        )
    }
