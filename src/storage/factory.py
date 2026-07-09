"""存储后端工厂骨架。

Step 2 只定义选择逻辑边界，不实现或导入具体后端。
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from src.storage.base import StorageBackend

SUPPORTED_STORAGE_TYPES = {"sqlite", "mysql", "file"}


class StorageFactory:
    """根据配置创建存储后端的工厂。

    具体后端将在 Step 3 实现；当前阶段遇到已知类型也明确抛出
    NotImplementedError，避免误以为已经完成持久化能力。
    """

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

        raise NotImplementedError(f"{normalized_type} 后端将在 Step 3 实现")
