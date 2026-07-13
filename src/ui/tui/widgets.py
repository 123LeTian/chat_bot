"""Small borderless TUI formatters used by compatibility flows."""

from __future__ import annotations

from rich.markdown import Markdown
from rich.text import Text

from src.core.session_manager import SearchResult, UserStatistics
from src.models.schemas import Message, Preset, Session, TokenStats, User

MAJOR = "=" * 72
MINOR = "-" * 72


def _text(title: str, rows: list[str]) -> Text:
    body = "\n".join(f"  {row}" if row else "" for row in rows)
    return Text(f"{MAJOR}\n  {title}\n{MINOR}\n{body}")


def build_title_panel(title: str, subtitle: str = "") -> Text:
    return _text(title, [subtitle] if subtitle else [])


def build_main_menu_table(current_user: User | None) -> Text:
    user = current_user.username if current_user else "未登录"
    return _text(
        f"主菜单（当前用户：{user}）",
        [
            "[1] 新建聊天",
            "[2] 历史会话",
            "[3] 搜索消息",
            "[4] 模型管理",
            "[5] 会话预设管理",
            "[6] 导出会话",
            "[7] 用户管理",
            "[8] 多模型对比",
            "[q] 退出",
        ],
    )


def build_users_table(users: list[User]) -> Text:
    return _text(
        "用户列表",
        [f"[{i}] {u.username} · {u.default_model}" for i, u in enumerate(users, 1)]
        or ["暂无数据。"],
    )


def build_sessions_table(sessions: list[Session]) -> Text:
    rows: list[str] = []
    for i, session in enumerate(sessions, 1):
        created = session.created_at.strftime("%m-%d %H:%M")
        updated = session.updated_at.strftime("%m-%d %H:%M")
        rows.extend(
            [
                f"[{i}] {session.title}",
                f"    模型: {session.model_name}",
                f"    创建: {created} · 更新: {updated}",
            ]
        )
    return _text("会话列表", rows or ["暂无数据。"])


def build_presets_table(presets: list[Preset | None]) -> Text:
    rows = []
    for i, preset in enumerate(presets, 1):
        rows.append(
            f"[{i}] {format_preset_label(preset)}" + (f" - {preset.description}" if preset else "")
        )
    return _text("预设列表", rows or ["暂无数据。"])


def build_messages_markdown(messages: list[Message]) -> Markdown:
    if not messages:
        return Markdown("_暂无历史消息。_")
    names = {"human": "You", "ai": "AI", "system": "System"}
    return Markdown("\n\n".join(f"[{names[m.role]}]\n\n{m.content}" for m in messages))


def build_search_results_table(results: list[SearchResult]) -> Text:
    rows = [
        f"[{i}] {r.session_title} · {r.message_role}\n    {r.content[:80]}"
        for i, r in enumerate(results, 1)
    ]
    return _text("搜索结果", rows or ["暂无匹配结果。"])


def build_statistics_panel(stats: UserStatistics) -> Text:
    return _text(
        "统计",
        [
            f"会话数量：{stats.session_count}",
            f"消息数量：{stats.message_count}",
            f"提示词 Token：{stats.total_prompt_tokens}",
            f"生成 Token：{stats.total_completion_tokens}",
            f"Token 总量：{stats.total_tokens}",
        ],
    )


def format_token_usage(turn: TokenStats | None, total: TokenStats | None = None) -> str:
    if turn is None and total is None:
        return "本轮 token：N/A；累计 token：N/A"
    turn_prompt = turn.total_prompt_tokens if turn else 0
    turn_completion = turn.total_completion_tokens if turn else 0
    total_prompt = total.total_prompt_tokens if total else turn_prompt
    total_completion = total.total_completion_tokens if total else turn_completion
    return (
        f"本轮 token：提示词 {turn_prompt} / 生成 {turn_completion}；"
        f"累计 token：提示词 {total_prompt} / 生成 {total_completion}"
    )


def format_session_label(session: Session) -> str:
    return f"{session.title} [{session.model_name}]"


def format_preset_label(preset: Preset | None) -> str:
    if preset is None:
        return "不使用预设"
    return f"{preset.name} ({'内置' if preset.is_builtin else '自定义'})"
