
import os
import subprocess
import tempfile
from pathlib import Path

from greendevops.core.project import (
    CONFIG_DIRECTORY,
    CONFIG_FILE,
    RUNS_DIRECTORY,
    find_git_root,
    initialise_project
)


def run_test(name, test_function):
    try:
        test_function()
        print(f"PASS: {name}")
    except Exception as error:
        print(f"FAIL: {name} - {error}")


def create_git_repository(directory):
    subprocess.run(
        ["git", "init", "-q"],
        cwd=directory,
        check=True
    )


def test_find_git_root():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        nested = root / "src" / "app"
        nested.mkdir(parents=True)

        create_git_repository(root)

        original_directory = Path.cwd()

        try:
            os.chdir(nested)
            result = find_git_root()
            assert result == root.resolve()
        finally:
            os.chdir(original_directory)


def test_initialise_project():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        nested = root / "src"
        nested.mkdir()

        create_git_repository(root)

        original_directory = Path.cwd()

        try:
            os.chdir(nested)

            result = initialise_project()

            assert result == root.resolve()
            assert (root / CONFIG_DIRECTORY / CONFIG_FILE).exists()
            assert (root / CONFIG_DIRECTORY / RUNS_DIRECTORY).is_dir()

            config = (
                root / CONFIG_DIRECTORY / CONFIG_FILE
            ).read_text(encoding="utf-8")

            assert 'format_version = 1' in config
            assert 'project_name = "my-project"' in config

        finally:
            os.chdir(original_directory)


def test_gitignore_preservation():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        create_git_repository(root)

        gitignore = root / ".gitignore"
        original_content = "venv/\n__pycache__/\n"
        gitignore.write_text(original_content, encoding="utf-8")

        original_directory = Path.cwd()

        try:
            os.chdir(root)
            initialise_project()

            updated_content = gitignore.read_text(encoding="utf-8")

            assert "venv/" in updated_content
            assert "__pycache__/" in updated_content
            assert ".greendevops/runs/" in updated_content

        finally:
            os.chdir(original_directory)


def test_no_git_repository():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        original_directory = Path.cwd()

        try:
            os.chdir(root)

            try:
                initialise_project()
            except RuntimeError as error:
                assert "No Git repository found" in str(error)
                return

            raise AssertionError("Expected RuntimeError.")

        finally:
            os.chdir(original_directory)


def test_prevent_reinitialisation():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        create_git_repository(root)

        config_directory = root / CONFIG_DIRECTORY
        config_directory.mkdir()

        config_path = config_directory / CONFIG_FILE
        original_content = "existing configuration"

        config_path.write_text(original_content, encoding="utf-8")

        original_directory = Path.cwd()

        try:
            os.chdir(root)

            try:
                initialise_project()
            except FileExistsError:
                assert config_path.read_text(encoding="utf-8") == original_content
                return

            raise AssertionError("Expected FileExistsError.")

        finally:
            os.chdir(original_directory)


if __name__ == "__main__":
    run_test("Git root detection from nested directory", test_find_git_root)
    run_test("Project directory and configuration creation", test_initialise_project)
    run_test("Existing .gitignore content preservation", test_gitignore_preservation)
    run_test("Initialisation outside a Git repository", test_no_git_repository)
    run_test("Prevention of configuration overwriting", test_prevent_reinitialisation)
