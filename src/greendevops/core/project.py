
import subprocess
from pathlib import Path

CONFIG_DIRECTORY = ".greendevops"
CONFIG_FILE = "config.toml"
RUNS_DIRECTORY = "runs"

def find_git_root() -> Path:
    """Return the root directory of the current Git repository."""

    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True
    )

    return Path(result.stdout.strip()).resolve()

def initialise_project() -> Path:
    """Initialise GreenDevOps in the current Git repository."""

    try:
        project_root = find_git_root()
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise RuntimeError(
            "No Git repository found. Run this command inside a Git repository."
        )

    green_dir = project_root / CONFIG_DIRECTORY
    config_path = green_dir / CONFIG_FILE
    runs_dir = green_dir / RUNS_DIRECTORY

    # Avoid overwriting an existing configuration.
    if config_path.exists():
        raise FileExistsError(
            "GreenDevOps is already initialised in this repository."
        )

    green_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)

    config_content = """\
format_version = 1
project_name = "my-project"

[profiler]
powerjoular_executable = "powerjoular"
results_directory = ".greendevops/runs"
"""

    config_path.write_text(config_content, encoding="utf-8")

    # Add generated measurements to .gitignore without replacing its contents.
    gitignore = project_root / ".gitignore"
    ignore_entry = ".greendevops/runs/"

    if gitignore.exists():
        existing_lines = gitignore.read_text(encoding="utf-8").splitlines()
    else:
        existing_lines = []

    if ignore_entry not in existing_lines:
        with gitignore.open("a", encoding="utf-8") as file:
            if existing_lines and gitignore.stat().st_size > 0:
                file.write("\n")
            file.write(ignore_entry + "\n")

    return project_root