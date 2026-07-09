"""存储层接口。"""

from src.storage.base import StorageBackend
from src.storage.factory import StorageFactory

__all__ = ["StorageBackend", "StorageFactory"]
