from pathlib import Path
from pprint import pprint

from greendevops.profiler.orchestrator import run_profile


PROJECT_ROOT = Path(__file__).resolve().parents[1]

result = run_profile(
    command=["python", "tests/workloads/cpu_workload.py"],
    project_root=PROJECT_ROOT,
    executable="powerjoular",
    results_directory=PROJECT_ROOT / "test-results",
    label="integrated-profiler-test"
)

print("\nProfiler results:")
pprint(result)

print("\nMeasurement validation:")
pprint(result["measurement_validation"])

print("\nEnergy calculation:")
pprint(result["energy"])

print("\nProfile file:")
print(result["profile_file"])

# Verify workload execution.
assert result["execution"]["return_code"] == 0, (
    "Workload execution failed."
)

# Verify post-workload measurement.
assert result["execution"]["post_workload_sample_captured"], (
    "Post-workload sample was not captured."
)

assert not result["execution"]["post_workload_wait_timed_out"], (
    "Post-workload sample capture timed out."
)

# Verify measurement quality.
assert result["measurement_validation"]["valid"], (
    "Measurement validation failed."
)

# Verify energy calculation.
assert result["energy"] is not None, (
    "Energy calculation was not performed."
)

assert result["energy"]["estimated_energy_joules"] > 0, (
    "Calculated energy must be positive."
)

# Verify saved results.
assert Path(result["profile_file"]).is_file(), (
    "Profile JSON was not saved."
)

print("\nAll profiler integration checks passed.")