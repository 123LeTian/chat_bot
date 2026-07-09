"""命令行 TUI 应用。"""

from __future__ import annotations

from collections.abc import AsyncIterable, Mapping
from typing import Any

from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.core import ChatEngine, ChatEngineError, PresetManager, SessionManager, UserManager
from src.core.chat_engine import ChatStreamEvent
from src.interface.ui_protocol import UIProtocol
from src.models.schemas import Preset, Session, TokenStats, User
from src.ui.tui.chat_view import render_chat_stream
from src.ui.tui.menu_view import (
    render_main_menu,
    route_main_menu_command,
    route_preset_menu_command,
    route_user_menu_command,
)
from src.ui.tui.widgets import (
    build_messages_markdown,
    build_presets_table,
    build_search_results_table,
    build_sessions_table,
    build_statistics_panel,
    build_title_panel,
    build_users_table,
    format_preset_label,
    format_session_label,
    format_token_usage,
)


class AsyncPrompt:
    """prompt_toolkit 异步输入封装，核心交互路径只调用 prompt_async。"""

    def __init__(self) -> None:
        self.session: PromptSession[str] | None = None

    async def ask(self, prompt: str, *, multiline: bool = False) -> str:
        if self.session is None:
            self.session = PromptSession()
        with patch_stdout():
            return await self.session.prompt_async(prompt, multiline=multiline)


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
    ) -> None:
        self.user_manager = user_manager
        self.preset_manager = preset_manager
        self.session_manager = session_manager
        self.chat_engine = chat_engine
        self.console = console or Console()
        self.prompt = prompt
        self.config = config or {}
        self.running = False

    async def start(self) -> None:
        self.running = True
        self.console.print(build_title_panel("langchain-chat", "命令行教学 TUI"))
        try:
            await self.preset_manager.initialize_builtin_presets()
            await self.ensure_current_user()
            while self.running:
                command = await self.show_main_menu()
                await self.handle_main_menu(command)
        except (KeyboardInterrupt, EOFError):
            self.console.print("\n已退出。", style="yellow")
        finally:
            self.running = False

    async def show_main_menu(self) -> str:
        render_main_menu(self.console, self.user_manager.current_user)
        return await self.safe_prompt("请选择：")

    async def handle_main_menu(self, command: str) -> str:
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
        elif action == "settings":
            await self.show_settings()
        elif action == "quit":
            self.running = False
        else:
            await self.show_error("未知命令，请重新选择。")
        return action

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
        choice = await self.safe_prompt("输入序号或 session id：")
        session = select_by_index_or_id(sessions, choice)
        if session is None:
            await self.show_error("没有找到对应会话。")
        return session

    async def choose_preset(self) -> Preset | None:
        presets = await self.preset_manager.list_presets(include_none=True)
        self.console.print(build_presets_table(presets))
        choice = await self.safe_prompt("输入预设序号：")
        selected = select_by_index_or_id(presets, choice)
        self.console.print(f"已选择：{format_preset_label(selected)}", style="green")
        return selected

    async def show_chat(self, session: Session) -> None:
        self.console.print(Panel(format_session_label(session), title="聊天"))
        messages = await self.session_manager.list_messages(session.id)
        self.console.print(build_messages_markdown(messages))
        preset = await self.preset_manager.resolve_preset(session.preset_id)

        while True:
            try:
                user_input = await self.safe_prompt("你：")
            except (KeyboardInterrupt, EOFError):
                self.console.print("\n已返回主菜单。", style="yellow")
                return
            text = user_input.strip()
            if not text:
                continue
            if text in {"/exit", "/quit", "退出"}:
                return
            if text.startswith("/model "):
                await self.switch_chat_model(session, text.removeprefix("/model ").strip())
                continue
            await self.run_chat_turn(session, text, preset)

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
        await self.show_chat(session)
        return session

    async def choose_model(self, default_model: str) -> str:
        models = available_models(self.config, default_model)
        self.console.print("可用模型：" + "，".join(models))
        choice = (await self.safe_prompt(f"模型 [{default_model}]：")).strip()
        return choice or default_model

    async def switch_chat_model(self, session: Session, model_name: str) -> None:
        if not model_name:
            await self.show_error("模型名称不能为空。")
            return
        self.chat_engine.switch_model(model_name)
        updated = await self.session_manager.switch_session_model(session.id, model_name)
        session.model_name = updated.model_name
        self.console.print(f"已切换模型：{model_name}，历史上下文保留。", style="green")

    async def run_chat_turn(self, session: Session, user_input: str, preset: Preset | None) -> None:
        try:
            await self.session_manager.save_user_message_before_llm(session.id, user_input)
            stream = self.chat_engine.stream_chat(session.id, user_input, preset)
            self.console.print("助手：", style="cyan", end="")
            result = await render_chat_stream(self.console, stream)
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
            self.console.print(format_token_usage(result.token_stats, total), style="dim")
        except (ChatEngineError, ValueError) as exc:
            await self.show_error(str(exc))

    async def manage_presets(self) -> None:
        while True:
            presets = await self.preset_manager.list_presets(include_none=False)
            self.console.print(build_presets_table(presets))
            self.console.print("1 查看 | 2 新增 | 3 编辑 | 4 删除 | b 返回")
            action = route_preset_menu_command(await self.safe_prompt("预设管理："))
            if action == "back":
                return
            if action == "list":
                await self.show_preset_detail(presets)
            elif action == "create":
                await self.create_preset_flow()
            elif action == "edit":
                await self.edit_preset_flow(presets)
            elif action == "delete":
                await self.delete_preset_flow(presets)
            else:
                await self.show_error("未知命令。")

    async def show_preset_detail(self, presets: list[Preset]) -> None:
        preset = select_by_index_or_id(presets, await self.safe_prompt("输入预设序号："))
        if preset is None:
            await self.show_error("没有找到对应预设。")
            return
        self.console.print(Markdown(f"## {preset.name}\n\n{preset.system_prompt}"))

    async def create_preset_flow(self) -> None:
        name = (await self.safe_prompt("预设名称：")).strip()
        description = (await self.safe_prompt("说明：")).strip()
        system_prompt = (await self.safe_prompt("系统提示词：", multiline=True)).strip()
        await self.preset_manager.create_custom_preset(name, system_prompt, description)
        self.console.print("已创建自定义预设。", style="green")

    async def edit_preset_flow(self, presets: list[Preset]) -> None:
        preset = select_by_index_or_id(presets, await self.safe_prompt("输入要编辑的预设序号："))
        if preset is None:
            await self.show_error("没有找到对应预设。")
            return
        name = (await self.safe_prompt(f"名称 [{preset.name}]：")).strip() or preset.name
        description = (
            (await self.safe_prompt(f"说明 [{preset.description}]：")).strip() or preset.description
        )
        system_prompt = (
            await self.safe_prompt("系统提示词，留空保持不变：", multiline=True)
        ).strip()
        await self.preset_manager.edit_custom_preset(
            preset.id,
            name=name,
            description=description,
            system_prompt=system_prompt or None,
        )
        self.console.print("已更新预设。", style="green")

    async def delete_preset_flow(self, presets: list[Preset]) -> None:
        preset = select_by_index_or_id(presets, await self.safe_prompt("输入要删除的预设序号："))
        if preset is None:
            await self.show_error("没有找到对应预设。")
            return
        confirm = await self.safe_prompt(f"确认删除预设 {preset.name}？输入 yes：")
        if confirm.strip().lower() != "yes":
            self.console.print("已取消。", style="yellow")
            return
        await self.preset_manager.delete_custom_preset(preset.id, confirm=True)
        self.console.print("已删除预设。", style="green")

    async def search_messages(self) -> None:
        keyword = (await self.safe_prompt("搜索关键词：")).strip()
        if not keyword:
            return
        results = await self.session_manager.search_messages(keyword)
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
        self.console.print(Panel(f"当前用户：{user.username}\n可用模型：{models}", title="设置"))
        stats = await self.session_manager.get_current_user_statistics()
        self.console.print(build_statistics_panel(stats))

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

    def sync_current_user(self, user: User | None) -> None:
        self.user_manager.current_user = user
        self.preset_manager.set_current_user(user)
        self.session_manager.set_current_user(user)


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


def available_models(config: Mapping[str, Any], default_model: str) -> list[str]:
    llm_config = config.get("llm", {}) if isinstance(config, Mapping) else {}
    models = llm_config.get("models", []) if isinstance(llm_config, Mapping) else []
    names = [item.get("name") for item in models if isinstance(item, Mapping)]
    clean_names = [name for name in names if isinstance(name, str) and name]
    if default_model not in clean_names:
        clean_names.insert(0, default_model)
    return clean_names or [default_model]


def _prompt_tokens(stats: TokenStats | None) -> int:
    return stats.total_prompt_tokens if stats is not None else 0


def _completion_tokens(stats: TokenStats | None) -> int:
    return stats.total_completion_tokens if stats is not None else 0
