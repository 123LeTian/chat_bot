from __future__ import annotations

import os
import threading
from io import BytesIO

import pytest

from src.core.chat_engine import (
    ChatEngineConfig,
    ChatEngineError,
    MockChatModel,
    ModelClientFactory,
)
from src.core.model_manager import ModelConnectionError, ModelManager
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
    assert "PROVIDER_TEST_KEY=fake-secret" in content
    assert "API_BASE_URL=https://provider.invalid/v1" not in content
    assert "MODEL_NAME=provider-chat" not in content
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
    assert "API_BASE_URL=https://provider.invalid/v2" not in updated_content
    assert "MODEL_NAME=provider-chat" not in updated_content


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
    assert "API_BASE_URL=" not in content
    assert "MODEL_NAME=" not in content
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
async def test_model_secret_file_read_runs_off_event_loop_thread(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    dotenv = tmp_path / ".env"
    dotenv.write_text("MODEL_TEST_KEY=secret\n", encoding="utf-8")
    manager = ModelManager(
        storage,
        {"models_path": str(tmp_path / "models.json"), "dotenv_path": str(dotenv)},
    )
    model = await manager.create_model(
        display_name="test", model_name="test-model",
        api_base_url="https://provider.example/v1", api_key_env_name="MODEL_TEST_KEY",
        description="",
    )
    monkeypatch.delenv("MODEL_TEST_KEY", raising=False)
    event_loop_thread = threading.get_ident()
    reader_threads: list[int] = []
    original_reader = manager._read_dotenv_value

    def recording_reader(env_name: str) -> str | None:
        reader_threads.append(threading.get_ident())
        return original_reader(env_name)

    monkeypatch.setattr(manager, "_read_dotenv_value", recording_reader)

    await manager.get_model(model.id)

    assert os.environ["MODEL_TEST_KEY"] == "secret"
    assert reader_threads
    assert all(thread_id != event_loop_thread for thread_id in reader_threads)


@pytest.mark.asyncio
async def test_model_catalog_file_read_runs_off_event_loop_thread(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {"models_path": str(tmp_path / "models.json")})
    event_loop_thread = threading.get_ident()
    reader_threads: list[int] = []
    original_reader = manager._read_custom

    def recording_reader():
        reader_threads.append(threading.get_ident())
        return original_reader()

    monkeypatch.setattr(manager, "_read_custom", recording_reader)

    await manager.create_model(
        display_name="test", model_name="test-model",
        api_base_url="https://provider.example/v1", api_key_env_name="MODEL_TEST_KEY",
        description="",
    )

    assert reader_threads
    assert all(thread_id != event_loop_thread for thread_id in reader_threads)


@pytest.mark.asyncio
async def test_connection_rejects_multiple_legacy_models_before_network_probe(tmp_path) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {"models_path": str(tmp_path / "models.json")})
    first = await manager.create_model(
        display_name="qwen", model_name="qwen3.7-plus",
        api_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        api_key_env_name="API_KEY", description="",
    )
    await manager.create_model(
        display_name="deepseek", model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1", api_key_env_name="API_KEY",
        description="",
    )
    called = False

    async def probe(_model, _secret):
        nonlocal called
        called = True
        return True

    with pytest.raises(ModelConnectionError, match="多个旧模型共用 API_KEY"):
        await manager.test_connection(first.id, probe=probe, raise_on_error=True)
    assert called is False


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
async def test_multiple_models_use_isolated_keys_and_restart_restores_each_secret(
    tmp_path, monkeypatch
) -> None:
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

    qwen_env = manager.api_key_env_name_for(
        "qwen3.7-plus", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    deepseek_env = manager.api_key_env_name_for(
        "deepseek-v4-pro", "https://api.deepseek.com/v1"
    )
    assert qwen_env != deepseek_env

    qwen = await manager.save_model_with_secret(
        secret="qwen-secret",
        display_name="qwen3.7-plus",
        model_name="qwen3.7-plus",
        api_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        api_key_env_name=qwen_env,
        description="",
    )
    deepseek = await manager.save_model_with_secret(
        secret="deepseek-secret",
        display_name="deepseek-v4-pro",
        model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1",
        api_key_env_name=deepseek_env,
        description="",
    )

    content = dotenv.read_text(encoding="utf-8")
    assert f"{qwen_env}=qwen-secret" in content
    assert f"{deepseek_env}=deepseek-secret" in content
    metadata = (tmp_path / "models.json").read_text(encoding="utf-8")
    assert qwen_env in metadata and deepseek_env in metadata
    assert "qwen-secret" not in metadata and "deepseek-secret" not in metadata

    monkeypatch.delenv(qwen_env)
    monkeypatch.delenv(deepseek_env)
    restarted = ModelManager(
        storage,
        {"models_path": str(tmp_path / "models.json"), "dotenv_path": str(dotenv)},
    )
    qwen_reloaded = await restarted.get_model(qwen.id)
    assert os.environ[qwen_env] == "qwen-secret"
    assert deepseek_env not in os.environ
    deepseek_reloaded = await restarted.get_model(deepseek.id)
    assert os.environ[deepseek_env] == "deepseek-secret"

    captured: list[str] = []

    class FakeClient:
        def __init__(self, **kwargs):
            captured.append(str(kwargs["api_key"]))

    factory = ModelClientFactory(FakeClient)
    factory.create(qwen_reloaded, ChatEngineConfig())
    factory.create(deepseek_reloaded, ChatEngineConfig())
    assert captured == ["qwen-secret", "deepseek-secret"]


@pytest.mark.asyncio
async def test_legacy_shared_key_is_preserved_until_models_are_migrated(tmp_path) -> None:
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
    first = await manager.create_model(
        display_name="qwen", model_name="qwen3.7-plus",
        api_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        api_key_env_name="API_KEY", description="",
    )
    second = await manager.create_model(
        display_name="deepseek", model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1", api_key_env_name="API_KEY",
        description="",
    )

    first_env = manager.api_key_env_name_for(first.model_name, first.api_base_url)
    migrated_first = await manager.save_model_with_secret(
        secret="qwen-fake",
        overwrite=True,
        existing_model_id=first.id,
        display_name=first.display_name, model_name=first.model_name,
        api_base_url=first.api_base_url, api_key_env_name=first_env, description="",
    )
    content = dotenv.read_text(encoding="utf-8")
    assert migrated_first.id == first.id
    assert "API_KEY=" in content
    assert f"{first_env}=qwen-fake" in content
    assert (await manager.get_model(second.id)).api_key_env_name == "API_KEY"

    second_env = manager.api_key_env_name_for(second.model_name, second.api_base_url)
    migrated_second = await manager.save_model_with_secret(
        secret="deepseek-fake", overwrite=True, existing_model_id=second.id,
        display_name=second.display_name, model_name=second.model_name,
        api_base_url=second.api_base_url, api_key_env_name=second_env, description="",
    )
    assert migrated_second.id == second.id
    assert f"{first_env}=qwen-fake" in dotenv.read_text(encoding="utf-8")
    assert f"{second_env}=deepseek-fake" in dotenv.read_text(encoding="utf-8")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "message"),
    [
        (type("Unauthorized", (Exception,), {"status_code": 401})("secret-value"), "鉴权失败"),
        (type("Limited", (Exception,), {"status_code": 429})("secret-value"), "限流或额度不足"),
        (TimeoutError("secret-value"), "连接超时"),
    ],
)
async def test_connection_errors_are_specific_and_sanitized(tmp_path, error, message) -> None:
    storage = FileBackend(base_path=tmp_path / "store")
    await storage.initialize()
    manager = ModelManager(storage, {})

    async def broken_probe(_model, _secret):
        raise error

    with pytest.raises(ModelConnectionError, match=message) as captured:
        await manager.test_connection(
            "builtin:mock-chat", probe=broken_probe, raise_on_error=True
        )
    assert "secret-value" not in str(captured.value)
