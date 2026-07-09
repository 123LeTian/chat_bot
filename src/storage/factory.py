"""存储后端工厂。"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from src.storage.base import StorageBackend

SUPPORTED_STORAGE_TYPES = {"sqlite", "mysql", "file"}


class StorageFactory:
    """根据配置创建具体存储后端。"""

    @staticmethod
    def create(config: Mapping[str, Any]) -> StorageBackend:
        storage_config = config.get("storage", {})
        if not isinstance(storage_config, Mapping):
            raise ValueError("storage 配置必须是映射结构")

        storage_type = storage_config.get("type")
        if not isinstance(storage_type, str) or not storage_type:
            raise ValueError("storage.type 不能为空")

        normalized_type = storage_type.lower()
        if normalized_type not in SUPPORTED_STORAGE_TYPES:
            supported = ", ".join(sorted(SUPPORTED_STORAGE_TYPES))
            raise ValueError(f"不支持的 storage.type: {storage_type}，可选值: {supported}")

        if normalized_type == "sqlite":
            from src.storage.sqlite_backend import SQLiteBackend

            return SQLiteBackend(config)
        if normalized_type == "file":
            from src.storage.file_backend import FileBackend

            return FileBackend(config)

        from src.storage.mysql_backend import MySQLBackend

        return MySQLBackend(config)
