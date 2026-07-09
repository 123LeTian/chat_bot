"""项目入口。

当前 Step 1 只提供非交互式 smoke 检查，后续步骤会在这里接入 TUI。
"""

from __future__ import annotations

import argparse
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_CONFIG_FILES = (
    "pyproject.toml",
    "requirements.txt",
    ".env.example",
    "config.yaml",
    "config/presets.yaml",
    "config/logging.yaml",
)

REQUIRED_DIRECTORIES = (
    "config",
    "data/sqlite",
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
)


def _missing_paths(paths: tuple[str, ...]) -> list[str]:
    """返回缺失路径列表；Step 1 的 smoke 检查只读文件系统，不创建业务数据。"""

    return [path for path in paths if not (PROJECT_ROOT / path).exists()]


def run_smoke_check() -> int:
    """执行无阻塞启动检查，不进入 TUI、不连接真实 API。"""

    missing_files = _missing_paths(REQUIRED_CONFIG_FILES)
    missing_dirs = _missing_paths(REQUIRED_DIRECTORIES)

    if missing_files or missing_dirs:
        if missing_files:
            print("Missing config files:")
            for path in missing_files:
                print(f"- {path}")
        if missing_dirs:
            print("Missing directories:")
            for path in missing_dirs:
                print(f"- {path}")
        return 1

    print("Smoke check passed: project scaffold is ready.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="langchain-chat 教学项目入口")
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="执行无阻塞项目骨架检查，不进入交互界面。",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.smoke:
        return run_smoke_check()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
