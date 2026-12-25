
import json
import shutil
import subprocess
import time
import uuid
import csv
import math

from datetime import datetime, timezone
from pathlib import Path


def resolve_powerjoular(executable: str) -> str:
    """Find the PowerJoular executable."""

    executable_path = shutil.which(executable)

    if executable_path is None:
        raise RuntimeError(
            f"PowerJoular executable not found: {executable}. "
            "Check that PowerJoular is installed and available in PATH."
        )

    return executable_path


def start_monitoring(
    executable: str,
    csv_path: Path,
    startup_timeout: int = 10
) -> tuple[subprocess.Popen, float, float]:
    """Start PowerJoular and record its startup boundaries."""

    resolved_executable = resolve_powerjoular(executable)

    csv_path.parent.mkdir(parents=True, exist_ok=True)

    # Approximate process launch time.
    process_started_at = time.time()

    process = subprocess.Popen(
        [
            resolved_executable,
            "-f",
            str(csv_path)
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    deadline = time.monotonic() + startup_timeout

    while time.monotonic() < deadline:

        if process.poll() is not None:
            raise RuntimeError(
                f"PowerJoular exited during startup "
                f"with code {process.returncode}."
            )

        if csv_path.exists() and csv_path.stat().st_size > 0:
            csv_ready_at = time.time()

            return process, process_started_at, csv_ready_at

        time.sleep(0.2)

    process.terminate()
    process.wait(timeout=5)

    raise TimeoutError(
        "PowerJoular did not create its CSV output within "
        f"{startup_timeout} seconds."
    )

def stop_monitoring(process: subprocess.Popen) -> dict:
    """Stop PowerJoular and record how it was stopped."""

    termination_requested = False

    if process.poll() is None:
        termination_requested = True
        process.terminate()

    try:
        exit_code = process.wait(timeout=5)
        termination_method = (
            "controller_termination"
            if termination_requested
            else "process_exited"
        )

    except subprocess.TimeoutExpired:
        process.kill()
        exit_code = process.wait()
        termination_method = "forced_kill"

    return {
        "exit_code": exit_code,
        "termination_requested": termination_requested,
        "termination_method": termination_method
    }

def wait_for_post_workload_sample(
    csv_path: Path,
    workload_finished_at: float,
    timeout: float = 3.0,
    poll_interval: float = 0.1
) -> dict:
    """
    Wait until PowerJoular records a timestamp at or after
    the workload completion time.
    """

    target_timestamp = math.ceil(workload_finished_at)
    wait_started = time.monotonic()
    latest_timestamp = None

    while True:
        try:
            with csv_path.open(
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as csv_file:

                reader = csv.DictReader(csv_file)

                for row in reader:
                    try:
                        timestamp = float(row["Timestamp"])
                    except (ValueError, TypeError, KeyError):
                        # Ignore incomplete or invalid rows.
                        continue

                    if math.isfinite(timestamp):
                        if (
                            latest_timestamp is None
                            or timestamp > latest_timestamp
                        ):
                            latest_timestamp = timestamp

        except (OSError, csv.Error):
            # The file may temporarily be unavailable while
            # PowerJoular is writing to it.
            pass

        elapsed = time.monotonic() - wait_started

        if (
            latest_timestamp is not None
            and latest_timestamp >= target_timestamp
        ):
            return {
                "post_workload_sample_captured": True,
                "post_workload_sample_timestamp": latest_timestamp,
                "post_workload_wait_seconds": elapsed,
                "post_workload_wait_timed_out": False
            }

        if elapsed >= timeout:
            return {
                "post_workload_sample_captured": False,
                "post_workload_sample_timestamp": latest_timestamp,
                "post_workload_wait_seconds": elapsed,
                "post_workload_wait_timed_out": True
            }

        time.sleep(min(poll_interval, timeout - elapsed))

def capture_workload(
    command: list[str],
    project_root: Path,
    executable: str,
    results_directory: Path,
    label: str
) -> dict:
    """Monitor a workload and preserve timing metadata."""

    run_id = uuid.uuid4().hex

    run_directory = results_directory / run_id
    run_directory.mkdir(parents=True, exist_ok=False)

    csv_path = run_directory / "powerjoular.csv"
    metadata_path = run_directory / "run.json"

    # Unpack all three values returned by start_monitoring().
    (
        monitoring_process,
        monitoring_started_at,
        csv_ready_at
    ) = start_monitoring(
        executable=executable,
        csv_path=csv_path
    )

    workload_start = None
    workload_end = None
    return_code = None

    monitoring_stop_requested_at = None
    monitoring_stopped_at = None

    post_workload_metadata = {}

    try:
        workload_start = time.time()

        result = subprocess.run(
            command,
            cwd=project_root,
            check=False
        )

        return_code = result.returncode

    finally:
        workload_end = time.time()

        post_workload_metadata = wait_for_post_workload_sample(
            csv_path=csv_path,
            workload_finished_at=workload_end,
            timeout=3.0,
            poll_interval=0.1
        )

        monitoring_stop_requested_at = time.time()

        monitoring_result = stop_monitoring(
            monitoring_process
        )

        monitoring_stopped_at = time.time() 

        def to_utc(timestamp):
            if timestamp is None:
                return None

            return datetime.fromtimestamp(
                timestamp,
                timezone.utc
            ).isoformat()

        metadata = {
            "run_id": run_id,
            "label": label,
            "command": command,
            "project_root": str(project_root),

            "monitoring_started_at": monitoring_started_at,
            "csv_ready_at": csv_ready_at,
            "monitoring_stop_requested_at": (
                monitoring_stop_requested_at
            ),
            "monitoring_stopped_at": monitoring_stopped_at,

            "workload_started_at": workload_start,
            "workload_finished_at": workload_end,

            **post_workload_metadata,

            "monitoring_started_utc": to_utc(
                monitoring_started_at
            ),
            "csv_ready_utc": to_utc(csv_ready_at),
            "monitoring_stop_requested_utc": to_utc(
                monitoring_stop_requested_at
            ),
            "monitoring_stopped_utc": to_utc(
                monitoring_stopped_at
            ),

            "workload_start_utc": to_utc(workload_start),
            "workload_end_utc": to_utc(workload_end),

            "return_code": return_code,

            "powerjoular_exit_code": (
                monitoring_result["exit_code"]
            ),
            "powerjoular_termination_requested": (
                monitoring_result["termination_requested"]
            ),
            "powerjoular_termination_method": (
                monitoring_result["termination_method"]
            ),

            "csv_file": str(csv_path)
        }

        metadata_path.write_text(
            json.dumps(metadata, indent=4),
            encoding="utf-8"
        )

    return metadata

