"""初始化当前配置选择的存储后端。"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"
sys.path.insert(0, str(PROJECT_ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from src.storage.factory import StorageFactory  # noqa: E402


def load_config() -> dict[str, Any]:
    """读取 config.yaml；敏感值仍通过 .env 注入。"""

    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"配置文件不存在: {CONFIG_PATH}")
    with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file) or {}
    if not isinstance(config, dict):
        raise ValueError("config.yaml 顶层必须是映射结构")
    return config


async def async_main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    config = load_config()
    backend = StorageFactory.create(config)
    try:
        await backend.initialize()
    except Exception as exc:
        print(f"数据库初始化失败：{exc}")
        raise
    else:
        storage_type = config.get("storage", {}).get("type", "unknown")
        print(f"数据库初始化成功：当前存储后端为 {storage_type}")
    finally:
        await backend.close()


def main() -> int:
    asyncio.run(async_main())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
