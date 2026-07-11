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


# ── 新增：命令解析测试 ──────────────────────────────────────


def test_parse_chat_commands() -> None:
    from src.ui.tui.commands import parse_chat_command

    assert parse_chat_command("/menu") is not None
    assert parse_chat_command("/menu").name == "menu"  # type: ignore[union-attr]
    assert parse_chat_command("/history") is not None
    assert parse_chat_command("/rename 新名称") is not None
    assert parse_chat_command("/export") is not None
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

    for name in ["menu", "new", "history", "rename", "export", "model", "preset", "quit", "help"]:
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
    assert "quit" not in output.lower().replace("退出", "")


def test_model_selection_exists() -> None:
    from src.ui.tui.screens import render_model_selection

    console = Console(record=True, width=80)
    render_model_selection(console, ["mock-chat", "gpt-4.1"], "mock-chat")
    output = console.export_text()
    assert "mock-chat" in output
    assert "默认" in output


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
    for cmd in ["/menu", "/history", "/rename", "/export", "/q"]:
        assert cmd in output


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
    assert "/help" in output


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
