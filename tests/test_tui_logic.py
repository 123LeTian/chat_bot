from __future__ import annotations

import asyncio
import inspect
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from rich.console import Console

from src.core import ChatEngine, ChatEngineConfig, PresetManager, SessionManager, UserManager
from src.core.chat_engine import ChatStreamEvent
from src.interface.ui_protocol import UIProtocol
from src.models.schemas import Message, Preset, Session, TokenStats, User
from src.storage import SQLiteBackend
from src.ui.tui.app import AsyncPrompt, TUIApplication, select_by_index_or_id
from src.ui.tui.chat_view import render_chat_stream
from src.ui.tui.menu_view import route_main_menu_command, route_preset_menu_command
from src.ui.tui.widgets import format_preset_label, format_session_label, format_token_usage


@pytest.fixture
async def backend(tmp_path: Path) -> AsyncIterator[SQLiteBackend]:
    sqlite = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await sqlite.initialize()
    try:
        yield sqlite
    finally:
        await sqlite.close()


@pytest.fixture
async def app(backend: SQLiteBackend) -> TUIApplication:
    user_manager = UserManager(backend)
    preset_manager = PresetManager(backend)
    session_manager = SessionManager(backend)
    chat_engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True, model_name="mock-chat"))
    return TUIApplication(
        user_manager,
        preset_manager,
        session_manager,
        chat_engine,
        console=Console(record=True, width=100),
        config={"llm": {"models": [{"name": "mock-chat"}]}},
    )


def test_menu_command_routes() -> None:
    assert route_main_menu_command("1") == "new_chat"
    assert route_main_menu_command("QUIT") == "quit"
    assert route_main_menu_command("?") == "unknown"
    assert route_preset_menu_command("3") == "edit"
    assert route_preset_menu_command("x") == "unknown"


def test_widget_formatters() -> None:
    session = Session(user_id="u1", title="教学会话", model_name="mock-chat")
    preset = Preset(name="助教", system_prompt="请耐心解释。", is_builtin=True)
    stats = TokenStats(session_id=session.id, total_prompt_tokens=3, total_completion_tokens=5)

    assert format_session_label(session) == "教学会话 [mock-chat]"
    assert format_preset_label(None) == "不使用预设"
    assert format_preset_label(preset) == "助教 (内置)"
    assert "prompt 3" in format_token_usage(stats)


def test_ui_protocol_can_be_implemented_by_tui(app: TUIApplication) -> None:
    assert isinstance(app, UIProtocol)


def test_main_module_is_importable() -> None:
    import src.main as main_module

    assert callable(main_module.main)
    assert callable(main_module.run_smoke_check)


def test_smoke_does_not_block_even_when_mock_mode_env_is_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MOCK_MODE", "false")
    result = subprocess.run(
        [sys.executable, "-m", "src.main", "--smoke"],
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )

    assert result.returncode == 0
    assert "Smoke check passed" in result.stdout


async def test_app_initializes_with_mock_engine_without_api_key(
    backend: SQLiteBackend,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("API_KEY", raising=False)
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True, model_name="mock-chat"))
    app = TUIApplication(
        UserManager(backend),
        PresetManager(backend),
        SessionManager(backend),
        engine,
        console=Console(record=True),
    )

    action = await asyncio.wait_for(app.handle_main_menu("q"), timeout=1)

    assert action == "quit"
    assert app.running is False


def test_async_prompt_uses_prompt_async_and_no_blocking_input_in_tui() -> None:
    source = inspect.getsource(AsyncPrompt.ask)
    tui_sources = "\n".join(
        path.read_text(encoding="utf-8") for path in Path("src/ui/tui").glob("*.py")
    )

    assert "prompt_async" in source
    assert "input(" not in tui_sources


async def test_render_chat_stream_consumes_chat_stream_event_protocol() -> None:
    async def events() -> AsyncIterator[ChatStreamEvent]:
        yield ChatStreamEvent(type="chunk", content="你")
        yield ChatStreamEvent(type="chunk", content="好")
        yield ChatStreamEvent(
            type="done",
            content="你好",
            token_stats=TokenStats(
                session_id="s1",
                total_prompt_tokens=1,
                total_completion_tokens=2,
            ),
            model_name="mock-chat",
        )

    console = Console(record=True, width=80)
    result = await render_chat_stream(console, events())

    assert result.content == "你好"
    assert result.token_stats is not None
    assert "本轮 token" in console.export_text()


async def test_menu_route_does_not_block_event_loop(app: TUIApplication) -> None:
    action = await asyncio.wait_for(app.handle_main_menu("?"), timeout=1)

    assert action == "unknown"


async def test_chat_turn_saves_user_before_ai_and_consumes_stream(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    user = await backend.create_user(User(username="alice"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="测试", model_name="mock-chat")
    )

    await app.run_chat_turn(session, "请解释 async", None)
    messages = await backend.list_messages(session.id)

    assert [message.role for message in messages] == ["human", "ai"]
    assert messages[0].content == "请解释 async"
    assert "请解释 async" in messages[1].content
    assert (await backend.get_session_token_stats(session.id)).total_completion_tokens > 0


def test_select_by_index_or_id_supports_index_and_id() -> None:
    user = User(username="alice")

    assert select_by_index_or_id([user], "1") == user
    assert select_by_index_or_id([user], user.id) == user
    assert select_by_index_or_id([user], "alice", id_attr="username") == user
    assert select_by_index_or_id([user], "missing") is None


def test_tui_layer_does_not_import_concrete_storage_backends() -> None:
    tui_source = "\n".join(
        path.read_text(encoding="utf-8") for path in Path("src/ui/tui").glob("*.py")
    )

    assert "src.storage" not in tui_source
    assert "SQLiteBackend" not in tui_source
    assert "MySQLBackend" not in tui_source
    assert "FileBackend" not in tui_source

async def test_tui_model_command_switches_engine_and_persists_session_model(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    user = await backend.create_user(User(username="model-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="模型切换", model_name="mock-chat")
    )
    await backend.add_message(Message(session_id=session.id, role="human", content="历史仍在"))

    await app.switch_chat_model(session, "mock-next")

    assert app.chat_engine.model_name == "mock-next"
    assert session.model_name == "mock-next"
    assert (await backend.get_session(session.id)).model_name == "mock-next"
    assert (await backend.list_sessions(user.id))[0].model_name == "mock-next"
    assert [message.content for message in await backend.list_messages(session.id)] == ["历史仍在"]


async def test_settings_shows_current_user_statistics(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    user = await backend.create_user(User(username="stats-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="stats", model_name="mock-chat")
    )
    await backend.add_message(Message(session_id=session.id, role="human", content="hello"))
    await backend.update_session_tokens(session.id, 4, 6)

    await app.show_settings()

    output = app.console.export_text()
    assert "stats-user" in output
    assert "会话数量：1" in output
    assert "消息数量：1" in output
    assert "Token 总量：10" in output
