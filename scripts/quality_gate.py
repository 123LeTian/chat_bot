"""Run the repository quality checks with one cross-platform command."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

CHECKS: tuple[tuple[str, Sequence[str]], ...] = (
    ("Smoke", (sys.executable, "-m", "src.main", "--smoke")),
    ("Ruff", (sys.executable, "-m", "ruff", "check", ".")),
    ("Mypy", (sys.executable, "-m", "mypy")),
    (
        "Pytest + coverage",
        (
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--cov=src",
            "--cov-report=term-missing",
            "--cov-report=xml",
        ),
    ),
    (
        "Dependency audit",
        (sys.executable, "-m", "pip_audit", "--local", "--progress-spinner", "off"),
    ),
)


def requirements_are_current() -> bool:
    with TemporaryDirectory() as temp_dir:
        exported = Path(temp_dir) / "requirements.txt"
        completed = subprocess.run(
            (
                "uv",
                "export",
                "--frozen",
                "--no-dev",
                "--no-hashes",
                "--no-header",
                "--no-annotate",
                "--output-file",
                str(exported),
            ),
            check=False,
            stdout=subprocess.DEVNULL,
        )
        if completed.returncode != 0:
            return False
        committed = Path("requirements.txt").read_text(encoding="utf-8").splitlines()
        generated = exported.read_text(encoding="utf-8").splitlines()
        return committed == generated


def main() -> int:
    print("\n== Requirements export ==", flush=True)
    if not requirements_are_current():
        print(
            "requirements.txt is stale; regenerate it with the uv export command in README.md",
            file=sys.stderr,
        )
        return 1
    for name, command in CHECKS:
        print(f"\n== {name} ==", flush=True)
        completed = subprocess.run(command, check=False)
        if completed.returncode != 0:
            print(f"\nQuality gate failed at: {name}", file=sys.stderr)
            return completed.returncode
    print("\nAll quality checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
