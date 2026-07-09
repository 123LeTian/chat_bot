from __future__ import annotations

import pytest

from src.storage.base import StorageBackend
from src.storage.factory import StorageFactory


def test_storage_backend_is_abstract() -> None:
    with pytest.raises(TypeError):
        StorageBackend()  # type: ignore[abstract]


def test_storage_backend_subclass_missing_methods_is_abstract() -> None:
    class PartialStorageBackend(StorageBackend):
        async def initialize(self) -> None:
            return None

        async def close(self) -> None:
            return None

    with pytest.raises(TypeError):
        PartialStorageBackend()  # type: ignore[abstract]


def test_storage_factory_rejects_missing_storage_type() -> None:
    with pytest.raises(ValueError, match="storage.type"):
        StorageFactory.create({"storage": {}})


def test_storage_factory_rejects_unknown_storage_type() -> None:
    with pytest.raises(ValueError, match="不支持"):
        StorageFactory.create({"storage": {"type": "redis"}})


def test_storage_factory_creates_known_backends() -> None:
    backend = StorageFactory.create(
        {"storage": {"type": "sqlite", "sqlite": {"path": "data/sqlite/app.db"}}}
    )

    assert isinstance(backend, StorageBackend)

def test_storage_backend_contract_includes_session_model_update() -> None:
    assert "update_session_model" in StorageBackend.__abstractmethods__