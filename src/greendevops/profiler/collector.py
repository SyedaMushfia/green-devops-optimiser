
from pathlib import Path

import pandas as pd


REQUIRED_COLUMNS = [
    "Timestamp",
    "CPU Usage",
    "Total Power",
    "CPU Power",
    "GPU Power"
]


def load_measurements(csv_path: Path) -> pd.DataFrame:
    """Load PowerJoular measurements from a CSV file."""

    if not csv_path.exists():
        raise FileNotFoundError(
            f"PowerJoular CSV not found: {csv_path}"
        )

    try:
        data = pd.read_csv(csv_path)
    except pd.errors.EmptyDataError as error:
        raise ValueError("PowerJoular CSV is empty.") from error

    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required CSV columns: {missing_columns}"
        )

    return data[REQUIRED_COLUMNS].copy()
