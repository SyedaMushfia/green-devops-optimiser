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

    # 4. Calculate energy only if validation succeeds.
    if validation["valid"]:
        try:
            result["energy"] = calculate_energy(measurements)

        except ValueError as error:
            result["energy_calculation_error"] = str(error)

    else:
        result["energy_calculation_error"] = (
            "Energy calculation skipped because "
            "measurement validation failed."
        )

    # 5. Save the combined profiling results.
    profile_path = csv_path.parent / "profile.json"

    with profile_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    result["profile_file"] = str(profile_path)

    return result