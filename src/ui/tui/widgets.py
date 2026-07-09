"""TUI 展示组件与格式化函数。"""

from __future__ import annotations

from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from src.core.session_manager import SearchResult, UserStatistics
from src.models.schemas import Message, Preset, Session, TokenStats, User


def build_title_panel(title: str, subtitle: str = "") -> Panel:
    text = Text(title, style="bold cyan")
    if subtitle:
        text.append(f"\n{subtitle}", style="dim")
    return Panel(text, border_style="cyan")


def build_main_menu_table(current_user: User | None) -> Table:
    table = Table(title="主菜单", show_lines=False)
    table.add_column("命令", style="cyan", no_wrap=True)
    table.add_column("功能")
    table.add_row("1", "新建会话")
    table.add_row("2", "历史会话")
    table.add_row("3", "用户管理")
    table.add_row("4", "预设管理")
    table.add_row("5", "搜索消息")
    table.add_row("6", "导出会话")
    table.add_row("7", "设置")
    table.add_row("q", "退出")
    if current_user is not None:
        table.caption = f"当前用户：{current_user.username}"
    return table


def build_users_table(users: list[User]) -> Table:
    table = Table(title="用户列表")
    table.add_column("序号", justify="right", no_wrap=True)
    table.add_column("用户名")
    table.add_column("默认模型")
    for index, user in enumerate(users, start=1):
        table.add_row(str(index), user.username, user.default_model)
    return table


def build_sessions_table(sessions: list[Session]) -> Table:
    table = Table(title="会话列表")
    table.add_column("序号", justify="right", no_wrap=True)
    table.add_column("标题")
    table.add_column("模型")
    table.add_column("Prompt")
    table.add_column("Completion")
    for index, session in enumerate(sessions, start=1):
        table.add_row(
            str(index),
            session.title,
            session.model_name,
            str(session.total_prompt_tokens),
            str(session.total_completion_tokens),
        )
    return table


def build_presets_table(presets: list[Preset | None]) -> Table:
    table = Table(title="预设列表")
    table.add_column("序号", justify="right", no_wrap=True)
    table.add_column("名称")
    table.add_column("类型")
    table.add_column("说明")
    for index, preset in enumerate(presets, start=1):
        if preset is None:
            table.add_row(str(index), "不使用预设", "无", "直接使用用户输入")
            continue
        preset_type = "内置" if preset.is_builtin else "自定义"
        table.add_row(str(index), preset.name, preset_type, preset.description)
    return table


def build_messages_markdown(messages: list[Message]) -> Markdown:
    if not messages:
        return Markdown("_暂无历史消息。_")
    lines: list[str] = []
    role_names = {"human": "用户", "ai": "助手", "system": "系统"}
    for message in messages:
        lines.append(f"### {role_names[message.role]}")
        lines.append("")
        lines.append(message.content)
        lines.append("")
    return Markdown("\n".join(lines))



def build_search_results_table(results: list[SearchResult]) -> Table:
    table = Table(title="搜索结果")
    table.add_column("序号", justify="right", no_wrap=True)
    table.add_column("会话")
    table.add_column("角色")
    table.add_column("内容")
    table.add_column("时间")
    for index, result in enumerate(results, start=1):
        table.add_row(
            str(index),
            result.session_title,
            result.message_role,
            result.content,
            result.created_at.isoformat(),
        )
    return table


def build_statistics_panel(stats: UserStatistics) -> Panel:
    text = (
        f"会话数量：{stats.session_count}\n"
        f"消息数量：{stats.message_count}\n"
        f"Prompt Tokens：{stats.total_prompt_tokens}\n"
        f"Completion Tokens：{stats.total_completion_tokens}\n"
        f"Token 总量：{stats.total_tokens}"
    )
    return Panel(text, title="统计")


def format_token_usage(turn: TokenStats | None, total: TokenStats | None = None) -> str:
    if turn is None and total is None:
        return "本轮 token：暂无；累计 token：暂无"
    turn_prompt = turn.total_prompt_tokens if turn is not None else 0
    turn_completion = turn.total_completion_tokens if turn is not None else 0
    total_prompt = total.total_prompt_tokens if total is not None else turn_prompt
    total_completion = total.total_completion_tokens if total is not None else turn_completion
    return (
        f"本轮 token：prompt {turn_prompt} / completion {turn_completion}；"
        f"累计 token：prompt {total_prompt} / completion {total_completion}"
    )


def format_session_label(session: Session) -> str:
    return f"{session.title} [{session.model_name}]"


def format_preset_label(preset: Preset | None) -> str:
    if preset is None:
        return "不使用预设"
    preset_type = "内置" if preset.is_builtin else "自定义"
    return f"{preset.name} ({preset_type})"
