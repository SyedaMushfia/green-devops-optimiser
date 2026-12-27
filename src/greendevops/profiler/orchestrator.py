
import json
from pathlib import Path

from greendevops.profiler.controller import capture_workload
from greendevops.profiler.collector import load_measurements
from greendevops.profiler.validator import validate_measurements
from greendevops.profiler.energy import calculate_energy


def run_profile(
    command: list[str],
    project_root: Path,
    executable: str,
    results_directory: Path,
    label: str
) -> dict:

    # 1. Execute workload and collect PowerJoular measurements.
    execution = capture_workload(
        command=command,
        project_root=project_root,
        executable=executable,
        results_directory=results_directory,
        label=label
    )

    csv_path = Path(execution["csv_file"])

    # 2. Load collected measurements.
    measurements = load_measurements(csv_path)

    # 3. Validate measurement quality.
    validation = validate_measurements(measurements)

    result = {
        "execution": execution,
        "measurement_validation": validation,
        "energy": None,
        "energy_calculation_error": None
    }

    # 4. Check whether the workload executed successfully.
    if execution["return_code"] != 0:
        result["energy_calculation_error"] = (
            "Energy calculation skipped because "
            "the workload execution failed."
        )

    # 5. Check whether a post-workload sample was captured.
    elif not execution["post_workload_sample_captured"]:
        result["energy_calculation_error"] = (
            "Energy calculation skipped because "
            "the post-workload sample was not captured."
        )

    # 6. Check measurement validity.
    elif not validation["valid"]:
        result["energy_calculation_error"] = (
            "Energy calculation skipped because "
            "measurement validation failed."
        )

    # 7. Calculate energy only when all checks pass.
    else:
        try:
            result["energy"] = calculate_energy(
                measurements,
                workload_started_at=execution["workload_started_at"],
                workload_finished_at=execution["workload_finished_at"]
            )

        except ValueError as error:
            result["energy_calculation_error"] = str(error)

    # 8. Save the combined profiling results.
    profile_path = csv_path.parent / "profile.json"

    result["profile_file"] = str(profile_path)

    with profile_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    return result
