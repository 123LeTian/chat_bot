from __future__ import annotations

import pytest

from src.core.model_manager import ModelManager
from src.models.schemas import User, UserConfig
from src.storage.file_backend import FileBackend


@pytest.mark.asyncio
async def test_custom_model_crud_persists_without_secret_value(tmp_path, monkeypatch) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    user = await storage.create_user(User(username="model-owner"))
    path = tmp_path / "models.json"
    manager = ModelManager(storage, {"models_path": str(path)})
    monkeypatch.setenv("TEST_MODEL_KEY", "must-not-be-written")
    created = await manager.create_model(
        display_name="Test Model",
        model_name="test-model",
        api_base_url="https://example.invalid/v1",
        api_key_env_name="TEST_MODEL_KEY",
        description="safe metadata",
    )
    assert "must-not-be-written" not in path.read_text(encoding="utf-8")
    reloaded = ModelManager(storage, {"models_path": str(path)})
    assert (await reloaded.get_model(created.id)).model_name == "test-model"
    await reloaded.update_model(created.id, description="updated")
    again = ModelManager(storage, {"models_path": str(path)})
    assert (await again.get_model(created.id)).description == "updated"
    await reloaded.set_user_default(user.id, "test-model")
    assert await reloaded.get_user_default(user.id) == "test-model"
    await reloaded.delete_model(created.id)
    assert all(item.id != created.id for item in await reloaded.list_models())


@pytest.mark.asyncio
async def test_builtin_model_is_read_only(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {})
    with pytest.raises(ValueError, match="只读"):
        await manager.delete_model("builtin:mock-chat")


@pytest.mark.asyncio
async def test_legacy_placeholder_is_removed_and_default_falls_back(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    user = await storage.create_user(User(username="legacy"))
    manager = ModelManager(
        storage,
        {
            "llm": {
                "models": [
                    {"name": "mock-chat"},
                    {"name": "default-openai-compatible"},
                ]
            }
        },
    )
    await storage.set_user_config(
        UserConfig(user_id=user.id, key="default_model", value="default-openai-compatible")
    )
    assert [model.model_name for model in await manager.list_models()] == ["mock-chat"]
    assert await manager.get_user_default(user.id) == "mock-chat"
