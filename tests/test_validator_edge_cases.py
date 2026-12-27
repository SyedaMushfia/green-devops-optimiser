
import pandas as pd

from greendevops.profiler.validator import validate_measurements


def create_measurements(timestamps, cpu_power=None):

    if cpu_power is None:
        cpu_power = [10.0] * len(timestamps)

    return pd.DataFrame({
        "Timestamp": timestamps,
        "CPU Usage": [20.0] * len(timestamps),
        "Total Power": [15.0] * len(timestamps),
        "CPU Power": cpu_power,
        "GPU Power": [0.0] * len(timestamps)
    })


def test_duplicate_timestamps():

    data = create_measurements([100, 101, 101, 102])

    result = validate_measurements(data)

    assert result["duplicate_timestamps"] > 0
    assert result["valid"] is False

    print("Duplicate timestamp test passed.")


def test_invalid_measurement_values():

    data = create_measurements(
        [100, 101, 102],
        [10.0, None, 12.0]
    )

    result = validate_measurements(data)

    assert result["invalid_records"] > 0
    assert result["valid"] is False

    print("Invalid measurement value test passed.")


def test_timestamp_gaps():

    data = create_measurements([100, 101, 103, 104])

    result = validate_measurements(data)

    assert len(result["timestamp_gaps"]) == 1
    assert result["timestamp_gaps"][0] == 2.0

    assert result["valid"] is True
    assert len(result["warnings"]) > 0

    print("Longer timestamp interval warning test passed.")


def test_out_of_order_timestamps():

    data = create_measurements([100, 102, 101, 103])

    result = validate_measurements(data)

    assert result["out_of_order_timestamps"] > 0
    assert result["valid"] is False

    print("Out-of-order timestamp test passed.")


if __name__ == "__main__":

    test_duplicate_timestamps()
    test_invalid_measurement_values()
    test_timestamp_gaps()
    test_out_of_order_timestamps()

    print("\nAll validator edge-case tests passed.")
