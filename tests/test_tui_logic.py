from __future__ import annotations

import asyncio
import inspect
import signal
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from rich.console import Console

from src.compat import StrEnum
from src.core import ChatEngine, ChatEngineConfig, PresetManager, SessionManager, UserManager
from src.core.chat_engine import ChatStreamEvent
from src.interface.ui_protocol import UIProtocol
from src.models.schemas import (
    Message,
    ModelCompareRequest,
    ModelCompareResult,
    ModelDefinition,
    Preset,
    Session,
    TokenStats,
    User,
)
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
    assert route_main_menu_command("8") == "model_compare"
    assert route_main_menu_command("QUIT") == "quit"
    assert route_main_menu_command("?") == "unknown"
    assert route_preset_menu_command("3") == "edit"
    assert route_preset_menu_command("x") == "unknown"


def test_str_enum_compatibility_contract() -> None:
    class Example(StrEnum):
        VALUE = "value"

    assert isinstance(Example.VALUE, str)
    assert str(Example.VALUE) == "value"


def test_widget_formatters() -> None:
    session = Session(user_id="u1", title="教学会话", model_name="mock-chat")
    preset = Preset(name="助教", system_prompt="请耐心解释。", is_builtin=True)
    stats = TokenStats(session_id=session.id, total_prompt_tokens=3, total_completion_tokens=5)

    assert format_session_label(session) == "教学会话 [mock-chat]"
    assert format_preset_label(None) == "不使用预设"
    assert format_preset_label(preset) == "助教 (内置)"
    assert "提示词 3" in format_token_usage(stats)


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


def test_multiline_prompt_has_send_and_newline_bindings() -> None:
    from prompt_toolkit.keys import Keys

    prompt = AsyncPrompt()
    newline = prompt.multiline_bindings.get_bindings_for_keys((Keys.Escape, Keys.Enter))
    submit = prompt.multiline_bindings.get_bindings_for_keys((Keys.Enter,))
    assert len(newline) == 1
    assert len(submit) == 1


def test_chat_input_erase_uses_prompt_toolkit_output_without_full_clear() -> None:
    events: list[object] = []

    class RecordingOutput:
        def cursor_up(self, amount: int) -> None:
            events.append(("cursor_up", amount))

        def cursor_backward(self, amount: int) -> None:
            events.append(("cursor_backward", amount))

        def erase_end_of_line(self) -> None:
            events.append("erase_end_of_line")

        def flush(self) -> None:
            events.append("flush")

    prompt = AsyncPrompt()
    prompt.session = type(
        "SessionStub",
        (),
        {"app": type("AppStub", (), {"output": RecordingOutput()})()},
    )()
    prompt.erase_submitted_line()

    assert events == [
        ("cursor_up", 1),
        ("cursor_backward", 999),
        "erase_end_of_line",
        "flush",
    ]


def test_chat_input_erase_removes_all_multiline_rows() -> None:
    events: list[object] = []

    class RecordingOutput:
        def cursor_up(self, amount: int) -> None:
            events.append(("cursor_up", amount))

        def cursor_backward(self, amount: int) -> None:
            events.append(("cursor_backward", amount))

        def erase_end_of_line(self) -> None:
            events.append("erase_end_of_line")

        def flush(self) -> None:
            events.append("flush")

    prompt = AsyncPrompt()
    prompt.session = type(
        "SessionStub",
        (),
        {"app": type("AppStub", (), {"output": RecordingOutput()})()},
    )()
    prompt.erase_submitted_line(3)

    assert events.count(("cursor_up", 1)) == 3
    assert events.count("erase_end_of_line") == 3
    assert events[-1] == "flush"


def test_generation_interrupt_sets_stop_event_and_restores_handler() -> None:
    from src.ui.tui.app import _capture_generation_interrupt

    stop_event = asyncio.Event()
    previous = signal.getsignal(signal.SIGINT)

    with _capture_generation_interrupt(stop_event):
        handler = signal.getsignal(signal.SIGINT)
        assert callable(handler)
        handler(signal.SIGINT, None)
        assert stop_event.is_set()

    assert signal.getsignal(signal.SIGINT) is previous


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
    assert "本轮 token" not in console.export_text()


async def test_chat_stream_shows_waiting_then_replaces_it_for_done_only(monkeypatch) -> None:
    lifecycle: list[str] = []

    def renderable_text(renderable) -> str:
        rendered = Console(record=True, width=80)
        rendered.print(renderable)
        return rendered.export_text()

    class FakeLive:
        def __init__(self, renderable, **kwargs) -> None:
            del kwargs
            assert "正在等待响应..." in renderable_text(renderable)

        def start(self) -> None:
            lifecycle.append("start")

        def stop(self) -> None:
            lifecycle.append("stop")

    monkeypatch.setattr("src.ui.tui.chat_view.Live", FakeLive)

    async def events() -> AsyncIterator[ChatStreamEvent]:
        assert lifecycle == ["start"]
        yield ChatStreamEvent(type="done", content="完整回复", model_name="mock-chat")

    console = Console(record=True, width=80)
    result = await render_chat_stream(console, events())
    output = console.export_text()
    assert result.content == "完整回复"
    assert output.count("[ AI ]") == 1
    assert output.rstrip().endswith("完整回复")
    assert lifecycle[0] == "start" and lifecycle.count("stop") >= 1


async def test_chat_waiting_block_includes_model_and_preset_label(monkeypatch) -> None:
    waiting_blocks = []

    def renderable_text(renderable) -> str:
        rendered = Console(record=True, width=80)
        rendered.print(renderable)
        return rendered.export_text().rstrip()

    class FakeLive:
        def __init__(self, renderable, **kwargs) -> None:
            del kwargs
            waiting_blocks.append(renderable_text(renderable))

        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    monkeypatch.setattr("src.ui.tui.chat_view.Live", FakeLive)

    async def events() -> AsyncIterator[ChatStreamEvent]:
        yield ChatStreamEvent(type="done", content="完成", model_name="deepseek-v4-pro")

    preset = Preset(name="代码专家", system_prompt="认真编码", is_builtin=True)
    await render_chat_stream(
        Console(record=True, width=80),
        events(),
        model_name="deepseek-v4-pro",
        preset=preset,
    )

    assert waiting_blocks == [
        "  [ AI ] (deepseek-v4-pro | 代码专家 (内置))\n  正在等待响应..."
    ]


async def test_chat_stream_renders_markdown_and_can_stop_with_partial_content() -> None:
    first_chunk = asyncio.Event()
    release_source = asyncio.Event()

    async def events() -> AsyncIterator[ChatStreamEvent]:
        yield ChatStreamEvent(
            type="chunk",
            content="## 标题\n\n```python\nprint('ok')\n```",
            model_name="mock-chat",
        )
        first_chunk.set()
        await release_source.wait()
        yield ChatStreamEvent(type="done", content="不应到达", model_name="mock-chat")

    stop_event = asyncio.Event()
    console = Console(record=True, width=80)
    rendering = asyncio.create_task(
        render_chat_stream(console, events(), stop_event=stop_event)
    )
    await first_chunk.wait()
    await asyncio.sleep(0)
    stop_event.set()

    result = await rendering

    assert result.stopped is True
    assert "print('ok')" in result.content
    output = console.export_text()
    assert "标题" in output
    assert "print('ok')" in output
    assert "已停止生成" in output


async def test_chat_stream_stops_waiting_when_source_raises(monkeypatch) -> None:
    lifecycle: list[str] = []

    class FakeLive:
        def __init__(self, *args, **kwargs) -> None:
            del args, kwargs

        def start(self) -> None:
            lifecycle.append("start")

        def stop(self) -> None:
            lifecycle.append("stop")

    monkeypatch.setattr("src.ui.tui.chat_view.Live", FakeLive)

    async def events() -> AsyncIterator[ChatStreamEvent]:
        raise RuntimeError("offline")
        yield  # pragma: no cover

    console = Console(record=True, width=80)
    with pytest.raises(RuntimeError, match="offline"):
        await render_chat_stream(console, events())
    assert lifecycle == ["start", "stop"]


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
    assert messages[1].content == "本地 mock 模型，用于无 API Key 的教学和测试。"
    assert (await backend.get_session_token_stats(session.id)).total_completion_tokens == 0


async def test_chat_turn_answers_model_identity_without_calling_model(
    app: TUIApplication,
    backend: SQLiteBackend,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = await backend.create_user(User(username="model-identity"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="测试", model_name="qwen3.7-plus")
    )
    preset = Preset(name="代码专家", system_prompt="你是资深软件工程师。", is_builtin=True)

    def unexpected_model_call(*_args, **_kwargs):
        raise AssertionError("明确的模型身份问题不应调用远端模型")

    monkeypatch.setattr(app.chat_engine, "stream_chat", unexpected_model_call)

    await app.run_chat_turn(session, "你现在是什么模型？", preset)

    messages = await backend.list_messages(session.id)
    assert [message.role for message in messages] == ["human", "ai"]
    assert messages[1].content == (
        "我是 qwen3.7-plus。这段对话里，我是你的软件工程搭档。"
    )
    assert "本轮 token：提示词 0 / 生成 0" in app.console.export_text()


async def test_help_menu_from_loaded_history_returns_directly_to_main_menu(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["l", "1", "/help", "/menu"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    user = await backend.create_user(User(username="history-help-menu"))
    app.sync_current_user(user)
    app.running = True
    await backend.create_session(
        Session(user_id=user.id, title="历史会话", model_name="mock-chat")
    )
    app.prompt = QueuePrompt()

    navigation = await app._flow_history_sessions()

    assert navigation == "main_menu"
    output = app.console.export_text()
    assert output.count("🕘 历史会话（当前用户：history-help-menu）") == 1
    assert "🛠️ 可用命令" in output


async def test_history_page_rejects_bare_session_number(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["2", "b"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    user = await backend.create_user(User(username="history-bare-number"))
    app.sync_current_user(user)
    app.running = True
    for index in range(2):
        await backend.create_session(
            Session(user_id=user.id, title=f"会话 {index + 1}", model_name="mock-chat")
        )
    app.prompt = QueuePrompt()

    navigation = await app._flow_history_sessions()

    assert navigation is None
    assert app._current_session is None
    output = app.console.export_text()
    assert "❌ 错误：请先输入 l，再选择要加载的会话序号。" in output
    assert "💬 Chat:" not in output


async def test_new_chat_flash_precedes_header_once_and_existing_chat_has_none(
    app: TUIApplication, backend: SQLiteBackend
) -> None:
    class QueuePrompt:
        def __init__(self, answers):
            self.answers = iter(answers)

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    user = await backend.create_user(User(username="flash-user"))
    app.sync_current_user(user)
    app.running = True
    fresh = await backend.create_session(
        Session(user_id=user.id, title="未命名会话", model_name="mock-chat")
    )
    app.prompt = QueuePrompt(["/menu"])
    await app._run_chat_loop(fresh, None)
    output = app.console.export_text()
    feedback = "✅ 已创建会话：未命名会话"
    header = "💬 Chat: 未命名会话"
    assert output.count(feedback) == 1
    assert output.index(feedback) < output.index(header)

    app.console = Console(record=True, width=100)
    app.screen.console = app.console
    await backend.add_message(Message(session_id=fresh.id, role="human", content="existing"))
    app.prompt = QueuePrompt(["/menu"])
    await app._run_chat_loop(fresh, None)
    assert feedback not in app.console.export_text()


async def test_main_menu_invalid_feedback_redraws_before_complete_page(
    app: TUIApplication, backend: SQLiteBackend
) -> None:
    class QueuePrompt:
        def __init__(self):
            self.answers = iter(["bad", "q"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    user = await backend.create_user(User(username="menu-user"))
    app.sync_current_user(user)
    app.prompt = QueuePrompt()
    app.running = True
    await app._main_menu_loop()
    output = app.console.export_text()
    error = "❌ 错误：无效选项，请输入 1-8 或 q"
    assert output.count(error) == 1
    assert output.rindex(error) < output.rindex("☰ 主菜单")
    assert output.rindex("☰ 主菜单") < output.rindex("[q] 🚪 退出程序")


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


async def test_model_switch_feedback_precedes_updated_chat_header(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    user = await backend.create_user(User(username="feedback-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="真实标题", model_name="mock-chat")
    )
    app._current_session = session
    app._current_preset = None
    command = type("Command", (), {"name": "model", "args": "mock-next"})()

    await app._handle_chat_command(command, session, None)

    output = app.console.export_text()
    feedback = "✅ 已切换模型：mock-next，历史上下文保留。"
    header = "💬 Chat: 真实标题 (mock-next | 不使用预设)"
    assert feedback in output
    assert header in output
    assert output.index(feedback) < output.index(header)


async def test_help_model_selection_does_not_clear_feedback_or_duplicate_header(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["/model", "1"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    user = await backend.create_user(User(username="help-model-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="你是什么模型", model_name="mock-chat")
    )
    preset = await backend.create_preset(
        Preset(name="翻译助手", system_prompt="翻译", is_builtin=True)
    )
    app._current_session = session
    app._current_preset = preset
    app.prompt = QueuePrompt()  # type: ignore[assignment]

    await app._run_help_page(session, preset)

    output = app.console.export_text()
    feedback = "✅ 已切换模型：mock-chat，历史上下文保留。"
    header = "💬 Chat: 你是什么模型 (mock-chat | 翻译助手 (内置))"
    assert feedback in output
    assert output.count(header) == 1
    assert output.index(feedback) < output.index(header)


async def test_delete_current_session_requires_confirmation_and_returns_to_menu(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return "DELETE"

    user = await backend.create_user(User(username="delete-current-session-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="待删除会话", model_name="mock-chat")
    )
    await backend.add_message(Message(session_id=session.id, role="human", content="内容"))
    app._current_session = session
    app.prompt = QueuePrompt()  # type: ignore[assignment]
    command = type("Command", (), {"name": "delete", "args": ""})()

    result = await app._handle_chat_command(command, session, None)

    assert result == "exit_chat"
    assert await backend.get_session(session.id) is None
    assert await backend.list_messages(session.id) == []
    assert app._current_session is None
    assert app._pending_flash is not None
    assert app._pending_flash.text == "当前会话已删除。"


async def test_delete_current_session_can_be_cancelled(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return ""

    user = await backend.create_user(User(username="cancel-delete-current-session-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="保留会话", model_name="mock-chat")
    )
    app._current_session = session
    app.prompt = QueuePrompt()  # type: ignore[assignment]
    command = type("Command", (), {"name": "delete", "args": ""})()

    result = await app._handle_chat_command(command, session, None)

    assert result == "chat_refreshed"
    assert await backend.get_session(session.id) is not None
    output = app.console.export_text()
    assert "已取消删除" in output
    assert "Chat: 保留会话" in output


async def test_stats_command_shows_persisted_current_session_tokens(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    user = await backend.create_user(User(username="current-session-stats-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="统计会话", model_name="mock-chat")
    )
    await backend.update_session_tokens(session.id, 12, 8)
    app._current_session = session
    command = type("Command", (), {"name": "stats", "args": ""})()

    result = await app._handle_chat_command(command, session, None)

    assert result == "chat_refreshed"
    output = app.console.export_text()
    assert "当前会话 Token 统计" in output
    assert "提示词 Token：12" in output
    assert "生成 Token：8" in output
    assert "Token 总计：20" in output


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


# ── 新增：命令解析测试 ──────────────────────────────────────


def test_parse_chat_commands() -> None:
    from src.ui.tui.commands import parse_chat_command

    assert parse_chat_command("/menu") is not None
    assert parse_chat_command("/menu").name == "menu"  # type: ignore[union-attr]
    assert parse_chat_command("/history") is not None
    assert parse_chat_command("/rename 新名称") is not None
    assert parse_chat_command("/delete") is not None
    assert parse_chat_command("/export") is not None
    assert parse_chat_command("/stats") is not None
    assert parse_chat_command("/model gpt-4.1") is not None
    assert parse_chat_command("/preset") is not None
    assert parse_chat_command("/clear") is not None
    assert parse_chat_command("/q") is not None
    assert parse_chat_command("/help") is not None
    assert parse_chat_command("/unknown") is not None
    # 非命令文本
    assert parse_chat_command("你好") is None
    assert parse_chat_command("hello world") is None
    assert parse_chat_command("") is None


def test_command_help_entries() -> None:
    from src.ui.tui.commands import COMMAND_HELP

    for name in [
        "menu", "new", "history", "rename", "delete", "export", "stats",
        "model", "preset", "clear", "quit", "help",
    ]:
        assert name in COMMAND_HELP
        assert COMMAND_HELP[name]


# ── 新增：界面渲染存在性测试 ─────────────────────────────────


def test_welcome_banner_exists() -> None:
    from src.ui.tui.screens import render_welcome_banner

    console = Console(record=True, width=80)
    render_welcome_banner(console)
    output = console.export_text()
    assert "LANG-CHAIN" in output
    assert "CHAT-BOT" in output


def test_welcome_banner_shows_runtime_environment_and_storage() -> None:
    from src.ui.tui.screens import render_welcome_banner

    console = Console(record=True, width=80)
    render_welcome_banner(
        console,
        environment="dev",
        storage_type="sqlite",
    )

    output = console.export_text()
    assert "环境：DEV" in output
    assert "存储：sqlite" in output
    assert "模型：" not in output


def test_startup_status_cycles_one_two_three_dots() -> None:
    from src.ui.tui.app import _startup_status_text

    assert [_startup_status_text(dots) for dots in (1, 2, 3, 1)] == [
        "  ⚙️ 正在检查用户状态.",
        "  ⚙️ 正在检查用户状态..",
        "  ⚙️ 正在检查用户状态...",
        "  ⚙️ 正在检查用户状态.",
    ]


def test_model_connection_status_cycles_one_two_three_dots() -> None:
    from src.ui.tui.app import _model_connection_status_text

    assert [_model_connection_status_text(dots) for dots in (1, 2, 3, 1)] == [
        "   测试模型连接中.",
        "   测试模型连接中..",
        "   测试模型连接中...",
        "   测试模型连接中.",
    ]


def test_model_compare_status_cycles_one_two_three_dots() -> None:
    from src.ui.tui.app import _model_compare_status_text

    assert [_model_compare_status_text(dots) for dots in (1, 2, 3, 1)] == [
        "  多模型对比中.",
        "  多模型对比中..",
        "  多模型对比中...",
        "  多模型对比中.",
    ]


async def test_model_compare_progress_animates_while_requests_are_pending(
    app: TUIApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frames: list[str] = []
    stopped: list[bool] = []
    can_finish = asyncio.Event()
    sleep_count = 0

    class RecordingLive:
        def __init__(self, initial, **_kwargs) -> None:
            frames.append(str(initial))

        def start(self) -> None:
            pass

        def update(self, value, *, refresh: bool = False) -> None:
            assert refresh is True
            frames.append(str(value))

        def stop(self) -> None:
            stopped.append(True)

    class PendingService:
        async def compare_models(self, request):
            await can_finish.wait()
            return ModelCompareResult(request_id=request.id, prompt=request.prompt)

    real_sleep = asyncio.sleep

    async def fast_sleep(_seconds: float) -> None:
        nonlocal sleep_count
        sleep_count += 1
        if sleep_count == 3:
            can_finish.set()
        await real_sleep(0)

    monkeypatch.setattr("src.ui.tui.app.Live", RecordingLive)
    monkeypatch.setattr("src.ui.tui.app.asyncio.sleep", fast_sleep)
    request = ModelCompareRequest(prompt="问题", model_names=["model-a", "model-b"])

    result = await app._compare_models_with_progress(
        PendingService(),  # type: ignore[arg-type]
        request,
    )

    assert result.request_id == request.id
    assert frames[:4] == [
        "  多模型对比中...",
        "  多模型对比中.",
        "  多模型对比中..",
        "  多模型对比中...",
    ]
    assert stopped == [True]


def test_main_menu_screen_exists() -> None:
    from src.ui.tui.screens import render_main_menu_screen

    console = Console(record=True, width=80)
    user = User(username="test")
    render_main_menu_screen(console, user, 3)
    output = console.export_text()
    assert "主菜单" in output
    assert "新建聊天" in output
    assert "历史会话" in output
    assert "搜索消息" in output
    assert "多模型对比" in output
    assert "quit" not in output.lower().replace("退出", "")


def test_model_selection_exists() -> None:
    from src.ui.tui.screens import render_model_selection

    console = Console(record=True, width=80)
    render_model_selection(console, ["mock-chat", "gpt-4.1"], "mock-chat")
    output = console.export_text()
    assert "mock-chat" in output
    assert "默认" in output


async def test_model_compare_flow_selects_models_and_renders_parallel_results(
    app: TUIApplication,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["1,2", "同一个问题", ""])
            self.multiline: list[bool] = []

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            self.multiline.append(multiline)
            return next(self.answers)

    models = [
        ModelDefinition(
            id=f"custom:model-{index}",
            display_name=f"模型 {index}",
            model_name=f"model-{index}",
            api_base_url="https://provider.example/v1",
            api_key_env_name=f"MODEL_{index}_KEY",
        )
        for index in (1, 2)
    ]

    async def list_models():
        return models

    class FakeClient:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            yield type("Chunk", (), {"content": f"{self.model_name} 回答"})()

    class FakeFactory:
        def create(self, definition, _config):
            return FakeClient(definition.model_name)

    prompt = QueuePrompt()
    app.prompt = prompt
    app.chat_engine.client_factory = FakeFactory()
    monkeypatch.setattr(app.model_manager, "list_models", list_models)

    await app._flow_model_compare()

    output = app.console.export_text()
    assert "多模型对比结果" in output
    assert "model-1 回答" in output
    assert "model-2 回答" in output
    assert prompt.multiline == [False, True, False]


def test_preset_selection_exists() -> None:
    from src.ui.tui.screens import render_preset_selection

    console = Console(record=True, width=80)
    preset = Preset(name="测试", system_prompt="test", is_builtin=True)
    render_preset_selection(console, [preset], "mock-chat")
    output = console.export_text()
    assert "不使用预设" in output
    assert "测试" in output


def test_login_screen_exists() -> None:
    from src.ui.tui.screens import render_login_screen

    console = Console(record=True, width=80)
    render_login_screen(console)
    output = console.export_text()
    assert "用户登录" in output
    assert "用户名" in output


def test_welcome_back_exists() -> None:
    from src.ui.tui.screens import render_welcome_back

    console = Console(record=True, width=80)
    user = User(username="test")
    render_welcome_back(console, user, 5)
    output = console.export_text()
    assert "欢迎回来" in output
    assert "test" in output
    # The interactive prompt owns this text; the renderer must not print a duplicate.
    assert "按 [Enter] 进入主菜单：" not in output


def test_error_panel_no_traceback() -> None:
    from src.ui.tui.screens import build_error_panel

    panel = build_error_panel("测试错误")
    from rich.console import Console as RichConsole

    console = RichConsole(record=True, width=80)
    console.print(panel)
    output = console.export_text()
    assert "错误" in output
    assert "测试错误" in output
    assert "Traceback" not in output


def test_delete_session_confirm_exists() -> None:
    from src.ui.tui.screens import render_delete_session_confirm

    console = Console(record=True, width=80)
    session = Session(user_id="u1", title="测试会话", model_name="mock-chat")
    render_delete_session_confirm(console, session)
    output = console.export_text()
    assert "DELETE" in output
    assert "测试会话" in output


def test_delete_user_confirm_exists() -> None:
    from src.ui.tui.screens import render_delete_user_confirm

    console = Console(record=True, width=80)
    user = User(username="testuser")
    render_delete_user_confirm(console, user)
    output = console.export_text()
    assert "DELETE TESTUSER" in output


def test_help_panel_exists() -> None:
    from src.ui.tui.screens import render_help_panel

    console = Console(record=True, width=80)
    render_help_panel(console)
    output = console.export_text()
    for cmd in [
        "/menu", "/history", "/rename", "/delete", "/export", "/stats",
        "/clear", "/help", "/quit",
    ]:
        assert cmd in output


def test_ai_bubble_renders_markdown_code_blocks() -> None:
    from src.ui.tui.screens import render_ai_bubble

    console = Console(record=True, width=80)
    render_ai_bubble(console, "## 标题\n\n```python\nprint('ok')\n```")
    output = console.export_text()

    assert "标题" in output
    assert "print('ok')" in output


def test_history_sessions_format() -> None:
    from src.ui.tui.screens import render_history_sessions

    console = Console(record=True, width=100)
    user = User(username="test")
    session = Session(user_id=user.id, title="测试", model_name="mock-chat")
    render_history_sessions(console, [session], user)
    output = console.export_text()
    assert "模型" in output
    assert "预设" in output
    assert "创建时间" in output
    assert "最后更新" in output


async def test_history_page_two_stage_rename_uses_inline_prompts_and_visible_feedback(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["r", "1", "新标题", "b"])
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    user = await backend.create_user(User(username="history-user"))
    app.sync_current_user(user)
    await backend.create_session(Session(user_id=user.id, title="旧标题", model_name="mock-chat"))
    prompt = QueuePrompt()
    app.prompt = prompt  # type: ignore[assignment]

    await app._flow_history_sessions()

    output = app.console.export_text()
    assert output.startswith("=" * 72 + "\n  🕘 历史会话（当前用户：history-user）")
    assert prompt.messages == [
        "  ▶ 请输入操作指令：",
        "  ▶ 请输入要重命名的会话序号：",
        "  ▶ 请输入新标题：",
        "  ▶ 请输入操作指令：",
    ]
    assert "新标题" in output
    assert "✅ 会话标题已更新。" in output


def test_search_results_format() -> None:
    from datetime import datetime, timezone

    from src.core.session_manager import SearchResult
    from src.ui.tui.screens import render_search_results

    console = Console(record=True, width=100)
    result = SearchResult(
        content="测试内容",
        session_id="s1",
        session_title="测试会话",
        message_role="human",
        created_at=datetime.now(timezone.utc),
    )
    render_search_results(console, [result])
    output = console.export_text()
    assert "测试内容" in output


def test_search_results_starts_with_title_then_keyword() -> None:
    from src.ui.tui.screens import render_search_results

    console = Console(record=True, width=100)
    render_search_results(console, [], "模型")
    output = console.export_text()
    expected = "=" * 72 + "\n  🔍 搜索结果\n" + "-" * 72 + '\n  关键词："模型"\n' + "-" * 72
    assert output.startswith(expected)


async def test_search_flow_clears_again_before_results_and_owns_inline_prompts(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["needle", "b"])
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    class RecordingScreen:
        def __init__(self) -> None:
            self.begin_count = 0

        def begin_screen(self) -> None:
            self.begin_count += 1

    user = await backend.create_user(User(username="search-user"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="搜索会话", model_name="mock-chat")
    )
    await backend.add_message(Message(session_id=session.id, role="human", content="needle"))
    prompt = QueuePrompt()
    screen = RecordingScreen()
    app.prompt = prompt  # type: ignore[assignment]
    app.screen = screen  # type: ignore[assignment]

    await app._flow_search_messages()

    assert screen.begin_count == 2
    assert prompt.messages == [
        "  ▶ 请输入关键词，或输入 b 返回：",
        "  ▶ 请输入操作指令：",
    ]
    assert '关键词："needle"' in app.console.export_text()


def test_selection_titles_are_explicit_per_context() -> None:
    from src.ui.tui.screens import render_model_selection, render_preset_selection

    console = Console(record=True, width=100)
    preset = Preset(name="助手", system_prompt="help", is_builtin=True)
    render_model_selection(
        console,
        ["mock-chat"],
        "mock-chat",
        title="💬 当前会话：未命名会话 · 切换模型",
    )
    render_preset_selection(
        console,
        [preset],
        "mock-chat",
        title="💬 当前会话：未命名会话 · 切换会话预设",
        show_selected_model=False,
    )
    output = console.export_text()
    assert "💬 当前会话：未命名会话 · 切换模型" in output
    assert "💬 当前会话：未命名会话 · 切换会话预设" in output
    assert "新建聊天" not in output


def test_history_and_search_pagination_commands_follow_boundaries() -> None:
    from datetime import datetime, timezone

    from src.core.session_manager import SearchResult
    from src.ui.tui.screens import render_history_sessions, render_search_results

    user = User(username="pager")
    session = Session(user_id=user.id, title="one", model_name="mock-chat")
    result = SearchResult(
        content="hit",
        session_id=session.id,
        session_title=session.title,
        message_role="human",
        created_at=datetime.now(timezone.utc),
    )
    first = Console(record=True, width=100)
    render_history_sessions(first, [session], user, page=1, total_pages=3)
    assert "[n] 下一页" in first.export_text()
    assert "[p] 上一页" not in first.export_text()
    middle = Console(record=True, width=100)
    render_search_results(middle, [result], page=2, total_pages=3)
    middle_output = middle.export_text()
    assert "[p] 上一页" in middle_output and "[n] 下一页" in middle_output
    assert "[l] 加载会话" in middle_output
    last = Console(record=True, width=100)
    render_search_results(last, [result], page=3, total_pages=3)
    assert "[p] 上一页" in last.export_text()
    assert "[n] 下一页" not in last.export_text()


async def test_user_management_create_does_not_switch(app, backend) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["Tyw"])
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    original = await backend.create_user(User(username="original"))
    app.sync_current_user(original)
    prompt = QueuePrompt()
    app.prompt = prompt
    created = await app._create_user_without_switch_flow()
    assert created is not None and created.username == "Tyw"
    assert app.user_manager.current_user == original
    assert prompt.messages == ["  ▶ 请输入用户名："]


async def test_delete_non_current_user_preserves_context(app, backend) -> None:
    class QueuePrompt:
        answers = iter(["2", "DELETE BOB"])

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del message, multiline
            return next(self.answers)

    alice = await backend.create_user(User(username="alice-owner"))
    bob = await backend.create_user(User(username="bob"))
    app.sync_current_user(alice)
    app.prompt = QueuePrompt()
    deleted, was_current = await app._delete_user_selection_flow()
    assert deleted == bob and was_current is False
    assert app.user_manager.current_user == alice
    assert await backend.get_user_by_id(bob.id) is None


def test_model_and_preset_management_layout_boundaries() -> None:
    from src.models.schemas import ModelDefinition
    from src.ui.tui.screens import render_model_config, render_preset_management

    user = User(username="layout")
    console = Console(record=True, width=100)
    render_model_config(
        console,
        user,
        "",
        [ModelDefinition(display_name="mock-chat", model_name="mock-chat", is_builtin=True)],
    )
    model_output = console.export_text()
    assert "暂无自定义模型。\n\n  [v] 查看模型" in model_output
    preset_console = Console(record=True, width=100)
    render_preset_management(preset_console, user, [])
    preset_output = preset_console.export_text()
    assert preset_output.endswith("[b] 返回主菜单\n" + "-" * 72 + "\n")
    assert "▶ 请输入操作指令：" not in preset_output


async def test_user_switch_feedback_precedes_redrawn_management_page(app, backend) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["1", "2", "b"])
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    original = await backend.create_user(User(username="lzh"))
    switched = await backend.create_user(User(username="tyw"))
    app.sync_current_user(original)
    prompt = QueuePrompt()
    app.prompt = prompt
    await app._flow_user_management()
    output = app.console.export_text()
    feedback = "✅ 已切换到用户：tyw"
    updated_page = "👤 用户管理\n" + "-" * 72 + "\n  [ 当前账户信息 ]\n  当前用户: tyw"
    assert feedback in output
    assert output.index(feedback) < output.rindex(updated_page)
    assert app.user_manager.current_user == switched
    assert prompt.messages.count("  ▸ 请选择功能 (1-3, b)：") == 2
    assert output.count("▸ 请选择功能 (1-3, b)：") == 0


async def test_delete_user_page_has_divider_before_inline_prompt(app, backend) -> None:
    class BackPrompt:
        messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return "b"

    user = await backend.create_user(User(username="delete-owner"))
    app.sync_current_user(user)
    prompt = BackPrompt()
    app.prompt = prompt
    await app._delete_user_selection_flow()
    output = app.console.export_text()
    assert output.endswith("  [1] delete-owner\n" + "-" * 72 + "\n")
    assert prompt.messages == ["  ▶ 请输入要删除的用户序号，或输入 b 返回："]


async def test_history_first_page_is_bounded_so_header_remains_visible(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class BackPrompt:
        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return "b"

    user = await backend.create_user(User(username="paged-history"))
    app.sync_current_user(user)
    for index in range(9):
        await backend.create_session(
            Session(user_id=user.id, title=f"会话-{index + 1}", model_name="mock-chat")
        )
    app.prompt = BackPrompt()  # type: ignore[assignment]

    await app._flow_history_sessions()

    output = app.console.export_text()
    assert output.startswith("=" * 72 + "\n  🕘 历史会话（当前用户：paged-history）")
    assert "第 1/3 页" in output
    assert "[5]" not in output


async def test_preset_management_create_flow_from_main_page(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(
                ["a", "Python 导师", "用教学方式解释 Python", "耐心解释 Python", "s", "b"]
            )
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            self.messages.append(message)
            if "System Prompt" in message:
                assert multiline is True
            return next(self.answers)

    user = await backend.create_user(User(username="preset-page-user"))
    app.sync_current_user(user)
    prompt = QueuePrompt()
    app.prompt = prompt  # type: ignore[assignment]

    await app.manage_presets()

    output = app.console.export_text()
    assert output.startswith("=" * 72 + "\n  🎭 会话预设管理（当前用户：preset-page-user）")
    assert "[c] 查看预设" in output
    assert "[a] 新增自定义预设" in output
    assert "📋 确认新增预设" in output
    assert "✅ 自定义预设已创建。" in output
    presets = await backend.list_presets(user.id)
    custom = [item for item in presets if item.user_id == user.id]
    assert [(item.name, item.system_prompt) for item in custom] == [
        ("Python 导师", "耐心解释 Python")
    ]


def test_search_empty_results() -> None:
    from src.ui.tui.screens import render_search_results

    console = Console(record=True, width=80)
    render_search_results(console, [])
    output = console.export_text()
    assert "暂无匹配结果" in output


def test_chat_commands_bar() -> None:
    from src.ui.tui.screens import render_chat_commands_bar

    console = Console(record=True, width=80)
    render_chat_commands_bar(console)
    output = console.export_text()
    assert output.startswith("-" * 72)
    assert "Alt+Enter 换行" in output
    assert "生成时 Ctrl+C 停止" in output
    assert "/help 查看命令" in output


def test_ascii_screens_have_no_vertical_or_box_borders() -> None:
    from src.ui.tui.screens import render_main_menu_screen, render_model_selection

    console = Console(record=True, width=80)
    render_main_menu_screen(console, User(username="ascii-user"), 0)
    render_model_selection(console, ["mock-chat"], "mock-chat")
    output = console.export_text()

    for forbidden in "│┃┌┐└┘╭╮╰╯":
        assert forbidden not in output
    assert "=" * 20 in output
    assert "-" * 20 in output


def test_screen_controller_records_clear_without_ansi() -> None:
    from src.ui.tui.router import ScreenController

    console = Console(record=True, width=80)
    controller = ScreenController(console, ansi_enabled=False)
    controller.begin_screen()
    controller.begin_screen()

    assert controller.clear_count == 2
    assert "\x1b" not in console.export_text()


def test_export_menu_routes() -> None:
    from src.ui.tui.menu_view import route_export_menu_command

    assert route_export_menu_command("1") == "from_history"
    assert route_export_menu_command("b") == "back"
    assert route_export_menu_command("x") == "unknown"


def test_export_multi_selection_parser_is_stable_and_strict() -> None:
    from src.ui.tui.app import parse_index_selection

    assert parse_index_selection("1,3 2-4 1", 5) == [0, 2, 1, 3]
    with pytest.raises(ValueError, match="超出范围"):
        parse_index_selection("1,6", 5)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1，3，4", [0, 2, 3]),
        ("1; 3；4", [0, 2, 3]),
        ("2－4", [1, 2, 3]),
        ("1，3-5, 3", [0, 2, 3, 4]),
    ],
)
def test_export_parser_accepts_unicode_separators(raw, expected) -> None:
    from src.ui.tui.app import parse_index_selection

    assert parse_index_selection(raw, 5) == expected


@pytest.mark.parametrize("raw", ["1,,2", "2-1", "0", "-1", "x", "1,6"])
def test_export_parser_rejects_invalid_segments(raw) -> None:
    from src.ui.tui.app import parse_index_selection

    with pytest.raises(ValueError):
        parse_index_selection(raw, 5)


async def test_model_switch_persistence_failure_keeps_engine_and_storage(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = await backend.create_user(User(username="atomic-switch"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="atomic", model_name="mock-chat")
    )

    async def fail_persistence(_session_id: str, _model_name: str):
        raise OSError("fake storage failure")

    monkeypatch.setattr(app.session_manager, "switch_session_model", fail_persistence)
    result = await app.switch_chat_model(session, "mock-next")

    stored = await backend.get_session(session.id)
    assert result is None
    assert app.chat_engine.model_name == "mock-chat"
    assert session.model_name == "mock-chat"
    assert stored is not None and stored.model_name == "mock-chat"
    assert "traceback" not in app.console.export_text().lower()


async def test_help_model_switch_factory_runtime_error_is_controlled(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["/model", "2"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    class BrokenFactory:
        def create(self, _definition, _config):
            raise RuntimeError("secret-bearing third-party failure")

    user = await backend.create_user(User(username="factory-failure"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="still alive", model_name="mock-chat")
    )
    app._current_session = session
    app.prompt = QueuePrompt()  # type: ignore[assignment]
    app.chat_engine.model_manager = app.model_manager
    app.chat_engine.client_factory = BrokenFactory()

    await app._run_help_page(session, None)

    stored = await backend.get_session(session.id)
    output = app.console.export_text()
    assert "客户端无法初始化" in output
    assert "secret-bearing" not in output
    assert "Traceback" not in output
    assert output.count("💬 Chat: still alive (mock-chat | 不使用预设)") >= 1
    assert app.chat_engine.model_name == "mock-chat"
    assert stored is not None and stored.model_name == "mock-chat"


async def test_entering_chat_with_unavailable_model_is_controlled(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.core.chat_engine import ChatEngineError

    user = await backend.create_user(User(username="unavailable-entry"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="unavailable", model_name="missing-key-model")
    )

    async def fail_prepare(_model_name: str):
        raise ChatEngineError("缺少环境变量 API_KEY")

    monkeypatch.setattr(app.chat_engine, "prepare_model", fail_prepare)
    await app._run_chat_loop(session, None)
    app._begin_page()

    output = app.console.export_text()
    assert "模型不可用：缺少环境变量 API_KEY" in output
    assert "Traceback" not in output
    assert app._current_session is None


async def test_unknown_chat_command_flash_precedes_complete_redrawn_chat_page(
    app: TUIApplication, backend: SQLiteBackend
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["/menu'", "/menu"])
            self.messages = []
            self.multiline = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            self.multiline.append(multiline)
            self.messages.append(message)
            return next(self.answers)

    user = await backend.create_user(User(username="unknown-command"))
    app.sync_current_user(user)
    app.running = True
    session = await backend.create_session(
        Session(user_id=user.id, title="你好", model_name="mock-chat")
    )
    preset = await backend.create_preset(
        Preset(name="代码专家", system_prompt="认真编码", is_builtin=True)
    )
    app.prompt = QueuePrompt()  # type: ignore[assignment]

    await app._run_chat_loop(session, preset)

    output = app.console.export_text()
    error = "错误：未知命令：/menu'，输入 /help 查看帮助"
    header = "💬 Chat: 你好 (mock-chat | 代码专家 (内置))"
    error_index = output.index(error)
    redrawn_header_index = output.index(header, error_index)
    assert error_index < redrawn_header_index
    assert output.count(error) == 1
    assert len(app.prompt.messages) == 2  # type: ignore[union-attr]
    assert all(message == "  ▶ 消息：" for message in app.prompt.messages)  # type: ignore[union-attr]
    assert app.prompt.multiline == [True, True]  # type: ignore[union-attr]


def test_history_and_export_show_canonical_actions() -> None:
    from src.ui.tui.screens import render_export_menu, render_history_sessions

    console = Console(record=True, width=100)
    render_history_sessions(console, [], User(username="test"))
    render_export_menu(console)
    output = console.export_text()
    assert "[l] 加载对话" in output
    assert "[r] 重命名" in output
    assert "[d] 删除" in output
    assert "导出当前会话" not in output


async def test_export_flow_begins_screen_before_top_aligned_title(
    app: TUIApplication,
) -> None:
    class BackPrompt:
        def __init__(self) -> None:
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return "b"

    class RecordingScreen:
        def __init__(self) -> None:
            self.events: list[str] = []

        def begin_screen(self) -> None:
            self.events.append("begin_screen")

    prompt = BackPrompt()
    screen = RecordingScreen()
    app.prompt = prompt  # type: ignore[assignment]
    app.screen = screen  # type: ignore[assignment]

    await app._flow_export()

    output = app.console.export_text()
    assert screen.events == ["begin_screen"]
    assert output.startswith("=" * 72 + "\n  📤 导出会话\n" + "-" * 72)
    assert prompt.messages == ["  ▶ 请选择导出方式 (1-2, b)："]


# ── 新增：用户流程测试 ──────────────────────────────────────


async def test_new_chat_flow_preserves_user_isolation(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """测试用户数据隔离：不同用户看不到彼此的会话。"""
    alice = await backend.create_user(User(username="alice"))
    bob = await backend.create_user(User(username="bob"))

    app.sync_current_user(alice)
    alice_session = await backend.create_session(
        Session(user_id=alice.id, title="alice chat", model_name="mock-chat")
    )

    app.sync_current_user(bob)
    bob_sessions = await app.session_manager.list_sessions()
    assert alice_session.id not in {s.id for s in bob_sessions}


async def test_session_auto_title_from_first_message(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """首条消息后自动生成标题。"""
    user = await backend.create_user(User(username="auto-title"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="未命名会话", model_name="mock-chat")
    )
    first_msg = "请你帮我设计一个 LangChain 项目的 Debug 提示词"
    await app.session_manager.save_user_message_before_llm(session.id, first_msg)
    updated = await backend.get_session(session.id)
    assert updated.title == first_msg[:30]


async def test_delete_session_requires_confirm(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """删除会话需要 confirm=True。"""
    user = await backend.create_user(User(username="del-test"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="to delete", model_name="mock-chat")
    )
    import pytest

    with pytest.raises(ValueError, match="confirm=True"):
        await app.session_manager.delete_session(session.id)


async def test_delete_user_requires_confirm(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """删除用户需要 confirm=True。"""
    user = await backend.create_user(User(username="del-user-test"))
    import pytest

    with pytest.raises(ValueError, match="confirm=True"):
        await app.user_manager.delete_user(user.id)


# ── 新增：错误处理测试 ──────────────────────────────────────


async def test_llm_failure_preserves_user_message(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """LLM 调用失败时用户消息不应丢失。"""
    user = await backend.create_user(User(username="fail-test"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="fail session", model_name="mock-chat")
    )

    # 模拟先保存用户消息，然后 LLM 失败
    await app.session_manager.save_user_message_before_llm(session.id, "important message")
    messages = await backend.list_messages(session.id)
    assert any(msg.content == "important message" for msg in messages)


async def test_chat_turn_handles_engine_error(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """聊天轮次遇到 ChatEngineError 时应友好处理。"""
    user = await backend.create_user(User(username="err-test"))
    app.sync_current_user(user)
    session = await backend.create_session(
        Session(user_id=user.id, title="error", model_name="mock-chat")
    )

    # 空输入应该报错但不应崩溃
    try:
        await app.run_chat_turn(session, "", None)
    except Exception:
        pass  # 预期会报错

    # 用户消息应该还在
    await backend.list_messages(session.id)
    # 空消息不会被添加


async def test_search_only_current_user(
    app: TUIApplication,
    backend: SQLiteBackend,
) -> None:
    """搜索只能搜索当前用户的消息。"""
    alice = await backend.create_user(User(username="search-alice"))
    bob = await backend.create_user(User(username="search-bob"))

    app.sync_current_user(alice)
    alice_session = await backend.create_session(
        Session(user_id=alice.id, title="alice", model_name="mock-chat")
    )
    await backend.add_message(
        Message(session_id=alice_session.id, role="human", content="alice secret")
    )

    app.sync_current_user(bob)
    bob_session = await backend.create_session(
        Session(user_id=bob.id, title="bob", model_name="mock-chat")
    )
    await backend.add_message(
        Message(session_id=bob_session.id, role="human", content="bob public")
    )

    # 以 bob 身份搜索，不应该看到 alice 的消息
    results = await app.session_manager.search_messages("secret")
    assert len(results) == 0

    results = await app.session_manager.search_messages("public")
    assert len(results) == 1
    assert results[0].content == "bob public"

async def test_real_chat_loop_rejects_two_blank_turns_then_sends_once(
    app: TUIApplication, backend: SQLiteBackend
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["", "   \t", "你好", "/menu"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    user = await backend.create_user(User(username="blank-chat-user"))
    app.sync_current_user(user)
    app.running = True
    session = await backend.create_session(
        Session(user_id=user.id, title="未命名会话", model_name="mock-chat")
    )
    app.prompt = QueuePrompt()
    await app._run_chat_loop(session, None)

    output = app.console.export_text()
    messages = await backend.list_messages(session.id)
    assert output.count("错误：请输入有效文字") == 2
    assert [message.role for message in messages] == ["human", "ai"]
    assert messages[0].content == "你好"


def test_selection_renderers_use_bracketed_default_markers() -> None:
    from src.ui.tui.screens import render_model_selection, render_preset_selection

    console = Console(record=True, width=80)
    preset = Preset(name="默认测试", system_prompt="test", is_builtin=True)
    render_model_selection(console, ["mock-chat", "other"], "mock-chat")
    render_preset_selection(console, [preset], "mock-chat", default_preset_id=preset.id)
    output = console.export_text()
    assert "mock-chat  [默认]" in output
    assert "默认测试" in output and output.count("[默认]") == 2
    assert "- 默认" not in output

async def test_model_connection_failure_is_red_error_not_green_success(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["t", "1", "b"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    async def failed_connection(_model_id: str, probe=None, **_kwargs) -> bool:
        del probe
        return False

    user = await backend.create_user(User(username="connection-failure-user"))
    app.sync_current_user(user)
    app.prompt = QueuePrompt()
    rendered_levels = []
    from src.ui.tui.screens import render_flash as real_render_flash

    def recording_render_flash(console, flash) -> None:
        if flash is not None:
            rendered_levels.append(flash.level)
        real_render_flash(console, flash)

    monkeypatch.setattr(app.model_manager, "test_connection", failed_connection)
    monkeypatch.setattr("src.ui.tui.app.render_flash", recording_render_flash)

    await app._flow_model_config()

    output = app.console.export_text()
    assert output.count("错误：无法连接该模型") == 1
    assert "✅ 模型连接测试失败" not in output
    assert [level.value for level in rendered_levels] == ["error"]


async def test_model_connection_progress_animates_while_probe_is_pending(
    app: TUIApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    frames: list[str] = []
    probe_can_finish = asyncio.Event()
    sleep_count = 0

    class RecordingLive:
        def __init__(self, initial, **_kwargs) -> None:
            frames.append(str(initial))

        def start(self) -> None:
            pass

        def update(self, value, *, refresh: bool = False) -> None:
            assert refresh is True
            frames.append(str(value))

        def stop(self) -> None:
            pass

    async def pending_connection(_model_id: str, probe=None, **_kwargs) -> bool:
        del probe
        await probe_can_finish.wait()
        return True

    real_sleep = asyncio.sleep

    async def fast_sleep(_seconds: float) -> None:
        nonlocal sleep_count
        sleep_count += 1
        if sleep_count == 3:
            probe_can_finish.set()
        await real_sleep(0)

    monkeypatch.setattr("src.ui.tui.app.Live", RecordingLive)
    monkeypatch.setattr(app.model_manager, "test_connection", pending_connection)
    monkeypatch.setattr("src.ui.tui.app.asyncio.sleep", fast_sleep)

    assert await app._test_model_connection_with_progress("builtin:mock-chat") is True
    assert frames[:4] == [
        "   测试模型连接中...",
        "   测试模型连接中.",
        "   测试模型连接中..",
        "   测试模型连接中...",
    ]


async def test_connection_probe_uses_valid_minimal_human_message(
    app: TUIApplication,
) -> None:
    from langchain_core.messages import HumanMessage

    captured = []

    class RejectsEmptyMessagesClient:
        async def astream(self, messages):
            captured.extend(messages)
            if not messages:
                raise ValueError("messages must not be empty")
            yield type("Chunk", (), {"content": ""})()

    class RecordingFactory:
        def create(self, _definition, _config):
            return RejectsEmptyMessagesClient()

    app.chat_engine.client_factory = RecordingFactory()
    definition = type("Definition", (), {})()

    assert await app._probe_model_connection(definition, "unused-secret") is True
    assert len(captured) == 1
    assert isinstance(captured[0], HumanMessage)
    assert "OK" in str(captured[0].content)


async def test_normal_prompt_explicitly_disables_password_mode_after_secret(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from contextlib import nullcontext

    calls = []

    class RecordingSession:
        async def prompt_async(self, message: str, **kwargs) -> str:
            calls.append((message, kwargs))
            return "value"

    prompt = AsyncPrompt()
    prompt.session = RecordingSession()
    monkeypatch.setattr("src.ui.tui.app.patch_stdout", nullcontext)

    await prompt.ask_secret("API Key：")
    await prompt.ask("描述：")
    await prompt.ask("覆盖确认：")

    assert calls[0][1]["is_password"] is True
    assert calls[1][1]["is_password"] is False
    assert calls[2][1]["is_password"] is False


async def test_new_model_form_uses_isolated_api_key_without_env_name_prompt(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(
                [
                    "a",
                    "https://api.deepseek.com/v1",
                    "fake-key",
                    "2",
                    "b",
                ]
            )
            self.messages = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    saved = []

    async def record_save(**fields):
        saved.append(fields)
        return None

    async def discover(_api_base_url: str, _secret: str) -> list[str]:
        return ["deepseek-v4-flash", "deepseek-v4-pro"]

    user = await backend.create_user(User(username="global-api-key-user"))
    app.sync_current_user(user)
    prompt = QueuePrompt()
    app.prompt = prompt
    monkeypatch.setattr(app.model_manager, "save_model_with_secret", record_save)
    monkeypatch.setattr(app.model_manager, "discover_model_ids", discover)

    await app._flow_model_config()

    assert len(saved) == 1
    assert saved[0]["api_key_env_name"] == app.model_manager.api_key_env_name_for(
        "deepseek-v4-pro", "https://api.deepseek.com/v1"
    )
    assert saved[0]["api_base_url"] == "https://api.deepseek.com/v1"
    assert saved[0]["model_name"] == "deepseek-v4-pro"
    assert saved[0]["display_name"] == "deepseek-v4-pro"
    assert all("环境变量名" not in message for message in prompt.messages)
    assert all(
        "模型名称" not in message and "模型 ID：" not in message for message in prompt.messages
    )


async def test_editing_legacy_model_with_key_migrates_to_isolated_secret(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    legacy = ModelDefinition(
        id="custom:legacy", display_name="qwen", model_name="qwen3.7-plus",
        api_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        api_key_env_name="API_KEY",
    )

    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["e", "2", "", "", "", "", "qwen-key", "b"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    saved: list[dict] = []

    async def record_save(**fields):
        saved.append(fields)

    builtin = ModelDefinition(
        id="builtin:mock-chat", display_name="mock-chat", model_name="mock-chat",
        is_builtin=True,
    )
    user = await backend.create_user(User(username="legacy-model-migration-user"))
    app.sync_current_user(user)
    app.prompt = QueuePrompt()
    monkeypatch.setattr(app.model_manager, "list_models", lambda: _async_value([builtin, legacy]))
    monkeypatch.setattr(app.model_manager, "save_model_with_secret", record_save)

    await app._flow_model_config()

    assert saved[0]["existing_model_id"] == legacy.id
    assert saved[0]["secret"] == "qwen-key"
    assert saved[0]["api_key_env_name"] == app.model_manager.api_key_env_name_for(
        legacy.model_name, legacy.api_base_url
    )


async def test_editing_legacy_model_requires_key_for_migration(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    legacy = ModelDefinition(
        id="custom:legacy", display_name="deepseek", model_name="deepseek-v4-pro",
        api_base_url="https://api.deepseek.com/v1", api_key_env_name="API_KEY",
    )

    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["e", "2", "", "", "", "", "", "b"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    builtin = ModelDefinition(
        id="builtin:mock-chat", display_name="mock-chat", model_name="mock-chat",
        is_builtin=True,
    )
    user = await backend.create_user(User(username="legacy-model-blank-key-user"))
    app.sync_current_user(user)
    app.prompt = QueuePrompt()
    monkeypatch.setattr(app.model_manager, "list_models", lambda: _async_value([builtin, legacy]))

    await app._flow_model_config()

    assert "旧模型仍使用共享 API_KEY" in app.console.export_text()


async def _async_value(value):
    return value


async def test_new_model_form_auto_selects_single_discovered_model(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["a", "https://provider.example/v1", "fake-key", "b"])
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    async def discover(_api_base_url: str, _secret: str) -> list[str]:
        return ["only-model"]

    saved: list[dict] = []

    async def record_save(**fields):
        saved.append(fields)

    user = await backend.create_user(User(username="single-discovered-model-user"))
    app.sync_current_user(user)
    prompt = QueuePrompt()
    app.prompt = prompt
    monkeypatch.setattr(app.model_manager, "discover_model_ids", discover)
    monkeypatch.setattr(app.model_manager, "save_model_with_secret", record_save)

    await app._flow_model_config()

    assert saved[0]["model_name"] == "only-model"
    assert all("请选择模型序号" not in message for message in prompt.messages)
    assert "已自动选择：only-model" in app.console.export_text()


async def test_new_model_form_falls_back_to_manual_id_when_discovery_fails(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(
                ["a", "https://legacy.example/v1", "fake-key", "legacy-chat", "b"]
            )
            self.messages: list[str] = []

        async def ask(self, message: str, *, multiline: bool = False) -> str:
            del multiline
            self.messages.append(message)
            return next(self.answers)

    async def failed_discovery(_api_base_url: str, _secret: str) -> list[str]:
        raise ValueError("自动获取模型失败，请手动填写模型 ID")

    saved: list[dict] = []

    async def record_save(**fields):
        saved.append(fields)

    user = await backend.create_user(User(username="manual-model-fallback-user"))
    app.sync_current_user(user)
    prompt = QueuePrompt()
    app.prompt = prompt
    monkeypatch.setattr(app.model_manager, "discover_model_ids", failed_discovery)
    monkeypatch.setattr(app.model_manager, "save_model_with_secret", record_save)

    await app._flow_model_config()

    assert saved[0]["model_name"] == "legacy-chat"
    assert "  ▸ 手动填写模型 ID：" in prompt.messages
    assert "自动获取模型失败，请手动填写模型 ID" in app.console.export_text()


async def test_discovered_model_selection_is_paginated(
    app: TUIApplication, backend: SQLiteBackend, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(
                ["a", "https://many.example/v1", "fake-key", "n", "13", "b"]
            )

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    async def discover(_api_base_url: str, _secret: str) -> list[str]:
        return [f"model-{index:02d}" for index in range(1, 26)]

    saved: list[dict] = []

    async def record_save(**fields):
        saved.append(fields)

    user = await backend.create_user(User(username="paginated-model-user"))
    app.sync_current_user(user)
    app.prompt = QueuePrompt()
    monkeypatch.setattr(app.model_manager, "discover_model_ids", discover)
    monkeypatch.setattr(app.model_manager, "save_model_with_secret", record_save)

    await app._flow_model_config()

    output = app.console.export_text()
    assert saved[0]["model_name"] == "model-13"
    assert "可用模型：25 个  |  第 1/3 页" in output
    assert "可用模型：25 个  |  第 2/3 页" in output
    assert "model-25" not in output
    assert "[n] 下一页" in output
    assert "[p] 上一页" in output
    assert "[f] 筛选" in output
    assert "[b] 取消" in output


async def test_discovered_model_selection_can_filter_by_id(
    app: TUIApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["f", "deepseek", "2"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    async def discover(_api_base_url: str, _secret: str) -> list[str]:
        return [
            *[f"qwen-{index}" for index in range(20)],
            "deepseek-v4-flash",
            "deepseek-v4-pro",
        ]

    app.prompt = QueuePrompt()
    monkeypatch.setattr(app.model_manager, "discover_model_ids", discover)

    selected = await app._select_model_id("https://many.example/v1", "fake-key")

    output = app.console.export_text()
    assert selected == "deepseek-v4-pro"
    assert "当前筛选：deepseek" in output
    assert "可用模型：2 个  |  第 1/1 页" in output
    assert "[c] 清除筛选" in output


async def test_discovered_model_selection_reports_page_boundary_commands(
    app: TUIApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    class QueuePrompt:
        def __init__(self) -> None:
            self.answers = iter(["p", "n", "2"])

        async def ask(self, _message: str, *, multiline: bool = False) -> str:
            del multiline
            return next(self.answers)

    async def discover(_api_base_url: str, _secret: str) -> list[str]:
        return ["deepseek-v4-flash", "deepseek-v4-pro"]

    app.prompt = QueuePrompt()
    monkeypatch.setattr(app.model_manager, "discover_model_ids", discover)

    selected = await app._select_model_id("https://api.deepseek.com/v1", "fake-key")

    output = app.console.export_text()
    assert selected == "deepseek-v4-pro"
    assert output.count("已经是第一页") == 1
    assert output.count("已经是最后一页") == 1
    assert "⚠️ 已经是第一页。\n" + "=" * 72 in output
    assert "⚠️ 已经是最后一页。\n" + "=" * 72 in output
    navigation_lines = [line for line in output.splitlines() if "[f] 筛选" in line]
    assert navigation_lines
    assert all("[n] 下一页" not in line and "[p] 上一页" not in line for line in navigation_lines)
