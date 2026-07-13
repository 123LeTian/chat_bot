from __future__ import annotations

import os
from io import BytesIO

import pytest

from src.core.chat_engine import (
    ChatEngineConfig,
    ChatEngineError,
    MockChatModel,
    ModelClientFactory,
)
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
            },
            "models_path": str(tmp_path / "models.json"),
        },
    )
    await storage.set_user_config(
        UserConfig(user_id=user.id, key="default_model", value="default-openai-compatible")
    )
    assert [model.model_name for model in await manager.list_models()] == ["mock-chat"]
    assert await manager.get_user_default(user.id) == "mock-chat"


@pytest.mark.asyncio
async def test_custom_model_validation_and_atomic_dotenv_update(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    models_path = tmp_path / "models.json"
    dotenv_path = tmp_path / ".env"
    dotenv_path.write_text("# keep this\nOTHER=value\n", encoding="utf-8")
    manager = ModelManager(
        storage, {"models_path": str(models_path), "dotenv_path": str(dotenv_path)}
    )
    common = dict(
        display_name="Provider",
        model_name="provider-chat",
        api_base_url="https://provider.invalid/v1",
        api_key_env_name="PROVIDER_TEST_KEY",
        description="",
    )
    for changes, message in (
        ({"api_base_url": ""}, "API Base URL"),
        ({"api_base_url": "ftp://bad.invalid"}, "http"),
        ({"api_key_env_name": "bad-name"}, "格式无效"),
    ):
        with pytest.raises(ValueError, match=message):
            await manager.save_model_with_secret(secret="fake-secret", **(common | changes))
    assert not models_path.exists()
    assert dotenv_path.read_text(encoding="utf-8") == "# keep this\nOTHER=value\n"

    created = await manager.save_model_with_secret(secret="fake-secret", **common)
    content = dotenv_path.read_text(encoding="utf-8")
    assert "# keep this" in content and "OTHER=value" in content
    assert "API_BASE_URL=https://provider.invalid/v1" in content
    assert "MODEL_NAME=provider-chat" in content
    assert "API_KEY=" in content
    assert "API_KEY=fake-secret" not in content
    assert os.environ["API_BASE_URL"] == "https://provider.invalid/v1"
    assert os.environ["MODEL_NAME"] == "provider-chat"
    assert "fake-secret" not in models_path.read_text(encoding="utf-8")
    assert created.api_key_env_name == "PROVIDER_TEST_KEY"
    with pytest.raises(ValueError, match="明确确认覆盖"):
        manager.update_dotenv("PROVIDER_TEST_KEY", "replacement")

    updated = await manager.save_model_with_secret(
        secret="replacement",
        overwrite=True,
        **(common | {"api_base_url": "https://provider.invalid/v2"}),
    )
    assert updated.id == created.id
    updated_content = dotenv_path.read_text(encoding="utf-8")
    assert "PROVIDER_TEST_KEY=replacement" in updated_content
    assert "API_BASE_URL=https://provider.invalid/v2" in updated_content
    assert "MODEL_NAME=provider-chat" in updated_content


def test_model_client_factory_builds_custom_client_and_never_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    from src.models.schemas import ModelDefinition

    factory = ModelClientFactory(FakeClient)
    config = ChatEngineConfig(mock_mode=True)
    builtin = ModelDefinition(
        id="builtin:mock-chat", display_name="mock-chat", model_name="mock-chat", is_builtin=True
    )
    assert isinstance(factory.create(builtin, config), MockChatModel)
    custom = ModelDefinition(
        display_name="Provider",
        model_name="provider-real-name",
        api_base_url="https://provider.invalid/v1",
        api_key_env_name="PROVIDER_FACTORY_KEY",
    )
    monkeypatch.setenv("PROVIDER_FACTORY_KEY", "fake-factory-secret")
    assert isinstance(factory.create(custom, config), FakeClient)
    assert captured["model"] == "provider-real-name"
    assert captured["base_url"] == "https://provider.invalid/v1"
    assert captured["api_key"]
    monkeypatch.delenv("PROVIDER_FACTORY_KEY")
    with pytest.raises(ChatEngineError, match="缺少环境变量"):
        factory.create(custom, config)

@pytest.mark.asyncio
async def test_dotenv_is_created_from_template_and_custom_key_is_added(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    template = tmp_path / ".env.example"
    template.write_text("# template\nAPI_KEY=\nMOCK_MODE=true\n", encoding="utf-8")
    dotenv = tmp_path / ".env"
    manager = ModelManager(
        storage,
        {
            "models_path": str(tmp_path / "models.json"),
            "dotenv_path": str(dotenv),
            "dotenv_template_path": str(template),
        },
    )
    await manager.save_model_with_secret(
        secret="fake-only",
        display_name="Provider",
        model_name="provider-chat",
        api_base_url="https://provider.invalid/v1",
        api_key_env_name="DEEPSEEK_API_KEY",
        description="",
    )
    content = dotenv.read_text(encoding="utf-8")
    assert content.startswith("# template\nAPI_KEY=\nMOCK_MODE=true\n")
    assert "DEEPSEEK_API_KEY=fake-only" in content
    assert "API_BASE_URL=https://provider.invalid/v1" in content
    assert "MODEL_NAME=provider-chat" in content
    assert "fake-only" not in (tmp_path / "models.json").read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_connection_probe_exceptions_are_controlled(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {})

    async def broken_probe(_model, _secret):
        raise TimeoutError("fake secret must stay internal")

    assert await manager.test_connection("builtin:mock-chat", probe=broken_probe) is False


@pytest.mark.asyncio
async def test_model_discovery_reads_openai_compatible_ids(tmp_path, monkeypatch) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {})
    captured = {}

    class Response(BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.close()

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["authorization"] = request.get_header("Authorization")
        captured["timeout"] = timeout
        return Response(
            b'{"data":[{"id":"deepseek-v4-flash"},{"id":"deepseek-v4-pro"}]}'
        )

    monkeypatch.setattr("src.core.model_manager.urlopen", fake_urlopen)

    assert await manager.discover_model_ids(
        "https://api.deepseek.com/v1/", "fake-discovery-key"
    ) == ["deepseek-v4-flash", "deepseek-v4-pro"]
    assert captured == {
        "url": "https://api.deepseek.com/v1/models",
        "authorization": "Bearer fake-discovery-key",
        "timeout": 10,
    }


@pytest.mark.asyncio
async def test_model_discovery_deduplicates_ids_and_rejects_unsupported_payload(
    tmp_path, monkeypatch
) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {})

    class Response(BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.close()

    monkeypatch.setattr(
        "src.core.model_manager.urlopen",
        lambda *_args, **_kwargs: Response(b'{"data":[{"id":"one"},{"id":"one"}]}'),
    )
    assert await manager.discover_model_ids("https://provider.example/v1", "fake-key") == [
        "one"
    ]

    monkeypatch.setattr(
        "src.core.model_manager.urlopen",
        lambda *_args, **_kwargs: Response(b'{"models":["unsupported"]}'),
    )
    with pytest.raises(ValueError, match="自动获取模型失败"):
        await manager.discover_model_ids("https://provider.example/v1", "fake-key")


@pytest.mark.asyncio
async def test_global_api_key_placeholder_is_filled_with_model_metadata(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    template = tmp_path / ".env.example"
    template.write_text(
        "API_BASE_URL=\nAPI_KEY=\nMODEL_NAME=\nMOCK_MODE=true\n",
        encoding="utf-8",
    )
    dotenv = tmp_path / ".env"
    manager = ModelManager(
        storage,
        {
            "models_path": str(tmp_path / "models.json"),
            "dotenv_path": str(dotenv),
            "dotenv_template_path": str(template),
        },
    )

    created = await manager.save_model_with_secret(
        secret="fake-global-key",
        display_name="deepseek-v4-pro",
        model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1",
        api_key_env_name="API_KEY",
        description="",
    )

    content = dotenv.read_text(encoding="utf-8")
    assert "API_KEY=fake-global-key" in content
    assert "API_BASE_URL=https://api.deepseek.com/v1" in content
    assert "MODEL_NAME=deepseek-v4-pro" in content
    assert created.api_key_env_name == "API_KEY"


@pytest.mark.asyncio
async def test_overwrite_migrates_old_custom_key_to_global_api_key(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    template = tmp_path / ".env.example"
    template.write_text("API_KEY=\nAPI_BASE_URL=\nMODEL_NAME=\n", encoding="utf-8")
    dotenv = tmp_path / ".env"
    dotenv.write_text("DEEPSEEK_API_KEY=old-fake\nAPI_KEY=\n", encoding="utf-8")
    manager = ModelManager(
        storage,
        {
            "models_path": str(tmp_path / "models.json"),
            "dotenv_path": str(dotenv),
            "dotenv_template_path": str(template),
        },
    )
    original = await manager.create_model(
        display_name="deepseek",
        model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1",
        api_key_env_name="DEEPSEEK_API_KEY",
        description="",
    )

    updated = await manager.save_model_with_secret(
        secret="new-fake",
        overwrite=True,
        display_name="deepseek",
        model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1",
        api_key_env_name="API_KEY",
        description="",
    )

    content = dotenv.read_text(encoding="utf-8")
    assert updated.id == original.id
    assert updated.api_key_env_name == "API_KEY"
    assert "API_KEY=new-fake" in content
    assert "DEEPSEEK_API_KEY=" not in content
