from __future__ import annotations

import inspect
import json
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from langchain_core.chat_history import BaseChatMessageHistory

from src.core import (
    ChatEngine,
    ChatEngineConfig,
    ConfigManager,
    ModelCompareService,
    PresetManager,
    SessionChatMessageHistory,
    SessionManager,
    StructuredLogger,
    UserManager,
)
from src.models.schemas import ModelCompareRequest, Preset, Session, User
from src.storage import SQLiteBackend
from src.ui.tui.chat_view import render_chat_stream

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
async def backend(tmp_path: Path) -> AsyncIterator[SQLiteBackend]:
    storage = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await storage.initialize()
    try:
        yield storage
    finally:
        await storage.close()


async def test_mock_mode_complete_flow_with_memory_search_export_and_logs(
    backend: SQLiteBackend,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("API_KEY", raising=False)
    structured_logger = StructuredLogger({"log_dir": "logs"}, tmp_path)
    user_manager = UserManager(backend, structured_logger)
    preset_manager = PresetManager(backend, logger=structured_logger)
    session_manager = SessionManager(
        backend,
        {"export": {"base_dir": str(tmp_path / "users")}},
        structured_logger,
    )
    chat_engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=True, model_name="mock-chat"),
        logger=structured_logger,
    )

    await preset_manager.initialize_builtin_presets()
    user = await user_manager.create_user("alice", switch=True)
    preset_manager.set_current_user(user)
    session_manager.set_current_user(user)
    preset = (await preset_manager.list_presets(include_none=False))[0]
    session = await session_manager.create_session(
        title="new chat",
        model_name="mock-chat",
        preset_id=preset.id,
    )

    first_user_text = "first integration message"
    await session_manager.save_user_message_before_llm(session.id, first_user_text)
    messages_before_llm = await session_manager.list_messages(session.id)
    assert [(message.role, message.content) for message in messages_before_llm] == [
        ("human", first_user_text)
    ]

    first_events = [
        event async for event in chat_engine.stream_chat(session.id, first_user_text, preset)
    ]
    first_done = first_events[-1]
    await session_manager.save_ai_message_after_stream(
        session.id,
        first_done.content,
        completion_tokens=first_done.token_stats.total_completion_tokens,
    )
    first_total = await session_manager.update_session_tokens(
        session.id,
        prompt_tokens=first_done.token_stats.total_prompt_tokens,
        completion_tokens=first_done.token_stats.total_completion_tokens,
    )

    titled = await session_manager.get_session(session.id)
    assert titled.title == first_user_text[:30]
    assert first_total.total_prompt_tokens == 0
    assert first_total.total_completion_tokens == 0

    second_user_text = "second integration message"
    await session_manager.save_user_message_before_llm(session.id, second_user_text)
    second_events = [
        event async for event in chat_engine.stream_chat(session.id, second_user_text, preset)
    ]
    second_done = second_events[-1]
    await session_manager.save_ai_message_after_stream(
        session.id,
        second_done.content,
        completion_tokens=second_done.token_stats.total_completion_tokens,
    )
    await session_manager.update_session_tokens(
        session.id,
        prompt_tokens=second_done.token_stats.total_prompt_tokens,
        completion_tokens=second_done.token_stats.total_completion_tokens,
    )

    assert isinstance(chat_engine.last_message_history, SessionChatMessageHistory)
    assert isinstance(chat_engine.last_message_history, BaseChatMessageHistory)
    built_contents = [str(message.content) for message in chat_engine.last_built_messages]
    assert first_user_text in built_contents
    assert second_user_text in built_contents
    assert any(
        "本地 mock 模型，用于无 API Key 的教学和测试。" in content for content in built_contents
    )

    loaded = await session_manager.get_session(session.id)
    loaded_messages = await session_manager.list_messages(loaded.id)
    assert loaded.model_name == "mock-chat"
    assert loaded.total_prompt_tokens == 0
    assert loaded.total_completion_tokens == 0
    assert [message.role for message in loaded_messages] == ["human", "ai", "human", "ai"]

    search_results = await session_manager.search_messages("integration")
    assert {result.message_role for result in search_results} == {"human"}
    assert all(result.session_title == first_user_text[:30] for result in search_results)

    export_path = await session_manager.export_session_markdown(session.id)
    exported = export_path.read_text(encoding="utf-8")
    assert export_path.parent == tmp_path / "users" / "alice" / "exports"
    assert "Model: `mock-chat`" in exported
    assert "Total Tokens:" in exported
    assert first_user_text in exported
    assert second_user_text in exported

    app_log = (tmp_path / "logs" / "app.jsonl").read_text(encoding="utf-8")
    records = [json.loads(line) for line in app_log.splitlines()]
    emitted_events = {record["event"] for record in records}
    assert {
        "user_created",
        "session_created",
        "message_saved",
        "llm_call_started",
        "export_created",
    } <= emitted_events
    assert "API_KEY" not in app_log
    assert "MYSQL_PASSWORD" not in app_log


async def test_user_isolation_and_delete_confirmation(
    backend: SQLiteBackend,
    tmp_path: Path,
) -> None:
    user_manager = UserManager(backend)
    alice = await user_manager.create_user("alice", switch=True)
    alice_sessions = SessionManager(backend, {"export": {"base_dir": str(tmp_path / "alice")}})
    alice_presets = PresetManager(backend)
    alice_sessions.set_current_user(alice)
    alice_presets.set_current_user(alice)
    alice_private = await alice_presets.create_custom_preset("alice-only", "only alice")
    alice_session = await alice_sessions.create_session()
    await alice_sessions.save_user_message_before_llm(alice_session.id, "alice secret")

    bob = await backend.create_user(User(username="bob"))
    bob_preset = await backend.create_preset(
        Preset(user_id=bob.id, name="bob-only", system_prompt="only bob")
    )
    bob_session = await backend.create_session(
        Session(user_id=bob.id, title="bob session", model_name="mock-chat")
    )

    assert [session.id for session in await alice_sessions.list_sessions()] == [alice_session.id]
    assert bob_session.id not in {session.id for session in await alice_sessions.list_sessions()}
    assert bob_preset.id not in {preset.id for preset in await alice_presets.list_presets()}
    assert alice_private.id in {preset.id for preset in await alice_presets.list_presets()}
    assert await alice_sessions.search_messages("bob") == []

    with pytest.raises(ValueError, match="confirm=True"):
        await alice_sessions.delete_session(alice_session.id)
    with pytest.raises(ValueError, match="confirm=True"):
        await user_manager.delete_user(alice.id)


async def test_dev_and_test_database_writes_are_isolated(tmp_path: Path) -> None:
    identifiers = {
        "dev": "requirement_change_round01_dev_user",
        "test": "requirement_change_round01_test_user",
    }
    backends: dict[str, SQLiteBackend] = {}
    try:
        for env, username in identifiers.items():
            backend = SQLiteBackend(
                {"storage": {"sqlite": {"path": str(tmp_path / env / "app.db")}}}
            )
            await backend.initialize()
            await backend.create_user(User(username=username))
            backends[env] = backend

        for env, backend in backends.items():
            own = await backend.get_user_by_username(identifiers[env])
            other_env = "test" if env == "dev" else "dev"
            other = await backend.get_user_by_username(identifiers[other_env])
            assert own is not None
            assert other is None
    finally:
        for backend in backends.values():
            await backend.close()


def test_config_and_smoke_do_not_require_real_api(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text(
        """
storage:
  type: sqlite
llm:
  default_model: yaml-mock
  mock_mode: true
""",
        encoding="utf-8",
    )
    (tmp_path / "config" / "logging.yaml").write_text("log_dir: logs\n", encoding="utf-8")
    (tmp_path / "config.test.yaml").write_text("{}\n", encoding="utf-8")
    (tmp_path / ".env.test").write_text(
        "MODEL_NAME=env-mock\nMOCK_MODE=true\nAPI_KEY=test-placeholder\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("API_KEY", raising=False)
    config = ConfigManager(tmp_path).load()
    chat_config = ChatEngineConfig.from_mapping(config)

    assert chat_config.mock_mode is True
    assert chat_config.model_name == "env-mock"

    result = subprocess.run(
        [sys.executable, "-m", "src.main", "--smoke"],
        cwd=PROJECT_ROOT,
        text=True,
        capture_output=True,
        timeout=10,
        check=False,
    )
    assert result.returncode == 0
    assert "Smoke check passed" in result.stdout


async def test_h2_mock_compare_and_failure_isolation() -> None:
    service = ModelCompareService(fail_model_names={"mock-b"})
    result = await service.compare_models(
        request=ModelCompareRequest(
            prompt="integration compare",
            model_names=["mock-a", "mock-b", "mock-c"],
        )
    )

    assert [item.model_name for item in result.results] == ["mock-a", "mock-b", "mock-c"]
    assert set(result.outputs) == {"mock-a", "mock-c"}
    assert set(result.errors) == {"mock-b"}


def test_tui_boundaries_and_async_stream_contract() -> None:
    tui_sources = "\n".join(
        path.read_text(encoding="utf-8") for path in (PROJECT_ROOT / "src/ui/tui").glob("*.py")
    )
    prompt_source = (PROJECT_ROOT / "src/ui/tui/app.py").read_text(encoding="utf-8")
    render_source = inspect.getsource(render_chat_stream)

    assert "src.storage" not in tui_sources
    assert "SQLiteBackend" not in tui_sources
    assert "MySQLBackend" not in tui_sources
    assert "PromptSession" in prompt_source
    assert "prompt_async" in prompt_source
    assert "ChatStreamEvent" in render_source


def test_round02_live_acceptance_script_covers_all_entity_cleanup_markers() -> None:
    from scripts.verify_multi_environment import MYSQL_TABLE_MARKERS, PREFIX

    assert PREFIX == "requirement_change_round02_"
    assert MYSQL_TABLE_MARKERS == {
        "users": "username",
        "sessions": "title",
        "messages": "content",
        "presets": "name",
        "user_configs": "value",
    }
