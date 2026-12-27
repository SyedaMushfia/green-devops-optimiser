
from pathlib import Path

from greendevops.profiler.orchestrator import run_profile


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DOCKER_CONTEXT = (
    PROJECT_ROOT / "tests" / "workloads" / "docker"
)

RESULTS_DIRECTORY = PROJECT_ROOT / "test-results"


def test_docker_build_profile():

    command = [
        "docker",
        "build",
        "--no-cache",
        "--progress=plain",
        "-t",
        "green-devops-profiler-test:latest",
        "-f",
        str(DOCKER_CONTEXT / "Dockerfile"),
        str(DOCKER_CONTEXT)
    ]

    result = run_profile(
        command=command,
        project_root=PROJECT_ROOT,
        executable="powerjoular",
        results_directory=RESULTS_DIRECTORY,
        label="docker-build-profiler-test"
    )

    print("\nDocker build profiling results:")
    print(result)

    assert result["execution"]["return_code"] == 0

    assert result["execution"]["post_workload_sample_captured"]

    assert result["measurement_validation"]["valid"]

    assert result["energy"] is not None

    assert result["energy"]["estimated_energy_joules"] > 0

    assert result["energy_calculation_error"] is None

    assert Path(result["profile_file"]).is_file()

    print("\nDocker build profiling test passed.")


if __name__ == "__main__":
    test_docker_build_profile()
