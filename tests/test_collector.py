
import tempfile
from pathlib import Path

import pandas as pd

from greendevops.profiler.collector import (
    REQUIRED_COLUMNS,
    load_measurements
)


def run_test(name, test_function):
    try:
        test_function()
        print(f"PASS: {name}")
    except Exception as error:
        print(f"FAIL: {name} - {error}")


def test_valid_csv():
    with tempfile.TemporaryDirectory() as directory:
        csv_path = Path(directory) / "measurements.csv"

        data = pd.DataFrame({
            "Timestamp": [100, 101],
            "CPU Usage": [20, 30],
            "Total Power": [25, 30],
            "CPU Power": [15, 18],
            "GPU Power": [2, 3],
            "Extra Column": [1, 2]
        })

        data.to_csv(csv_path, index=False)

        result = load_measurements(csv_path)

        assert list(result.columns) == REQUIRED_COLUMNS
        assert len(result) == 2
        assert "Extra Column" not in result.columns


def test_missing_file():
    with tempfile.TemporaryDirectory() as directory:
        csv_path = Path(directory) / "missing.csv"

        try:
            load_measurements(csv_path)
        except FileNotFoundError:
            return

        raise AssertionError("Expected FileNotFoundError.")


def test_empty_csv():
    with tempfile.TemporaryDirectory() as directory:
        csv_path = Path(directory) / "empty.csv"
        csv_path.write_text("", encoding="utf-8")

        try:
            load_measurements(csv_path)
        except ValueError as error:
            assert "empty" in str(error).lower()
            return

        raise AssertionError("Expected ValueError for empty CSV.")


def test_missing_required_columns():
    with tempfile.TemporaryDirectory() as directory:
        csv_path = Path(directory) / "incomplete.csv"

        pd.DataFrame({
            "Timestamp": [100],
            "CPU Usage": [20],
            "CPU Power": [15]
        }).to_csv(csv_path, index=False)

        try:
            load_measurements(csv_path)
        except ValueError as error:
            assert "Missing required CSV columns" in str(error)
            return

        raise AssertionError("Expected ValueError for missing columns.")


if __name__ == "__main__":
    run_test("Valid CSV loading and column selection", test_valid_csv)
    run_test("Missing CSV file handling", test_missing_file)
    run_test("Empty CSV handling", test_empty_csv)
    run_test("Missing required columns handling", test_missing_required_columns)
