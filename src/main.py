"""项目入口。"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Any

from src.core import (
    ChatEngine,
    ChatEngineConfig,
    ConfigManager,
    ModelManager,
    PresetManager,
    SessionManager,
    StructuredLogger,
    UserManager,
)
from src.storage import StorageFactory
from src.ui.tui import TUIApplication

PROJECT_ROOT = Path(__file__).resolve().parents[1]

REQUIRED_CONFIG_FILES = (
    "pyproject.toml",
    "requirements.txt",
    ".env.example",
    ".env.dev.example",
    ".env.test.example",
    ".env.prod.example",
    "config.yaml",
    "config.dev.yaml",
    "config.test.yaml",
    "config.prod.yaml",
    "config/presets.yaml",
    "config/logging.yaml",
)

REQUIRED_DIRECTORIES = (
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
)


def _missing_paths(paths: tuple[str, ...]) -> list[str]:
    """返回缺失路径列表；smoke 只读文件系统，不创建业务数据。"""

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


def load_config() -> dict[str, Any]:
    return ConfigManager(PROJECT_ROOT).load()


async def run_tui() -> int:
    config = await asyncio.to_thread(load_config)
    structured_logger = StructuredLogger(config.get("logging", {}), PROJECT_ROOT)
    storage = StorageFactory.create(config)
    await storage.initialize()
    try:
        user_manager = UserManager(storage, structured_logger)
        preset_manager = PresetManager(storage, config, structured_logger)
        session_manager = SessionManager(storage, config, structured_logger)
        model_manager = ModelManager(storage, config)
        chat_engine = ChatEngine(
            storage,
            ChatEngineConfig.from_mapping(config),
            logger=structured_logger,
            model_manager=model_manager,
        )
        app = TUIApplication(
            user_manager,
            preset_manager,
            session_manager,
            chat_engine,
            config=config,
            model_manager=model_manager,
        )
        await app.start()
    finally:
        await structured_logger.close()
        await storage.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="langchain-chat 教学项目入口")
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="执行无阻塞项目骨架检查，不进入交互界面。",
    )
    parser.add_argument("--web", action="store_true", help="启动 Web 界面")
    parser.add_argument("--host", default="127.0.0.1", help="Web 服务监听地址")
    parser.add_argument("--port", type=int, default=8000, help="Web 服务监听端口")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.smoke:
        return run_smoke_check()

    if args.web:
        import uvicorn

        uvicorn.run("src.ui.web.app:app", host=args.host, port=args.port, reload=False)
        return 0

    return asyncio.run(run_tui())


if __name__ == "__main__":
    raise SystemExit(main())
