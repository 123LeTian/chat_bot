"""命令行 TUI 应用——完整终端应用体验。"""

from __future__ import annotations

import asyncio
import signal
import time
from collections.abc import AsyncIterable, AsyncIterator, Awaitable, Callable, Mapping
from contextlib import contextmanager, suppress
from typing import Any

from langchain_core.messages import HumanMessage
from prompt_toolkit import PromptSession
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.patch_stdout import patch_stdout
from rich.console import Console
from rich.live import Live
from rich.text import Text

from src.core import (
    ChatEngine,
    ChatEngineError,
    ModelCompareService,
    ModelManager,
    PresetManager,
    SessionManager,
    UserManager,
)
from src.core.chat_engine import ChatStreamEvent, answer_runtime_context_question
from src.interface.ui_protocol import UIProtocol
from src.models.schemas import (
    ModelCompareRequest,
    ModelCompareResult,
    Preset,
    Session,
    TokenStats,
    User,
)
from src.ui.tui.chat_view import render_chat_stream
from src.ui.tui.commands import parse_chat_command
from src.ui.tui.menu_view import (
    render_main_menu,
    route_export_menu_command,
    route_main_menu_command,
    route_user_menu_command,
)
from src.ui.tui.router import ScreenController
from src.ui.tui.screens import (
    FlashLevel,
    FlashMessage,
    build_error_panel,
    build_info_panel,
    build_success_panel,
    format_preset_name,
    render_ai_bubble,
    render_chat_commands_bar,
    render_chat_header,
    render_delete_session_confirm,
    render_delete_user_confirm,
    render_exit_screen,
    render_export_menu,
    render_flash,
    render_help_panel,
    render_history_sessions,
    render_login_screen,
    render_main_menu_screen,
    render_model_compare_prompt,
    render_model_compare_results,
    render_model_compare_selection,
    render_model_config,
    render_model_selection,
    render_preset_confirmation,
    render_preset_detail,
    render_preset_form,
    render_preset_management,
    render_preset_selection,
    render_rename_session_prompt,
    render_search_prompt,
    render_search_results,
    render_session_token_stats,
    render_system_settings,
    render_user_bubble,
    render_user_management,
    render_user_switch,
    render_welcome_back,
    render_welcome_banner,
)
from src.ui.tui.widgets import (
    build_presets_table,
    build_sessions_table,
    build_statistics_panel,
    build_users_table,
)

MODEL_DISCOVERY_PAGE_SIZE = 12


class AsyncPrompt:
    """prompt_toolkit 异步输入封装，核心交互路径只调用 prompt_async。"""

    def __init__(self) -> None:
        self.session: PromptSession[str] | None = None
        self.multiline_bindings = KeyBindings()

        @self.multiline_bindings.add("escape", "enter")
        def insert_multiline_newline(event: object) -> None:
            event.current_buffer.insert_text("\n")  # type: ignore[attr-defined]

        @self.multiline_bindings.add("enter", eager=True)
        def submit_multiline(event: object) -> None:
            event.current_buffer.validate_and_handle()  # type: ignore[attr-defined]

    async def ask(self, prompt: str, *, multiline: bool = False) -> str:
        if self.session is None:
            self.session = PromptSession()
        with patch_stdout():
            return await self.session.prompt_async(
                prompt,
                multiline=multiline,
                key_bindings=self.multiline_bindings if multiline else None,
                is_password=False,
            )

    async def ask_secret(self, prompt: str) -> str:
        if self.session is None:
            self.session = PromptSession()
        with patch_stdout():
            return await self.session.prompt_async(prompt, is_password=True)

    def erase_submitted_line(self, line_count: int = 1) -> None:
        """Erase submitted prompt rows without redrawing chat history."""
        if self.session is None:
            return
        output = self.session.app.output
        for _ in range(max(1, line_count)):
            output.cursor_up(1)
            output.cursor_backward(999)
            output.erase_end_of_line()
        output.flush()


class TUIApplication(UIProtocol):
    """串联业务 manager、ChatEngine 和 rich/prompt_toolkit 的 TUI。"""

    def __init__(
        self,
        user_manager: UserManager,
        preset_manager: PresetManager,
        session_manager: SessionManager,
        chat_engine: ChatEngine,
        *,
        console: Console | None = None,
        prompt: AsyncPrompt | None = None,
        config: Mapping[str, Any] | None = None,
        screen_controller: ScreenController | None = None,
        clock: Callable[[], float] = time.monotonic,
        sleeper: Callable[[float], Awaitable[None]] = asyncio.sleep,
        startup_min_seconds: float = 1.5,
        model_manager: ModelManager | None = None,
    ) -> None:
        self.user_manager = user_manager
        self.preset_manager = preset_manager
        self.session_manager = session_manager
        self.chat_engine = chat_engine
        self.console = console or Console()
        self.prompt = prompt
        self.config = config or {}
        self.screen = screen_controller or ScreenController(
            self.console, ansi_enabled=self.console.is_terminal
        )
        self.running = False
        self._current_session: Session | None = None
        self._current_preset: Preset | None = None
        self.clock = clock
        self.sleeper = sleeper
        self.startup_min_seconds = startup_min_seconds
        self.model_manager = model_manager or ModelManager(session_manager.storage, self.config)
        self._pending_flash: FlashMessage | None = None

    def _flash(self, level: FlashLevel, text: str) -> None:
        self._pending_flash = FlashMessage(level, text)

    def _begin_page(self) -> None:
        self.screen.begin_screen()
        render_flash(self.console, self._pending_flash)
        self._pending_flash = None

    # ── 主入口 ───────────────────────────────────────────────

    async def start(self) -> None:
        self.running = True
        try:
            await self.preset_manager.initialize_builtin_presets()
            await self._run_welcome_flow()
        except (KeyboardInterrupt, EOFError):
            self.console.print("\n已退出。", style="yellow")
        finally:
            current = self.user_manager.current_user
            self.screen.begin_screen()
            render_exit_screen(self.console, current.username if current else None)
            self.running = False

    async def _run_welcome_flow(self) -> None:
        """欢迎 → 登录/创建 → 主菜单循环。"""
        self.screen.begin_screen()
        app_config = self.config.get("app", {})
        storage_config = self.config.get("storage", {})
        environment = app_config.get("env", "dev") if isinstance(app_config, Mapping) else "dev"
        storage_type = (
            storage_config.get("type", "sqlite")
            if isinstance(storage_config, Mapping)
            else "sqlite"
        )
        render_welcome_banner(
            self.console,
            environment=str(environment),
            storage_type=str(storage_type),
        )
        started = self.clock()

        status = Live(
            Text(_startup_status_text(3)),
            console=self.console,
            transient=True,
            refresh_per_second=10,
        )
        status.start()

        async def animate_status() -> None:
            dots = 1
            while True:
                status.update(Text(_startup_status_text(dots)), refresh=True)
                dots = dots % 3 + 1
                await asyncio.sleep(0.4)

        animation = asyncio.create_task(animate_status())

        # The status banner must be visible before the real storage query.
        try:
            users = await self.user_manager.list_users()
            remaining = max(0.0, self.startup_min_seconds - (self.clock() - started))
            if remaining:
                await self.sleeper(remaining)
        except Exception as exc:
            animation.cancel()
            with suppress(asyncio.CancelledError):
                await animation
            status.stop()
            self.console.print(build_error_panel(f"用户状态检查失败：{exc}"))
            return
        finally:
            if not animation.done():
                animation.cancel()
                with suppress(asyncio.CancelledError):
                    await animation
            status.stop()
        current = self.user_manager.current_user
        if current is not None and any(user.id == current.id for user in users):
            self.sync_current_user(current)
            await self._show_welcome_back()
        elif users:
            restored = await self.user_manager.switch_user(users[0].username)
            self.sync_current_user(restored)
            await self._show_welcome_back()
        else:
            await self._run_login_flow()

        if self.user_manager.current_user is None:
            return  # 登录被取消

        # 主菜单循环
        await self._main_menu_loop()

    # ── 登录流程 ─────────────────────────────────────────────

    async def _show_welcome_back(self) -> None:
        user = self.user_manager.require_current_user()
        sessions = await self.session_manager.list_sessions()
        self.screen.begin_screen()
        render_welcome_back(
            self.console,
            user,
            len(sessions),
            last_login=user.updated_at,
        )
        await self.safe_prompt("  按 [Enter] 进入主菜单：")

    async def _run_login_flow(self, feedback: str | None = None) -> None:
        """登录 / 创建用户流程。"""
        self.screen.begin_screen()
        if feedback:
            self.console.print(build_success_panel(feedback))
        render_login_screen(self.console)
        username = (await self.prompt_once("  ▸ 请输入用户名：")).strip()

        if not username:
            self.console.print(build_error_panel("用户名不能为空。"))
            await self.safe_prompt("按 Enter 重试：")
            await self._run_login_flow()
            return

        # 检查是否存在非法字符
        if any(char.isspace() for char in username):
            self.console.print(build_error_panel("用户名不能包含空白字符，请重新输入。"))
            await self.safe_prompt("按 Enter 重试：")
            await self._run_login_flow()
            return

        # 尝试查找已有用户
        existing = await self.user_manager.storage.get_user_by_username(username)
        if existing is not None:
            user = await self.user_manager.switch_user(username)
            self.sync_current_user(user)
            self.console.print(build_success_panel(f"欢迎 {username} 回来"))
            await self.safe_prompt("按 Enter 继续：")
            return

        # 创建新用户
        try:
            user = await self.user_manager.create_user(username, switch=True)
            self.sync_current_user(user)
            self.console.print(build_success_panel(f"已创建用户 {username}，并完成登录"))
            await self.safe_prompt("按 Enter 继续：")
        except ValueError as exc:
            self.console.print(build_error_panel(str(exc)))
            await self.safe_prompt("按 Enter 重试：")
            await self._run_login_flow()

    # ── 主菜单循环 ───────────────────────────────────────────

    async def _main_menu_loop(self) -> None:
        while self.running and self.user_manager.current_user is not None:
            user = self.user_manager.require_current_user()
            sessions = await self.session_manager.list_sessions()
            self._begin_page()
            render_main_menu_screen(self.console, user, len(sessions))

            command = await self.prompt_once("  ▸ 请选择功能 (1-8, q)：")
            action = route_main_menu_command(command)

            if action == "unknown":
                self._flash(FlashLevel.ERROR, "错误：无效选项，请输入 1-8 或 q")
                continue

            await self._dispatch_main_menu(action)

    async def _dispatch_main_menu(self, action: str) -> None:
        """分发主菜单动作。"""
        if action == "new_chat":
            await self._flow_new_chat()
        elif action == "history":
            await self._flow_history_sessions()
        elif action == "search":
            await self._flow_search_messages()
        elif action == "model_config":
            await self._flow_model_config()
        elif action == "settings":
            await self.manage_presets()
        elif action == "export":
            await self._flow_export()
        elif action == "users":
            await self._flow_user_management()
        elif action == "model_compare":
            await self._flow_model_compare()
        elif action == "quit":
            self.running = False
        # unknown 已在调用方处理

    async def _flow_model_compare(self) -> None:
        models = await self.model_manager.list_models()
        if len(models) < 2:
            self._flash(FlashLevel.INFO, "至少配置两个模型后才能进行对比。")
            return

        while True:
            self._begin_page()
            render_model_compare_selection(self.console, models)
            raw = (await self.prompt_once("  ▸ 请选择模型：")).strip()
            if raw.lower() == "b":
                return
            try:
                indexes = parse_index_selection(raw, len(models))
            except ValueError as exc:
                self._flash(FlashLevel.ERROR, f"错误：{exc}")
                continue
            if len(indexes) < 2:
                self._flash(FlashLevel.ERROR, "错误：请至少选择两个不同模型。")
                continue
            selected = [models[index] for index in indexes]
            break

        selected_names = [model.model_name for model in selected]
        self._begin_page()
        render_model_compare_prompt(self.console, selected_names)
        prompt = (
            await self.prompt_once("  ▶ 对比问题：", multiline=True)
        ).strip()
        if not prompt:
            self._flash(FlashLevel.ERROR, "错误：对比问题不能为空。")
            return

        service = ModelCompareService(
            mock_mode=False,
            model_manager=self.model_manager,
            chat_config=self.chat_engine.config,
            client_factory=self.chat_engine.client_factory,
        )
        result = await self._compare_models_with_progress(
            service,
            ModelCompareRequest(prompt=prompt, model_names=selected_names),
        )
        self._begin_page()
        render_model_compare_results(self.console, result)
        await self.prompt_once("  按 [Enter] 返回主菜单：")

    async def _compare_models_with_progress(
        self,
        service: ModelCompareService,
        request: ModelCompareRequest,
    ) -> ModelCompareResult:
        status = Live(
            Text(_model_compare_status_text(3)),
            console=self.console,
            transient=True,
            refresh_per_second=10,
        )
        status.start()

        async def animate_status() -> None:
            dots = 1
            while True:
                status.update(Text(_model_compare_status_text(dots)), refresh=True)
                dots = dots % 3 + 1
                await asyncio.sleep(0.35)

        animation = asyncio.create_task(animate_status())
        try:
            return await service.compare_models(request)
        finally:
            animation.cancel()
            with suppress(asyncio.CancelledError):
                await animation
            status.stop()

    # ── 新建聊天流程 ─────────────────────────────────────────

    async def _flow_new_chat(self) -> None:
        """新建聊天：选择模型 → 选择预设 → 创建会话 → 进入聊天。"""
        user = self.user_manager.require_current_user()

        # 1. 选择模型
        user.default_model = await self.model_manager.get_user_default(user.id, user.default_model)
        model_name = await self._flow_select_model(user.default_model)
        if model_name is None:
            return  # 返回主菜单

        prepared = await self._prepare_model_for_chat(model_name)
        if prepared is None:
            return

        # 2. 选择预设
        preset = await self._flow_select_preset(model_name)
        if preset is ...:
            return  # 返回主菜单（sentinel）

        # 3. 创建会话
        title = "未命名会话"
        session = await self.session_manager.create_session(
            title=title,
            model_name=model_name,
            preset_id=preset.id if preset is not None else None,
        )
        self._current_session = session
        self._current_preset = preset
        self.chat_engine.commit_prepared_model(*prepared)

        # 4. 进入聊天
        await self._run_chat_loop(session, preset)

    async def _flow_select_model(
        self, default_model: str, *, title: str | None = None
    ) -> str | None:
        """选择模型，返回模型名或 None（返回）。"""
        models = [item.model_name for item in await self.model_manager.list_models()]
        if default_model not in models:
            default_model = "mock-chat"

        while True:
            self._begin_page()
            render_model_selection(self.console, models, default_model, title=title)
            choice = (
                await self.prompt_once("  ▸ 请选择模型（Enter 选择默认，或输入 b 返回）：")
            ).strip()

            if choice.lower() == "b":
                return None

            if choice == "":
                return default_model

            if choice.isdigit():
                index = int(choice) - 1
                if 0 <= index < len(models):
                    return models[index]

            # 精确匹配
            if choice in models:
                return choice

            self._flash(FlashLevel.ERROR, f"错误：无效选择：{choice}")

    async def _flow_select_preset(
        self, model_name: str, *, title: str | None = None
    ) -> Preset | None | object:
        """选择预设。返回 Preset、None（不使用预设）或 sentinel ...（返回）。"""
        presets = await self.preset_manager.list_presets(include_none=False)
        default_preset = await self.preset_manager.get_user_default()

        while True:
            self._begin_page()
            render_preset_selection(
                self.console,
                presets,
                model_name,
                title=title,
                show_selected_model=title is None,
                default_preset_id=default_preset.id if default_preset else None,
            )
            choice = (
                await self.prompt_once("  ▸ 请选择预设（Enter 选择默认，或输入 b 返回）：")
            ).strip()

            if choice.lower() == "b":
                return ...

            if choice == "0":
                return None

            if choice == "":
                return default_preset

            if choice.isdigit():
                index = int(choice) - 1
                if 0 <= index < len(presets):
                    return presets[index]

            self._flash(FlashLevel.ERROR, f"错误：无效选择：{choice}")

    # ── 聊天循环 ─────────────────────────────────────────────

    async def _run_chat_loop(self, session: Session, preset: Preset | None) -> str | None:
        """聊天主循环。"""
        user = self.user_manager.require_current_user()
        self._current_session = session
        self._current_preset = preset

        # Existing conversations restore a bounded recent context once.
        messages = await self.session_manager.list_messages(session.id)
        if not messages:
            self._flash(FlashLevel.SUCCESS, f"已创建会话：{session.title}")
        if not self.chat_engine.is_model_ready(session.model_name):
            prepared = await self._prepare_model_for_chat(session.model_name)
            if prepared is None:
                self._current_session = None
                return
            self.chat_engine.commit_prepared_model(*prepared)
        self._begin_page()
        render_chat_header(self.console, session, user, preset)
        if messages:
            for msg in messages[-10:]:
                if msg.role == "human":
                    render_user_bubble(self.console, msg.content)
                elif msg.role == "ai":
                    render_ai_bubble(self.console, msg.content)

        while self.running:
            render_chat_commands_bar(self.console)
            try:
                user_input = await self.prompt_once(
                    "  ▶ 消息：",
                    multiline=True,
                )
            except (KeyboardInterrupt, EOFError):
                self.console.print("\n已退出聊天。", style="yellow")
                self._current_session = None
                return

            # prompt_toolkit has already echoed the submitted value. Remove its rows
            # before rendering the stable canonical [ You ] block.
            self._erase_submitted_chat_line(user_input)

            text = user_input.strip()
            if not text:
                self._flash(FlashLevel.ERROR, "错误：请输入有效文字")
                self._begin_page()
                render_chat_header(self.console, session, user, self._current_preset)
                continue

            # 命令处理
            cmd = parse_chat_command(text)
            if cmd is not None:
                result = await self._handle_chat_command(cmd, session, self._current_preset)
                if result == "exit_chat":
                    self._current_session = None
                    return "main_menu"
                if result == "exit_app":
                    self.running = False
                    self._current_session = None
                    return "exit_app"
                session = self._current_session or session
                continue

            # 正常对话轮次
            await self._process_chat_turn(session, text, self._current_preset)

    async def _handle_chat_command(
        self,
        cmd: object,
        session: Session,
        preset: Preset | None,
    ) -> str | None:
        """处理聊天命令。返回 'exit_chat'、'exit_app' 或 None。"""
        # cmd is ChatCommand
        name = cmd.name  # type: ignore[attr-defined]
        args = cmd.args  # type: ignore[attr-defined]

        if name == "menu":
            return "exit_chat"

        if name == "new":
            self._current_session = None
            await self._flow_new_chat()
            return "exit_chat"

        if name == "history":
            self._current_session = None
            await self._flow_history_sessions()
            return "exit_chat"

        if name == "rename":
            changed = await self._rename_current_session(session)
            return "chat_refreshed" if changed else None

        if name == "delete":
            return await self._delete_current_session(session, preset)

        if name == "export":
            await self._export_current_session(session)
            return "chat_refreshed"

        if name == "stats":
            await self._show_current_session_stats(session, preset)
            return "chat_refreshed"

        if name == "model":
            updated = await self._switch_model_in_chat(session, args)
            if updated is not None:
                self._refresh_chat_after_change(
                    f"已切换模型：{updated.model_name}，历史上下文保留。"
                )
                return "chat_refreshed"
            return None

        if name == "preset":
            preset = await self._flow_select_preset(
                session.model_name,
                title=f"💬 当前会话：{session.title} · 切换会话预设",
            )
            if preset is not ...:
                updated = await self.session_manager.update_session_preset(
                    session.id, preset.id if preset is not None else None
                )
                self._current_session = updated
                self._current_preset = preset
                label = format_preset_name(preset) if preset else "无预设"
                self._refresh_chat_after_change(f"已切换会话预设：{label}，历史上下文保留。")
                return "chat_refreshed"
            return None

        if name == "clear":
            self.console.clear()
            return None

        if name == "quit":
            return "exit_app"

        if name == "help":
            return await self._run_help_page(session, preset)

        self._redraw_chat_feedback(
            FlashLevel.ERROR,
            f"错误：未知命令：/{name}，输入 /help 查看帮助",
            session,
            preset,
        )
        return "chat_refreshed"

    async def _run_help_page(self, session: Session, preset: Preset | None) -> str | None:
        """Show help as an independent page and restore a stable chat view."""
        self.screen.begin_screen()
        render_help_panel(self.console)
        while True:
            value = (await self.prompt_once("  ▸ 请输入命令，或输入 b 返回：")).strip()
            if value.lower() == "b":
                break
            command = parse_chat_command(value)
            if command is None:
                self._flash(FlashLevel.ERROR, "错误：请输入帮助页中的命令，或输入 b 返回。")
                self._begin_page()
                render_help_panel(self.console)
                continue
            if command.name == "help":  # type: ignore[attr-defined]
                continue
            result = await self._handle_chat_command(command, session, preset)
            if result in {"exit_chat", "exit_app"}:
                return result
            if result == "chat_refreshed":
                return None
            break
        self.screen.begin_screen()
        render_chat_header(
            self.console,
            self._current_session or session,
            self.user_manager.require_current_user(),
            preset,
        )
        return None

    async def _rename_current_session(self, session: Session) -> bool:
        self.screen.begin_screen()
        render_rename_session_prompt(self.console, session)
        new_title = (await self.prompt_once("  ▶ 请输入新标题：")).strip()
        if not new_title:
            self.screen.begin_screen()
            render_chat_header(
                self.console,
                session,
                self.user_manager.require_current_user(),
                self._current_preset,
            )
            return False
        updated = await self.session_manager.rename_session(session.id, new_title)
        self._current_session = updated
        self._refresh_chat_after_change("会话标题已更新。")
        return True

    async def _export_current_session(self, session: Session) -> None:
        try:
            path = await self.session_manager.export_session_markdown(session.id)
            self._redraw_chat_feedback(
                FlashLevel.SUCCESS, f"导出成功，路径：{path}", session, self._current_preset
            )
        except Exception as exc:
            self._redraw_chat_feedback(
                FlashLevel.ERROR, f"错误：导出失败：{exc}", session, self._current_preset
            )

    async def _delete_current_session(
        self, session: Session, preset: Preset | None
    ) -> str | None:
        self.screen.begin_screen()
        render_delete_session_confirm(
            self.console,
            session,
            format_preset_name(preset) if preset is not None else "—",
        )
        confirm = (await self.prompt_once("  ▶ 输入大写 DELETE 确认，直接回车取消：")).strip()
        if confirm != "DELETE":
            self._redraw_chat_feedback(
                FlashLevel.INFO, "已取消删除。", session, preset
            )
            return "chat_refreshed"

        await self.session_manager.delete_session(session.id, confirm=True)
        self._current_session = None
        self._current_preset = None
        self._flash(FlashLevel.SUCCESS, "当前会话已删除。")
        return "exit_chat"

    async def _show_current_session_stats(
        self, session: Session, preset: Preset | None
    ) -> None:
        stats = await self.session_manager.get_session_token_stats(session.id)
        self.screen.begin_screen()
        render_chat_header(
            self.console,
            self._current_session or session,
            self.user_manager.require_current_user(),
            self._current_preset if self._current_session is not None else preset,
        )
        render_session_token_stats(self.console, stats)

    async def _switch_model_in_chat(self, session: Session, model_name: str) -> Session | None:
        if not model_name:
            user = self.user_manager.require_current_user()
            user.default_model = await self.model_manager.get_user_default(
                user.id, user.default_model
            )
            selected = await self._flow_select_model(
                user.default_model,
                title=f"💬 当前会话：{session.title} · 切换模型",
            )
            model_name = selected or ""
        if not model_name:
            self._redraw_chat_feedback(
                FlashLevel.ERROR, "错误：模型名称不能为空。", session, self._current_preset
            )
            return None
        return await self.switch_chat_model(session, model_name)

    def _refresh_chat_after_change(self, feedback: str) -> None:
        session = self._current_session
        if session is None:
            return
        self._flash(FlashLevel.SUCCESS, feedback)
        self._begin_page()
        render_chat_header(
            self.console,
            session,
            self.user_manager.require_current_user(),
            self._current_preset,
        )

    def _redraw_chat_feedback(
        self,
        level: FlashLevel,
        text: str,
        session: Session,
        preset: Preset | None,
    ) -> None:
        self._flash(level, text)
        self._begin_page()
        render_chat_header(
            self.console,
            self._current_session or session,
            self.user_manager.require_current_user(),
            self._current_preset if self._current_session is not None else preset,
        )

    async def _process_chat_turn(
        self,
        session: Session,
        user_input: str,
        preset: Preset | None,
    ) -> None:
        """处理一轮对话。"""
        render_user_bubble(self.console, user_input)

        try:
            await self.session_manager.save_user_message_before_llm(session.id, user_input)

            # 如果是首条消息，标题会由 SessionManager 自动生成
            session = await self.session_manager.get_session(session.id)
            self._current_session = session

            turn_model = session.model_name
            turn_preset = preset
            local_reply = answer_runtime_context_question(user_input, turn_model, turn_preset)
            stream = (
                _local_chat_response(session.id, turn_model, local_reply)
                if local_reply is not None
                else self.chat_engine.stream_chat(session.id, user_input, preset)
            )
            stop_event = asyncio.Event()
            with _capture_generation_interrupt(stop_event):
                result = await render_chat_stream(
                    self.console,
                    stream,
                    model_name=turn_model,
                    preset=turn_preset,
                    stop_event=stop_event,
                )
            if result.stopped and not result.content:
                return
            await self.session_manager.save_ai_message_after_stream(
                session.id,
                result.content,
                completion_tokens=_completion_tokens(result.token_stats),
            )
            total = await self.session_manager.update_session_tokens(
                session.id,
                prompt_tokens=_prompt_tokens(result.token_stats),
                completion_tokens=_completion_tokens(result.token_stats),
            )
            self.console.print(_format_turn_token_usage(result.token_stats, total), style="dim")
        except (ChatEngineError, ValueError) as exc:
            self._redraw_chat_feedback(
                FlashLevel.ERROR,
                f"错误：模型请求失败：{exc}。你的消息已保存，可以稍后重试。",
                session,
                preset,
            )

    # ── 历史会话 ─────────────────────────────────────────────

    async def _flow_history_sessions(self) -> str | None:
        """历史会话管理。"""
        page_size = 4
        page = 0
        sessions = await self.session_manager.list_sessions()

        # 建立 preset_id → name 映射
        presets_map: dict[str, str] = {}
        for session in sessions:
            if session.preset_id:
                preset = await self.preset_manager.storage.get_preset(session.preset_id)
                if preset:
                    presets_map[session.preset_id] = format_preset_name(preset)

        feedback: str | None = None
        while True:
            user = self.user_manager.require_current_user()
            sessions = await self.session_manager.list_sessions()
            total_pages = max(1, (len(sessions) + page_size - 1) // page_size)
            page = min(page, total_pages - 1)
            start = page * page_size
            visible_sessions = sessions[start : start + page_size]

            if feedback is not None:
                level = FlashLevel.WARNING if feedback.startswith("⚠️") else FlashLevel.SUCCESS
                self._flash(level, feedback.removeprefix("⚠️ "))
                feedback = None
            self._begin_page()
            render_history_sessions(
                self.console,
                visible_sessions,
                user,
                presets_map,
                start_index=start,
                page=page + 1,
                total_pages=total_pages,
            )
            choice = (await self.prompt_once("  ▶ 请输入操作指令：")).strip()

            if choice.lower() == "b":
                return
            if choice.lower() == "n":
                if page >= total_pages - 1:
                    feedback = "⚠️ 已经是最后一页。"
                else:
                    page += 1
                continue
            if choice.lower() == "p":
                if page <= 0:
                    feedback = "⚠️ 已经是第一页。"
                else:
                    page -= 1
                continue

            if choice.lower() in {"l", "r", "d"}:
                labels = {"l": "加载", "r": "重命名", "d": "删除"}
                index = (
                    await self.prompt_once(f"  ▶ 请输入要{labels[choice.lower()]}的会话序号：")
                ).strip()
                if choice.lower() == "l":
                    navigation = await self._load_session_by_index(sessions, index)
                    if navigation is not None:
                        return navigation
                elif choice.lower() == "r":
                    feedback = await self._rename_session_by_index(sessions, index)
                else:
                    feedback = await self._delete_session_by_index(sessions, index)
                continue

            # d <序号> 删除
            if choice.lower().startswith("d "):
                feedback = await self._delete_session_by_index(sessions, choice[2:].strip())
                continue

            # r <序号> 重命名
            if choice.lower().startswith("r "):
                feedback = await self._rename_session_by_index(sessions, choice[2:].strip())
                continue

            if choice.isdigit():
                self._flash(
                    FlashLevel.ERROR,
                    "错误：请先输入 l，再选择要加载的会话序号。",
                )
                continue

            self._flash(FlashLevel.ERROR, f"错误：无效操作：{choice}")

    async def _load_session_by_index(
        self, sessions: list[Session], choice: str
    ) -> str | None:
        if not choice.isdigit():
            self._flash(FlashLevel.ERROR, "错误：请输入有效序号。")
            return
        index = int(choice) - 1
        if 0 <= index < len(sessions):
            session = sessions[index]
            preset = await self.preset_manager.resolve_preset(session.preset_id)
            return await self._run_chat_loop(session, preset)
        else:
            self._flash(FlashLevel.ERROR, "错误：序号超出范围。")
        return None

    async def _delete_session_by_index(self, sessions: list[Session], choice: str) -> str | None:
        if not choice.isdigit():
            self._flash(FlashLevel.ERROR, "错误：请输入有效序号。")
            return None
        index = int(choice) - 1
        if not (0 <= index < len(sessions)):
            self._flash(FlashLevel.ERROR, "错误：序号超出范围。")
            return None

        session = sessions[index]
        preset_name = "—"
        if session.preset_id:
            preset = await self.preset_manager.storage.get_preset(session.preset_id)
            if preset:
                preset_name = format_preset_name(preset)

        render_delete_session_confirm(self.console, session, preset_name)
        confirm = (await self.prompt_once("  ▶ 输入大写 DELETE 确认，直接回车取消：")).strip()

        if confirm != "DELETE":
            self._flash(FlashLevel.INFO, "已取消删除。")
            return None

        try:
            await self.session_manager.delete_session(session.id, confirm=True)
            return "会话已删除。"
        except ValueError as exc:
            self._flash(FlashLevel.ERROR, f"错误：{exc}")
            return None

    async def _rename_session_by_index(self, sessions: list[Session], choice: str) -> str | None:
        if not choice.isdigit():
            self._flash(FlashLevel.ERROR, "错误：请输入有效序号。")
            return None
        index = int(choice) - 1
        if not (0 <= index < len(sessions)):
            self._flash(FlashLevel.ERROR, "错误：序号超出范围。")
            return None

        session = sessions[index]
        render_rename_session_prompt(self.console, session)
        new_title = (await self.prompt_once("  ▶ 请输入新标题：")).strip()
        if not new_title:
            self._flash(FlashLevel.INFO, "已取消重命名。")
            return None

        await self.session_manager.rename_session(session.id, new_title)
        return "会话标题已更新。"

    # ── 搜索消息 ─────────────────────────────────────────────

    async def _flow_search_messages(self) -> None:
        """搜索消息流程。"""
        self.screen.begin_screen()
        render_search_prompt(self.console, self.user_manager.require_current_user())
        keyword = (await self.prompt_once("  ▶ 请输入关键词，或输入 b 返回：")).strip()
        if not keyword or keyword.lower() == "b":
            return

        results = await self.session_manager.search_messages(keyword)
        page_size = 5
        page = 0
        feedback: str | None = None
        while True:
            total_pages = max(1, (len(results) + page_size - 1) // page_size)
            start = page * page_size
            visible_results = results[start : start + page_size]
            self.screen.begin_screen()
            if feedback:
                self.console.print(feedback)
                feedback = None
            render_search_results(
                self.console,
                visible_results,
                keyword,
                user=self.user_manager.require_current_user(),
                start_index=start,
                page=page + 1,
                total_pages=total_pages,
            )

            if not results:
                await self.safe_prompt("  ▶ 按 [Enter] 返回：")
                return

            choice = (await self.prompt_once("  ▶ 请输入操作指令：")).strip()
            if choice.lower() == "b":
                return
            if choice.lower() == "n":
                if page >= total_pages - 1:
                    feedback = "⚠️ 已经是最后一页。"
                else:
                    page += 1
                continue
            if choice.lower() == "p":
                if page <= 0:
                    feedback = "⚠️ 已经是第一页。"
                else:
                    page -= 1
                continue
            if choice.lower() == "l":
                raw = (await self.prompt_once("  ▶ 请输入要加载的会话序号：")).strip()
                index = int(raw) - 1 if raw.isdigit() else -1
                if 0 <= index < len(results):
                    result = results[index]
                    session = await self.session_manager.get_session(result.session_id)
                    preset = await self.preset_manager.resolve_preset(session.preset_id)
                    await self._run_chat_loop(session, preset)
                    return
                feedback = "❌ 错误：请输入搜索结果中的有效会话序号。"
                continue
            if choice.isdigit():
                feedback = "⚠️ 请先输入 l，再选择要加载的会话序号。"
                continue
            feedback = f"❌ 错误：无效操作：{choice}"

    # ── 模型配置 ─────────────────────────────────────────────

    async def _flow_model_config(self) -> None:
        """Persisted custom-model CRUD and per-user default management."""
        user = self.user_manager.require_current_user()
        feedback: str | None = None
        while True:
            models = await self.model_manager.list_models()
            user.default_model = await self.model_manager.get_user_default(
                user.id, user.default_model
            )
            if feedback:
                self._flash(FlashLevel.SUCCESS, feedback)
                feedback = None
            self._begin_page()
            render_model_config(self.console, user, "", models)
            choice = (await self.prompt_once("  ▸ 请选择功能：")).strip()
            if choice == "b":
                return
            try:
                if choice == "a":
                    api_base_url = (await self.prompt_once("  ▸ API Base URL（必填）：")).strip()
                    secret = (await self.prompt_secret("  ▸ API Key（必填，输入不回显）：")).strip()
                    model_name = await self._select_model_id(api_base_url, secret)
                    if model_name is None:
                        continue
                    env_name = self.model_manager.api_key_env_name_for(
                        model_name, api_base_url
                    )
                    display_name = model_name
                    description = ""
                    overwrite = False
                    try:
                        await self.model_manager.save_model_with_secret(
                            secret=secret,
                            overwrite=False,
                            display_name=display_name,
                            model_name=model_name,
                            api_base_url=api_base_url,
                            api_key_env_name=env_name,
                            description=description,
                        )
                    except ValueError as exc:
                        if "明确确认覆盖" not in str(exc):
                            raise
                        confirm = (
                            await self.prompt_once(
                                "  ▸ 变量已存在，输入大写 OVERWRITE 覆盖，其他输入取消："
                            )
                        ).strip()
                        if confirm != "OVERWRITE":
                            raise ValueError("已取消，模型和密钥均未更改") from None
                        overwrite = True
                    if overwrite:
                        await self.model_manager.save_model_with_secret(
                            secret=secret,
                            overwrite=True,
                            display_name=display_name,
                            model_name=model_name,
                            api_base_url=api_base_url,
                            api_key_env_name=env_name,
                            description=description,
                        )
                    feedback = "自定义模型已保存"
                    continue
                if choice in {"v", "e", "d", "s", "t"}:
                    raw = (await self.prompt_once("  ▸ 请输入模型序号：")).strip()
                    selected = select_by_index_or_id(models, raw)
                    if selected is None:
                        raise ValueError("模型序号无效")
                    if choice == "v":
                        model_type = "内置" if selected.is_builtin else "自定义"
                        self.screen.begin_screen()
                        self.console.print(
                            "\n".join(
                                [
                                    "=" * 72,
                                    f"  当前查看模型：{selected.display_name}",
                                    "-" * 72,
                                    f"名称：{selected.display_name}",
                                    f"模型：{selected.model_name}",
                                    f"API Base URL：{selected.api_base_url or '—'}",
                                    f"密钥环境变量：{selected.api_key_env_name or '—'}",
                                    f"类型：{model_type}",
                                    "-" * 72,
                                ]
                            )
                        )
                        await self.prompt_once("  按 [Enter] 返回：")
                    elif choice == "s":
                        await self.model_manager.set_user_default(user.id, selected.model_name)
                        user.default_model = selected.model_name
                        feedback = f"默认模型已更新为：{selected.model_name}"
                    elif choice == "t":
                        ok = await self._test_model_connection_with_progress(selected.id)
                        if ok:
                            feedback = "模型连接测试成功"
                        else:
                            self._flash(FlashLevel.ERROR, "错误：无法连接该模型")
                    elif choice == "d":
                        confirm = (await self.prompt_once("  ▸ 输入大写 DELETE 确认：")).strip()
                        if confirm == "DELETE":
                            await self.model_manager.delete_model(selected.id)
                            feedback = "自定义模型已删除；密钥环境变量仍保留。"
                    else:
                        if selected.is_builtin:
                            raise ValueError("系统内置模型为只读")
                        display = (
                            await self.prompt_once(f"  ▸ 显示名称 [{selected.display_name}]：")
                        ).strip()
                        description = (
                            await self.prompt_once(f"  ▸ 描述 [{selected.description}]：")
                        ).strip()
                        model_name = (
                            await self.prompt_once(f"  ▸ 模型名称 [{selected.model_name}]：")
                        ).strip()
                        api_base_url = (
                            await self.prompt_once(f"  ▸ API Base URL [{selected.api_base_url}]：")
                        ).strip()
                        secret = (
                            await self.prompt_secret(
                                "  ▸ 新 API Key（留空保留现有独立密钥，输入不回显）："
                            )
                        ).strip()
                        effective_model_name = model_name or selected.model_name
                        fields = {
                            "display_name": display or selected.display_name,
                            "model_name": effective_model_name,
                            "api_base_url": api_base_url or selected.api_base_url,
                            "description": description or selected.description,
                        }
                        if secret:
                            await self.model_manager.save_model_with_secret(
                                secret=secret,
                                overwrite=True,
                                existing_model_id=selected.id,
                                api_key_env_name=self.model_manager.api_key_env_name_for(
                                    effective_model_name, fields["api_base_url"]
                                ),
                                **fields,
                            )
                        else:
                            if selected.api_key_env_name == "API_KEY":
                                raise ValueError(
                                    "旧模型仍使用共享 API_KEY，请输入该模型的 API Key 完成迁移"
                                )
                            await self.model_manager.update_model(
                                selected.id,
                                api_key_env_name=selected.api_key_env_name,
                                **fields,
                            )
                        feedback = "自定义模型已更新"
                    continue
                self._flash(FlashLevel.ERROR, "错误：无效选项。")
            except ValueError as exc:
                self._flash(FlashLevel.ERROR, f"错误：{exc}")

    async def _select_model_id(self, api_base_url: str, secret: str) -> str | None:
        try:
            model_ids = await self.model_manager.discover_model_ids(api_base_url, secret)
        except ValueError as exc:
            if "自动获取模型失败" not in str(exc):
                raise
            self.console.print("  ⚠️ 自动获取模型失败，请手动填写模型 ID。", style="yellow")
            return (await self.prompt_once("  ▸ 手动填写模型 ID：")).strip()

        if len(model_ids) == 1:
            self.console.print(f"  已自动选择：{model_ids[0]}", style="green")
            return model_ids[0]

        filtered_ids = model_ids
        filter_text = ""
        page = 0
        page_feedback = ""
        while True:
            total_pages = max(
                1,
                (len(filtered_ids) + MODEL_DISCOVERY_PAGE_SIZE - 1)
                // MODEL_DISCOVERY_PAGE_SIZE,
            )
            page = min(page, total_pages - 1)
            start = page * MODEL_DISCOVERY_PAGE_SIZE
            visible_ids = filtered_ids[start : start + MODEL_DISCOVERY_PAGE_SIZE]

            self.screen.begin_screen()
            lines = []
            if page_feedback:
                lines.append(f"  ⚠️ {page_feedback}")
                page_feedback = ""
            lines.extend([
                "=" * 72,
                "  🔎 选择 API 模型",
                "-" * 72,
                f"  API 地址：{api_base_url}",
                "  API Key：••••••••",
                f"  可用模型：{len(filtered_ids)} 个  |  第 {page + 1}/{total_pages} 页",
            ])
            if filter_text:
                lines.append(f"  当前筛选：{filter_text}")
            lines.extend(["-" * 72])
            if visible_ids:
                lines.extend(
                    f"  [{index}] {model_id}"
                    for index, model_id in enumerate(visible_ids, start=start + 1)
                )
            else:
                lines.append("  未找到匹配的模型。")
            navigation = []
            if page < total_pages - 1:
                navigation.append("[n] 下一页")
            if page > 0:
                navigation.append("[p] 上一页")
            navigation.append("[f] 筛选")
            if filter_text:
                navigation.append("[c] 清除筛选")
            navigation.append("[b] 取消")
            lines.extend(["-" * 72, "  " + "  ".join(navigation), "=" * 72])
            self.console.print("\n".join(lines), markup=False)

            raw = (await self.prompt_once("  ▸ 请选择模型序号或操作：")).strip()
            command = raw.lower()
            if command == "b":
                return None
            if command == "n":
                if page < total_pages - 1:
                    page += 1
                else:
                    page_feedback = "已经是最后一页。"
                continue
            if command == "p":
                if page > 0:
                    page -= 1
                else:
                    page_feedback = "已经是第一页。"
                continue
            if command == "f":
                filter_text = (await self.prompt_once("  ▸ 请输入模型 ID 关键词：")).strip()
                folded = filter_text.casefold()
                filtered_ids = [item for item in model_ids if folded in item.casefold()]
                page = 0
                continue
            if command == "c" and filter_text:
                filter_text = ""
                filtered_ids = model_ids
                page = 0
                continue
            if raw.isdigit():
                selected_index = int(raw) - 1
                if start <= selected_index < start + len(visible_ids):
                    return filtered_ids[selected_index]
            self.console.print("  ⚠️ 请输入当前页中的模型序号或有效操作。", style="yellow")

    async def _test_model_connection_with_progress(self, model_id: str) -> bool:
        status = Live(
            Text(_model_connection_status_text(3)),
            console=self.console,
            transient=True,
            refresh_per_second=10,
        )
        status.start()

        async def animate_status() -> None:
            dots = 1
            while True:
                status.update(Text(_model_connection_status_text(dots)), refresh=True)
                dots = dots % 3 + 1
                await asyncio.sleep(0.35)

        animation = asyncio.create_task(animate_status())
        try:
            return await self.model_manager.test_connection(
                model_id,
                probe=self._probe_model_connection,
                raise_on_error=True,
            )
        finally:
            animation.cancel()
            with suppress(asyncio.CancelledError):
                await animation
            status.stop()

    async def _probe_model_connection(self, definition: Any, secret: str | None) -> bool:
        del secret
        model = self.chat_engine.client_factory.create(definition, self.chat_engine.config)
        probe_messages = [HumanMessage(content="连接测试：请仅回复 OK。")]
        if hasattr(model, "astream"):
            received = False
            async for chunk in model.astream(probe_messages):
                content = getattr(chunk, "content", chunk)
                if not isinstance(content, (str, list)):
                    return False
                received = True
            return received
        if hasattr(model, "ainvoke"):
            response = await model.ainvoke(probe_messages)
            return isinstance(getattr(response, "content", response), (str, list))
        return False

    async def _change_default_model(self, user: User) -> None:
        models = available_models(self.config, user.default_model)
        self.console.print("可用模型：" + "，".join(models))
        choice = (await self.safe_prompt(f"新默认模型 [{user.default_model}]：")).strip()
        if choice:
            user.default_model = choice
            self.console.print(build_success_panel(f"默认模型已更新为：{choice}"))

    async def _change_default_preset(self, user: User) -> None:
        presets = await self.preset_manager.list_presets(include_none=True)
        self.console.print(build_presets_table(presets))
        choice = (await self.safe_prompt("选择新的默认预设序号：")).strip()
        if choice == "0":
            self.console.print(build_success_panel("默认预设已清除。"))
            return
        selected = select_by_index_or_id(presets, choice)
        if selected:
            self.console.print(build_success_panel(f"默认预设已更新为：{selected.name}"))

    async def _show_available_models(self) -> None:
        user = self.user_manager.require_current_user()
        models = available_models(self.config, user.default_model)
        self.console.print("=" * 72)
        self.console.print("  📋 可用模型")
        self.console.print("-" * 72)
        self.console.print("  " + "，".join(models))
        await self.safe_prompt("按 Enter 返回：")

    async def _show_available_presets(self) -> None:
        presets = await self.preset_manager.list_presets(include_none=True)
        self.console.print(build_presets_table(presets))
        await self.safe_prompt("按 Enter 返回：")

    # ── 系统设置 ─────────────────────────────────────────────

    async def _flow_system_settings(self) -> None:
        """系统设置流程（当前为展示版）。"""
        while True:
            render_system_settings(self.console)
            choice = (await self.safe_prompt("系统设置：")).strip()
            if choice == "b":
                return
            self.console.print(
                build_info_panel("此设置项在当前版本为展示模式，功能预留中。", "提示")
            )

    # ── 导出会话 ─────────────────────────────────────────────

    async def _flow_export(self) -> None:
        """导出会话流程。"""
        while True:
            self._begin_page()
            render_export_menu(self.console, self.user_manager.current_user)
            choice = route_export_menu_command(
                await self.prompt_once("  ▶ 请选择导出方式 (1-2, b)：")
            )

            if choice == "back":
                return
            if choice == "from_history":
                await self._export_from_history()
            elif choice == "all":
                await self._export_all()
            else:
                self._flash(FlashLevel.ERROR, "错误：无效选项。")

    async def _export_current(self) -> None:
        if self._current_session is None:
            self._flash(FlashLevel.INFO, "当前没有活跃会话，请先创建或加载会话。")
            return
        try:
            path = await self.session_manager.export_session_markdown(self._current_session.id)
            self._flash(FlashLevel.SUCCESS, f"导出成功，路径：{path}")
        except Exception as exc:
            self._flash(FlashLevel.ERROR, f"错误：导出失败：{exc}")

    async def _export_from_history(self) -> None:
        sessions = await self.session_manager.list_sessions()
        if not sessions:
            self._flash(FlashLevel.INFO, "暂无可导出的会话。")
            return
        user = self.user_manager.require_current_user()
        self.console.print("=" * 72)
        self.console.print(f"  会话列表（当前用户：{user.username}）")
        self.console.print("-" * 72)
        for index, session in enumerate(sessions, 1):
            self.console.print(f"  [{index}] {session.title}")
            self.console.print(f"      模型: {session.model_name}")
            self.console.print(
                f"      创建: {session.created_at:%m-%d %H:%M} · "
                f"更新: {session.updated_at:%m-%d %H:%M}"
            )
        raw = await self.prompt_once("  ▸ 输入一个或多个会话序号（如 1,3,5 或 2-4），或 b 返回：")
        if raw.strip().lower() == "b":
            return
        try:
            indexes = parse_index_selection(raw, len(sessions))
        except ValueError as exc:
            self._flash(FlashLevel.ERROR, f"错误：{exc}")
            return
        paths = []
        failed = 0
        for index in indexes:
            try:
                paths.append(await self.session_manager.export_session_markdown(sessions[index].id))
            except Exception:
                failed += 1
        if failed:
            self._flash(
                FlashLevel.ERROR,
                f"错误：已导出 {len(paths)} 个会话，{failed} 个会话导出失败。",
            )
        else:
            self._flash(FlashLevel.SUCCESS, f"已导出 {len(paths)} 个会话。")

    async def _export_all(self) -> None:
        sessions = await self.session_manager.list_sessions()
        if not sessions:
            self._flash(FlashLevel.INFO, "暂无可导出的会话。")
            return

        exported = 0
        failed = 0
        for session in sessions:
            try:
                await self.session_manager.export_session_markdown(session.id)
                exported += 1
            except Exception:
                failed += 1

        if failed:
            self._flash(
                FlashLevel.ERROR,
                f"错误：已导出 {exported}/{len(sessions)} 个会话，{failed} 个失败。",
            )
        else:
            self._flash(FlashLevel.SUCCESS, f"已导出 {exported}/{len(sessions)} 个会话")

    # ── 用户管理 ─────────────────────────────────────────────

    async def _flow_user_management(self) -> None:
        """用户管理流程。"""
        feedback: str | None = None
        while True:
            user = self.user_manager.require_current_user()
            sessions = await self.session_manager.list_sessions()

            if feedback:
                self._flash(FlashLevel.SUCCESS, feedback)
                feedback = None
            self._begin_page()
            render_user_management(self.console, user, len(sessions))
            choice = route_user_menu_command(await self.prompt_once("  ▸ 请选择功能 (1-3, b)："))

            if choice == "back":
                return
            if choice == "choose":
                switched = await self._switch_user_flow()
                if switched:
                    feedback = f"已切换到用户：{switched.username}"
            elif choice == "create":
                created = await self._create_user_without_switch_flow()
                if created:
                    feedback = f"已创建用户：{created.username}"
            elif choice == "delete":
                deleted, was_current = await self._delete_user_selection_flow()
                if deleted and was_current:
                    await self._run_login_flow(f"{deleted.username}用户已删除。")
                    return
                if deleted:
                    feedback = f"{deleted.username}用户已删除。"
            else:
                self._flash(FlashLevel.ERROR, "错误：无效选项。")

    async def _switch_user_flow(self) -> User | None:
        users = await self.user_manager.list_users()
        if not users:
            self._flash(FlashLevel.INFO, "没有其他用户。")
            return None

        self.screen.begin_screen()
        render_user_switch(self.console, users)
        choice = (await self.prompt_once("  ▸ 输入序号切换，或输入 b 返回：")).strip()

        if choice.lower() == "b":
            return None

        user = select_by_index_or_id(users, choice, id_attr="username")
        if user is None:
            self._flash(FlashLevel.ERROR, "错误：没有找到对应用户。")
            return None

        selected = await self.user_manager.switch_user(user.username)
        self.sync_current_user(selected)
        return selected

    async def _create_user_without_switch_flow(self) -> User | None:
        self.screen.begin_screen()
        self.console.print("=" * 72)
        self.console.print("  👤 创建新用户")
        self.console.print("-" * 72)
        username = (await self.prompt_once("  ▶ 请输入用户名：")).strip()
        if not username:
            self._flash(FlashLevel.ERROR, "错误：用户名不能为空。")
            return None
        return await self.user_manager.create_user(username, switch=False)

    async def _delete_user_selection_flow(self) -> tuple[User | None, bool]:
        users = await self.user_manager.list_users()
        self.screen.begin_screen()
        self.console.print("=" * 72)
        self.console.print("  🗑️ 删除用户")
        self.console.print("-" * 72)
        for index, user in enumerate(users, 1):
            self.console.print(f"  [{index}] {user.username}")
        self.console.print("-" * 72)
        raw = (await self.prompt_once("  ▶ 请输入要删除的用户序号，或输入 b 返回：")).strip()
        if raw.lower() == "b":
            return None, False
        selected = select_by_index_or_id(users, raw, id_attr="username")
        if selected is None:
            self._flash(FlashLevel.ERROR, "错误：没有找到对应用户。")
            return None, False
        self.console.print("  ⚠️ 此操作将永久删除该用户及其全部数据，且无法恢复。")
        expected = f"DELETE {selected.username.upper()}"
        confirm = (await self.prompt_once(f"  ▶ 输入 {expected} 确认：")).strip()
        if confirm != expected:
            self._flash(FlashLevel.INFO, "已取消删除。")
            return None, False
        current = self.user_manager.current_user
        was_current = current is not None and current.id == selected.id
        await self.user_manager.delete_user(selected.id, confirm=True)
        if was_current:
            self.sync_current_user(None)
        return selected, was_current

    async def _delete_current_user_flow(self) -> None:
        user = self.user_manager.require_current_user()
        render_delete_user_confirm(self.console, user)
        confirm = (await self.safe_prompt("确认：")).strip()

        expected = f"DELETE {user.username.upper()}"
        if confirm != expected:
            self.console.print(build_info_panel("已取消删除。"))
            return

        try:
            await self.user_manager.delete_user(user.id, confirm=True)
            self.sync_current_user(None)
            self.console.print(build_success_panel("用户已删除。"))
            await self._run_login_flow()
        except ValueError as exc:
            self.console.print(build_error_panel(str(exc)))

    # ── 兼容旧接口（保持测试通过）─────────────────────────────

    async def show_main_menu(self) -> str:
        """兼容旧接口——供测试调用。"""
        render_main_menu(self.console, self.user_manager.current_user)
        return await self.safe_prompt("请选择：")

    async def handle_main_menu(self, command: str) -> str:
        """兼容旧接口——供测试调用。"""
        action = route_main_menu_command(command)
        if action == "new_chat":
            await self.create_chat_session()
        elif action == "history":
            session = await self.choose_session()
            if session is not None:
                await self.show_chat(session)
        elif action == "users":
            await self.manage_users()
        elif action == "presets":
            await self.manage_presets()
        elif action == "search":
            await self.search_messages()
        elif action == "export":
            await self.export_session()
        elif action == "model_compare":
            await self._flow_model_compare()
        elif action == "settings":
            await self.show_settings()
        elif action == "model_config":
            await self._flow_model_config()
        elif action == "quit":
            self.running = False
        else:
            await self.show_error("未知命令，请重新选择。")
        return action

    async def show_chat(self, session: Session) -> None:
        """兼容旧接口。"""
        preset = await self.preset_manager.resolve_preset(session.preset_id)
        await self._run_chat_loop(session, preset)

    async def choose_user(self) -> User | None:
        users = await self.user_manager.list_users()
        if users:
            self.console.print(build_users_table(users))
        choice = await self.safe_prompt("输入序号切换用户，或输入 n 新建：")
        if choice.strip().lower() == "n":
            return await self.create_user_flow()
        user = select_by_index_or_id(users, choice, id_attr="username")
        if user is None:
            await self.show_error("没有找到对应用户。")
            return None
        selected = await self.user_manager.switch_user(user.username)
        self.sync_current_user(selected)
        self.console.print(f"已切换到用户：{selected.username}", style="green")
        return selected

    async def choose_session(self) -> Session | None:
        sessions = await self.session_manager.list_sessions()
        if not sessions:
            self.console.print("暂无历史会话。", style="yellow")
            return None
        self.console.print(build_sessions_table(sessions))
        choice = await self.safe_prompt("输入序号或会话 ID：")
        session = select_by_index_or_id(sessions, choice)
        if session is None:
            await self.show_error("没有找到对应会话。")
        return session

    async def choose_preset(self) -> Preset | None:
        presets = await self.preset_manager.list_presets(include_none=True)
        self.console.print(build_presets_table(presets))
        choice = await self.safe_prompt("输入预设序号：")
        selected = select_by_index_or_id(presets, choice)
        from src.ui.tui.widgets import format_preset_label

        self.console.print(f"已选择：{format_preset_label(selected)}", style="green")
        return selected

    async def render_stream(self, events: AsyncIterable[ChatStreamEvent]) -> str:
        result = await render_chat_stream(self.console, events)
        return result.content

    async def show_error(self, message: str) -> None:
        self.console.print(f"错误：{message}", style="bold red")

    async def ensure_current_user(self) -> User:
        users = await self.user_manager.list_users()
        if self.user_manager.current_user is not None:
            user = self.user_manager.current_user
        elif users:
            user = await self.user_manager.switch_user(users[0].username)
        else:
            self.console.print("首次启动，请创建用户。", style="cyan")
            user = await self.create_user_flow()
            if user is None:
                raise EOFError("未创建用户，退出 TUI")
        self.sync_current_user(user)
        return user

    async def create_user_flow(self) -> User | None:
        username = (await self.safe_prompt("用户名：")).strip()
        if not username:
            await self.show_error("用户名不能为空。")
            return None
        model_name = (await self.safe_prompt("默认模型 [mock-chat]：")).strip() or "mock-chat"
        user = await self.user_manager.create_user(username, default_model=model_name, switch=True)
        self.sync_current_user(user)
        self.console.print(f"已创建用户：{user.username}", style="green")
        return user

    async def manage_users(self) -> None:
        while True:
            users = await self.user_manager.list_users()
            self.console.print(build_users_table(users))
            self.console.print("1 切换用户 | 2 新建用户 | 3 删除用户 | b 返回")
            action = route_user_menu_command(await self.safe_prompt("用户管理："))
            if action == "back":
                return
            if action == "choose":
                await self.choose_user()
            elif action == "create":
                await self.create_user_flow()
            elif action == "delete":
                await self.delete_user_flow(users)
            else:
                await self.show_error("未知命令。")

    async def delete_user_flow(self, users: list[User]) -> None:
        choice = await self.safe_prompt("输入要删除的用户序号或用户名：")
        user = select_by_index_or_id(users, choice, id_attr="username")
        if user is None:
            await self.show_error("没有找到对应用户。")
            return
        confirm = await self.safe_prompt(f"确认删除用户 {user.username}？输入 yes：")
        if confirm.strip().lower() != "yes":
            self.console.print("已取消。", style="yellow")
            return
        await self.user_manager.delete_user(user.id, confirm=True)
        if self.user_manager.current_user is None:
            self.sync_current_user(None)
            await self.ensure_current_user()

    async def create_chat_session(self) -> Session | None:
        user = self.user_manager.require_current_user()
        model_name = await self.choose_model(user.default_model)
        preset = await self.choose_preset()
        title = (await self.safe_prompt("会话标题 [新会话]：")).strip() or "新会话"
        session = await self.session_manager.create_session(
            title=title,
            model_name=model_name,
            preset_id=preset.id if preset is not None else None,
        )
        self.console.print(f"已创建会话：{session.title}", style="green")
        self._current_session = session
        await self._run_chat_loop(session, preset)
        return session

    async def choose_model(self, default_model: str) -> str:
        models = available_models(self.config, default_model)
        self.console.print("可用模型：" + "，".join(models))
        choice = (await self.safe_prompt(f"模型 [{default_model}]：")).strip()
        return choice or default_model

    async def switch_chat_model(self, session: Session, model_name: str) -> Session | None:
        if not model_name:
            await self.show_error("模型名称不能为空。")
            return None
        try:
            definition, client = await self.chat_engine.prepare_model(model_name)
            updated = await self.session_manager.switch_session_model(
                session.id, definition.model_name
            )
        except (ChatEngineError, ValueError, OSError, TimeoutError) as exc:
            self._flash(FlashLevel.ERROR, f"错误：模型切换失败：{exc}")
            self._begin_page()
            render_chat_header(
                self.console,
                session,
                self.user_manager.require_current_user(),
                self._current_preset,
            )
            return None
        except Exception as exc:
            logger = self.chat_engine.logger
            if logger is not None:
                await logger.log_event(
                    "model_switch_failed",
                    "模型切换发生未预期错误",
                    level="ERROR",
                    error_type=type(exc).__name__,
                    target_model=model_name,
                )
            self._flash(
                FlashLevel.ERROR,
                "错误：模型切换失败，客户端无法初始化，请检查模型地址和密钥配置。",
            )
            self._begin_page()
            render_chat_header(
                self.console,
                session,
                self.user_manager.require_current_user(),
                self._current_preset,
            )
            return None
        self.chat_engine.commit_prepared_model(definition, client)
        session.model_name = updated.model_name
        self._current_session = updated
        return updated

    async def _prepare_model_for_chat(self, model_name: str) -> tuple[Any, Any] | None:
        try:
            return await self.chat_engine.prepare_model(model_name)
        except (ChatEngineError, ValueError, OSError, TimeoutError) as exc:
            self._flash(FlashLevel.ERROR, f"错误：模型不可用：{exc}")
            return None
        except Exception as exc:
            logger = self.chat_engine.logger
            if logger is not None:
                await logger.log_event(
                    "model_prepare_failed",
                    "模型客户端初始化发生未预期错误",
                    level="ERROR",
                    error_type=type(exc).__name__,
                    target_model=model_name,
                )
            self._flash(
                FlashLevel.ERROR,
                "错误：模型不可用，请检查模型地址和密钥配置。",
            )
            return None

    async def run_chat_turn(self, session: Session, user_input: str, preset: Preset | None) -> None:
        """兼容旧接口——供测试调用。"""
        await self._process_chat_turn(session, user_input, preset)

    async def manage_presets(self) -> None:
        feedback: str | None = None
        while True:
            presets = list(await self.preset_manager.list_presets(include_none=False))
            user = self.user_manager.require_current_user()
            if feedback:
                self._flash(FlashLevel.SUCCESS, feedback)
                feedback = None
            self._begin_page()
            render_preset_management(self.console, user, presets)
            action = (await self.prompt_once("  ▶ 请输入操作指令：")).strip().lower()
            if action == "b":
                return
            if action in {"c", "v"}:
                await self.show_preset_detail(presets)
            elif action == "a":
                if await self.create_preset_flow():
                    feedback = "自定义预设已创建。"
            elif action == "e":
                if await self.edit_preset_flow(presets):
                    feedback = "自定义预设已更新"
            elif action == "d":
                if await self.delete_preset_flow(presets):
                    feedback = "已删除预设；已有会话已安全切换为无预设"
            elif action == "s":
                selected = select_by_index_or_id(
                    presets,
                    await self.prompt_once("  ▶ 请输入要设为默认的预设序号："),
                )
                if selected is None:
                    self._flash(FlashLevel.ERROR, "错误：预设序号无效")
                else:
                    await self.preset_manager.set_user_default(selected.id)
                    feedback = f"默认会话预设已更新为：{selected.name}"
            else:
                self._flash(FlashLevel.ERROR, "错误：无效操作，请输入 c/a/e/d/b。")

    async def show_preset_detail(self, presets: list[Preset]) -> None:
        raw = await self.prompt_once("  ▶ 请输入要查看的预设序号：")
        preset = select_by_index_or_id(presets, raw)
        if preset is None:
            await self.show_error("没有找到对应预设。")
            return
        self.screen.begin_screen()
        owner = "系统" if preset.is_builtin else self.user_manager.require_current_user().username
        render_preset_detail(self.console, preset, owner)
        await self.prompt_once("  ▶ 按 [Enter] 返回：")

    async def create_preset_flow(self) -> bool:
        name = description = system_prompt = ""
        while True:
            self.screen.begin_screen()
            render_preset_form(self.console, "➕ 新增自定义预设")
            entered = (await self.prompt_once("  ▶ 名称：")).strip()
            name = entered or name
            entered = (await self.prompt_once("  ▶ 描述：")).strip()
            description = entered or description
            entered = (
                await self.prompt_once(
                    "  ▶ System Prompt（支持多行，按 Esc+Enter 提交）：\n",
                    multiline=True,
                )
            ).strip()
            system_prompt = entered or system_prompt
            if not name or not system_prompt:
                self.console.print(build_error_panel("名称和 System Prompt 不能为空。"))
                await self.prompt_once("  ▶ 按 [Enter] 返回编辑：")
                continue
            self.screen.begin_screen()
            render_preset_confirmation(self.console, name, description, system_prompt)
            action = (await self.prompt_once("  ▶ 请选择操作：")).strip().lower()
            if action == "b":
                return False
            if action == "e":
                continue
            if action != "s":
                continue
            try:
                await self.preset_manager.create_custom_preset(name, system_prompt, description)
                return True
            except ValueError as exc:
                self.console.print(build_error_panel(str(exc)))
                await self.prompt_once("  ▶ 按 [Enter] 返回编辑：")

    async def edit_preset_flow(self, presets: list[Preset]) -> bool:
        preset = select_by_index_or_id(
            presets, await self.prompt_once("  ▶ 请输入要编辑的预设序号：")
        )
        if preset is None:
            await self.show_error("没有找到对应预设。")
            return False
        if preset.is_builtin:
            self._flash(FlashLevel.ERROR, "错误：系统内置预设为只读，不能编辑。")
            return False
        self.screen.begin_screen()
        render_preset_form(self.console, "✏️ 编辑自定义预设")
        name = (await self.prompt_once(f"  ▶ 名称 [{preset.name}]：")).strip()
        description = (await self.prompt_once(f"  ▶ 描述 [{preset.description}]：")).strip()
        system_prompt = (
            await self.prompt_once(
                "  ▶ System Prompt（留空保持不变，Esc+Enter 提交）：\n",
                multiline=True,
            )
        ).strip()
        await self.preset_manager.edit_custom_preset(
            preset.id,
            name=name or None,
            description=description if description else None,
            system_prompt=system_prompt or None,
        )
        return True

    async def delete_preset_flow(self, presets: list[Preset]) -> bool:
        preset = select_by_index_or_id(
            presets, await self.prompt_once("  ▶ 请输入要删除的预设序号：")
        )
        if preset is None:
            await self.show_error("没有找到对应预设。")
            return False
        if preset.is_builtin:
            self._flash(FlashLevel.ERROR, "错误：系统内置预设为只读，不能删除。")
            return False
        confirm = await self.prompt_once(f"  ▶ 确认删除预设 {preset.name}，请输入大写 DELETE：")
        if confirm.strip() != "DELETE":
            self.console.print(build_info_panel("已取消删除。"))
            return False
        await self.preset_manager.delete_custom_preset(preset.id, confirm=True)
        return True

    async def search_messages(self) -> None:
        keyword = (await self.safe_prompt("搜索关键词：")).strip()
        if not keyword:
            return
        results = await self.session_manager.search_messages(keyword)
        from src.ui.tui.widgets import build_search_results_table

        self.console.print(build_search_results_table(results))

    async def export_session(self) -> None:
        session = await self.choose_session()
        if session is None:
            return
        path = await self.session_manager.export_session_markdown(session.id)
        self.console.print(f"已导出：{path}", style="green")

    async def show_settings(self) -> None:
        user = self.user_manager.require_current_user()
        models = ", ".join(available_models(self.config, user.default_model))
        self.console.print("=" * 72)
        self.console.print(f"  设置\n  当前用户：{user.username}\n  可用模型：{models}")
        self.console.print("=" * 72)
        stats = await self.session_manager.get_current_user_statistics()
        self.console.print(build_statistics_panel(stats))

    # ── 底层输入 / 同步 ──────────────────────────────────────

    async def safe_prompt(self, message: str, *, multiline: bool = False) -> str:
        try:
            if self.prompt is None:
                self.prompt = AsyncPrompt()
            return await self.prompt.ask(message, multiline=multiline)
        except (KeyboardInterrupt, EOFError):
            raise
        except Exception as exc:
            await self.show_error(f"读取输入失败：{exc}")
            return ""

    async def prompt_once(self, text: str = "", *, multiline: bool = False) -> str:
        """Read one value while keeping visible prompt ownership in exactly one place."""
        return await self.safe_prompt(text, multiline=multiline)

    async def prompt_secret(self, text: str) -> str:
        if self.prompt is None:
            self.prompt = AsyncPrompt()
        secret_ask = getattr(self.prompt, "ask_secret", None)
        if callable(secret_ask):
            return await secret_ask(text)
        return await self.prompt.ask(text)

    def _erase_submitted_chat_line(self, content: str = "") -> None:
        erase = getattr(self.prompt, "erase_submitted_line", None)
        if callable(erase):
            line_count = content.count("\n") + 1
            try:
                erase(line_count)
            except TypeError:
                erase()

    def sync_current_user(self, user: User | None) -> None:
        self.user_manager.current_user = user
        self.preset_manager.set_current_user(user)
        self.session_manager.set_current_user(user)
        self.model_manager.set_current_user(user.id if user else None)


# ── 工具函数 ─────────────────────────────────────────────────


def select_by_index_or_id(items: list[Any], raw_choice: str, *, id_attr: str = "id") -> Any | None:
    choice = raw_choice.strip()
    if not choice:
        return None
    if choice.isdigit():
        index = int(choice) - 1
        if 0 <= index < len(items):
            return items[index]
    for item in items:
        if item is None and choice in {"0", "none", "无", "不使用"}:
            return None
        if item is not None and getattr(item, id_attr, None) == choice:
            return item
        if item is not None and getattr(item, "id", None) == choice:
            return item
    return None


def _startup_status_text(dots: int) -> str:
    return f"  ⚙️ 正在检查用户状态{'.' * max(1, min(dots, 3))}"


def _model_connection_status_text(dots: int) -> str:
    return f"   测试模型连接中{'.' * max(1, min(dots, 3))}"


def _model_compare_status_text(dots: int) -> str:
    return f"  多模型对比中{'.' * max(1, min(dots, 3))}"


def available_models(config: Mapping[str, Any], default_model: str) -> list[str]:
    llm_config = config.get("llm", {}) if isinstance(config, Mapping) else {}
    models = llm_config.get("models", []) if isinstance(llm_config, Mapping) else []
    names = [item.get("name") for item in models if isinstance(item, Mapping)]
    clean_names = [
        name
        for name in names
        if isinstance(name, str) and name and name != "default-openai-compatible"
    ]
    if default_model == "default-openai-compatible":
        default_model = "mock-chat"
    if default_model not in clean_names:
        clean_names.insert(0, default_model)
    return clean_names or [default_model]


def parse_index_selection(raw: str, size: int) -> list[int]:
    """Parse stable, deduplicated 1-based indexes and inclusive ranges."""
    normalized = raw.translate(str.maketrans({"，": ",", "；": ";", "－": "-"})).strip()
    if not normalized:
        raise ValueError("请至少输入一个会话序号。")
    if any(not part.strip() for part in normalized.replace(";", ",").split(",")):
        raise ValueError("序号之间不能包含空片段。")
    normalized = normalized.replace(",", " ").replace(";", " ")
    selected: list[int] = []
    for part in normalized.split():
        if "-" in part:
            bounds = part.split("-", 1)
            if len(bounds) != 2 or not all(item.isdigit() for item in bounds):
                raise ValueError(f"无效范围：{part}")
            start, end = map(int, bounds)
            if start > end:
                raise ValueError(f"范围起点不能大于终点：{part}")
            values = range(start, end + 1)
        elif part.isdigit():
            values = [int(part)]
        else:
            raise ValueError(f"无效序号：{part}")
        for value in values:
            if value < 1 or value > size:
                raise ValueError(f"序号超出范围：{value}")
            index = value - 1
            if index not in selected:
                selected.append(index)
    return selected


def _prompt_tokens(stats: TokenStats | None) -> int:
    return stats.total_prompt_tokens if stats is not None else 0


@contextmanager
def _capture_generation_interrupt(stop_event: asyncio.Event):
    """Turn Ctrl+C into a current-generation stop request while a model is streaming."""
    try:
        previous = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, lambda _signum, _frame: stop_event.set())
    except (ValueError, OSError):
        yield
        return
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


async def _local_chat_response(
    session_id: str, model_name: str, content: str
) -> AsyncIterator[ChatStreamEvent]:
    """Return authoritative application metadata without spending an API request."""
    yield ChatStreamEvent(
        type="done",
        content=content,
        token_stats=TokenStats(
            session_id=session_id,
            total_prompt_tokens=0,
            total_completion_tokens=0,
        ),
        model_name=model_name,
    )


def _completion_tokens(stats: TokenStats | None) -> int:
    return stats.total_completion_tokens if stats is not None else 0


def _format_turn_token_usage(turn: TokenStats | None, total: TokenStats | None = None) -> str:
    if turn is None:
        total_prompt = total.total_prompt_tokens if total is not None else 0
        total_completion = total.total_completion_tokens if total is not None else 0
        return (
            "本轮 token：不可用（生成已停止或供应商未返回）  "
            f"累计 token：提示词 {total_prompt} / 生成 {total_completion}"
        )
    turn_prompt = turn.total_prompt_tokens
    turn_completion = turn.total_completion_tokens
    total_prompt = total.total_prompt_tokens if total is not None else turn_prompt
    total_completion = total.total_completion_tokens if total is not None else turn_completion
    return (
        f"本轮 token：提示词 {turn_prompt} / 生成 {turn_completion}  "
        f"累计 token：提示词 {total_prompt} / 生成 {total_completion}"
    )
