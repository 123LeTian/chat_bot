from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from src import main as main_module

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_core_directories_exist() -> None:
    required_dirs = [
        "config",
        "src/core",
        "src/models",
        "src/storage",
        "src/interface",
        "src/ui/tui",
        "src/ui/web",
        "tests",
        "scripts",
        "docs",
        "project_records",
    ]

    for directory in required_dirs:
        assert (PROJECT_ROOT / directory).is_dir(), directory

    assert "data/sqlite" not in main_module.REQUIRED_DIRECTORIES


def test_core_config_files_exist() -> None:
    required_files = [
        "pyproject.toml",
        "requirements.txt",
        ".env.example",
        "config.yaml",
        "config/presets.yaml",
        "config/logging.yaml",
    ]

    for file_path in required_files:
        assert (PROJECT_ROOT / file_path).is_file(), file_path


def test_gitignore_protects_runtime_and_secret_files() -> None:
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")

    assert ".env" in gitignore
    assert "data/" in gitignore
    assert "logs/" in gitignore


def test_main_module_is_importable() -> None:
    assert main_module.PROJECT_ROOT == PROJECT_ROOT
    assert callable(main_module.main)


def test_smoke_command_exits_without_blocking() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "src.main", "--smoke"],
        cwd=PROJECT_ROOT,
        text=True,
        capture_output=True,
        timeout=10,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Smoke check passed" in result.stdout
