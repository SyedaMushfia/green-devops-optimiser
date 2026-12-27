
from pathlib import Path

from greendevops.profiler.orchestrator import run_profile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIRECTORY = PROJECT_ROOT / "test-results"


def test_failed_workload_skips_energy_calculation():

    result = run_profile(
        command=[
            "python",
            "-c",
            "import sys; sys.exit(1)"
        ],
        project_root=PROJECT_ROOT,
        executable="powerjoular",
        results_directory=RESULTS_DIRECTORY,
        label="failed-workload-test"
    )

    print("\nFailure handling results:")
    print(result)

    # The workload must have failed.
    assert result["execution"]["return_code"] != 0

    # Energy must not be calculated.
    assert result["energy"] is None

    # The profiler must explain why.
    assert result["energy_calculation_error"] == (
        "Energy calculation skipped because "
        "the workload execution failed."
    )

    # The profile must still be saved.
    assert Path(result["profile_file"]).is_file()

    print("\nFailed workload handling test passed.")


if __name__ == "__main__":
    test_failed_workload_skips_energy_calculation()
