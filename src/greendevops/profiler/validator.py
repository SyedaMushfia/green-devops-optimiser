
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

    issues = []

    if data.empty:
        return {
            "valid": False,
            "issues": ["No measurement records found."],
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "duplicate_timestamps": 0,
            "timestamp_gaps": []
        }

    data = data.copy()

    for column in NUMERIC_COLUMNS:
        data[column] = pd.to_numeric(
            data[column],
            errors="coerce"
        )

    # Check timestamp duplicates before removing invalid rows.
    timestamps = data["Timestamp"].to_numpy(dtype=float)

    finite_timestamps = timestamps[np.isfinite(timestamps)]

    duplicate_count = int(
        pd.Series(finite_timestamps).duplicated().sum()
    )

    if duplicate_count:
        issues.append(
            f"{duplicate_count} duplicate timestamps found."
        )

    # Identify records containing invalid numeric values.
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

    # Check gaps using valid, unique timestamps.
    valid_timestamps = (
        valid_data["Timestamp"]
        .drop_duplicates()
        .sort_values()
    )

    differences = valid_timestamps.diff().dropna()

    timestamp_gaps = [
        float(difference)
        for difference in differences
        if difference > 1
    ]

    if timestamp_gaps:
        issues.append(
            f"{len(timestamp_gaps)} timestamp gaps detected."
        )

    if not valid_data.empty:
        if (valid_data["CPU Power"] == 0).any():
            issues.append(
                "Zero CPU Power readings detected; "
                "these require investigation."
            )

    return {
        "valid": (
            invalid_records == 0
            and duplicate_count == 0
            and not timestamp_gaps
        ),
        "issues": issues,
        "total_records": len(data),
        "valid_records": len(valid_data),
        "invalid_records": invalid_records,
        "duplicate_timestamps": duplicate_count,
        "timestamp_gaps": timestamp_gaps,
        "first_timestamp": (
            float(valid_timestamps.iloc[0])
            if not valid_timestamps.empty else None
        ),
        "last_timestamp": (
            float(valid_timestamps.iloc[-1])
            if not valid_timestamps.empty else None
        )
    }
