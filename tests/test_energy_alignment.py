
import pandas as pd

from greendevops.profiler.energy import calculate_energy


def test_workload_aligned_energy_calculation():

    measurements = pd.DataFrame({
        "Timestamp": [
            99.0,
            100.0,
            101.5,
            103.0,
            104.0,
            105.0
        ],
        "CPU Power": [
            5.0,
            10.0,
            20.0,
            30.0,
            40.0,
            50.0
        ]
    })

    result = calculate_energy(
        measurements,
        workload_started_at=100.25,
        workload_finished_at=104.25
    )

    # Included intervals:
    # 101.5 -> 103.0: 30 W * 1.5 s = 45 J
    # 103.0 -> 104.0: 40 W * 1.0 s = 40 J
    #
    # Total = 85 J

    assert result["estimated_energy_joules"] == 85.0

    assert result["measurement_duration_seconds"] == 2.5

    assert result["workload_duration_seconds"] == 4.0

    assert result["measurement_intervals"] == 2

    assert result["measurement_coverage_ratio"] == 0.625

    print("Workload-aligned energy calculation test passed.")


if __name__ == "__main__":
    test_workload_aligned_energy_calculation()
