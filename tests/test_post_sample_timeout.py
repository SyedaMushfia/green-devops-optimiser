
import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from greendevops.profiler.orchestrator import run_profile


def test_missing_post_workload_sample_skips_energy():

    with tempfile.TemporaryDirectory() as temporary_directory:

        tmp_path = Path(temporary_directory)

        # Create valid PowerJoular measurement data.
        csv_path = tmp_path / "powerjoular.csv"

        measurements = pd.DataFrame({
            "Timestamp": [100, 101, 102],
            "CPU Usage": [20, 25, 30],
            "Total Power": [15.0, 16.0, 17.0],
            "CPU Power": [10.0, 11.0, 12.0],
            "GPU Power": [0.0, 0.0, 0.0]
        })

        measurements.to_csv(csv_path, index=False)

        # Simulate successful execution without a post-workload sample.
        mocked_execution = {
            "run_id": "timeout-test",
            "label": "post-sample-timeout-test",
            "command": ["python", "-c", "print('Completed')"],
            "project_root": str(tmp_path),
            "csv_file": str(csv_path),
            "return_code": 0,
            "post_workload_sample_captured": False,
            "post_workload_wait_timed_out": True
        }

        with patch(
            "greendevops.profiler.orchestrator.capture_workload",
            return_value=mocked_execution
        ):

            result = run_profile(
                command=["python", "-c", "print('Completed')"],
                project_root=tmp_path,
                executable="powerjoular",
                results_directory=tmp_path,
                label="post-sample-timeout-test"
            )

        print("\nPost-workload sample timeout results:")
        print(result)

        assert result["execution"]["return_code"] == 0
        assert not result["execution"]["post_workload_sample_captured"]
        assert result["energy"] is None

        assert result["energy_calculation_error"] == (
            "Energy calculation skipped because "
            "the post-workload sample was not captured."
        )

        assert Path(result["profile_file"]).is_file()

        print("\nPost-workload sample timeout test passed.")


if __name__ == "__main__":
    test_missing_post_workload_sample_skips_energy()
