"""初始化当前配置选择的存储后端。"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from src.core.config_manager import ConfigManager  # noqa: E402
from src.storage.factory import StorageFactory  # noqa: E402


async def async_main() -> None:
    config = ConfigManager(PROJECT_ROOT).load()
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
