"""ASCII horizontal-line TUI renderers with no vertical borders."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from rich.console import Console
from rich.markdown import Markdown
from rich.padding import Padding
from rich.text import Text

from src.compat import StrEnum
from src.core.session_manager import SearchResult
from src.models.schemas import (
    ModelCompareResult,
    ModelDefinition,
    Preset,
    Session,
    TokenStats,
    User,
)

WIDTH = 72
MAJOR = "=" * WIDTH
MINOR = "-" * WIDTH


class FlashLevel(StrEnum):
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    INFO = "info"


@dataclass(frozen=True)
class FlashMessage:
    level: FlashLevel
    text: str


def _block(title: str, body: list[str], footer: str | None = None) -> Text:
    lines = [MAJOR, f"  {title}", MINOR, *[f"  {line}" if line else "" for line in body]]
    if footer is not None:
        lines.extend([MINOR, f"  {footer}"])
    return Text("\n".join(lines))


def _input_page(title: str, body: list[str]) -> Text:
    """Render page content and the input divider; the input owner prints the prompt once."""
    lines = [MAJOR, f"  {title}", MINOR, *[f"  {line}" if line else "" for line in body], MINOR]
    return Text("\n".join(lines))


def build_header(title: str, subtitle: str = "", *, style: str = "bold cyan") -> Text:
    del style
    return _block(title, [subtitle] if subtitle else [])


def build_error_panel(message: str) -> Text:
    return Text(f"❌ 错误：{message}", style="red")


def build_info_panel(message: str, title: str = "提示") -> Text:
    return Text(f"ℹ️ {title}：{message}", style="cyan")


def build_success_panel(message: str) -> Text:
    return Text(f"✅ {message}", style="green")


def build_divider() -> str:
    return MINOR


def render_flash(console: Console, flash: FlashMessage | None) -> None:
    if flash is None:
        return
    icons = {
        FlashLevel.SUCCESS: "✅",
        FlashLevel.WARNING: "⚠️",
        FlashLevel.ERROR: "❌",
        FlashLevel.INFO: "ℹ️",
    }
    styles = {
        FlashLevel.SUCCESS: "green",
        FlashLevel.WARNING: "yellow",
        FlashLevel.ERROR: "red",
        FlashLevel.INFO: "cyan",
    }
    console.print(Text(f"  {icons[flash.level]} {flash.text}", style=styles[flash.level]))


def render_welcome_banner(
    console: Console,
    *,
    environment: str | None = None,
    storage_type: str | None = None,
) -> None:
    details = []
    if environment:
        details.append(f"  环境：{environment.upper()}")
    if storage_type:
        details.append(f"  存储：{storage_type}")
    console.print(
        "\n".join(
            [
                MAJOR,
                "                  LANG-CHAIN",
                "                   CHAT-BOT",
                *details,
                MAJOR,
            ]
        )
    )


def render_welcome_back(
    console: Console, user: User, session_count: int, last_login: datetime | None = None
) -> None:
    last = last_login.strftime("%Y-%m-%d %H:%M") if last_login else "首次使用"
    console.print(
        _block(
            f"👋 欢迎回来，{user.username}！",
            ["📊 数据统计：", f"   - 最近会话：{session_count} 个", f"   - 上次使用：{last}"],
        )
    )


def render_login_screen(console: Console) -> None:
    console.print(_input_page("👤 用户登录", ["💡 提示：已有用户直接登录，新用户名自动创建。"]))


def render_main_menu_screen(console: Console, user: User, session_count: int) -> None:
    del session_count
    items = [
        "[1] 💬 新建聊天       - 开启新的 AI 对话",
        "[2] 🕘 历史会话       - 查看、继续、重命名或删除",
        "[3] 🔍 搜索消息       - 查找当前用户的聊天内容",
        "[4] ⚙️ 模型管理       - 对话模型管理",
        "[5] 🎭 会话预设管理   - 新增、编辑或删除个人预设",
        "[6] 📤 导出会话       - 导出 Markdown 聊天记录",
        "[7] 👤 用户管理       - 切换、创建或删除用户",
        "[8] ⚖️ 多模型对比     - 并行比较多个模型的回答",
        "[q] 🚪 退出程序",
    ]
    console.print(_input_page(f"☰ 主菜单（当前用户：{user.username}）", items))


def render_model_selection(
    console: Console, models: list[str], default_model: str, *, title: str | None = None
) -> None:
    rows = [
        f"[{i}] {name}{'  [默认]' if name == default_model else ''}"
        for i, name in enumerate(models, 1)
    ]
    console.print(_input_page(title or "🤖 新建聊天 · 1/2 选择模型", rows))


def render_model_compare_selection(console: Console, models: list[ModelDefinition]) -> None:
    rows = [
        f"[{index}] {model.display_name} ({model.model_name})"
        for index, model in enumerate(models, 1)
    ]
    rows.extend(
        [
            "",
            "请输入至少两个序号，可使用逗号、空格或范围，例如：1,3 或 1-3",
            "每个所选模型都会产生一次 API 请求。",
            "[b] 返回",
        ]
    )
    console.print(_input_page("⚖️ 多模型对比 · 选择模型", rows))


def render_model_compare_prompt(console: Console, model_names: list[str]) -> None:
    console.print(
        _input_page(
            "⚖️ 多模型对比 · 输入问题",
            [f"已选模型：{'、'.join(model_names)}"],
        )
    )


def render_model_compare_results(console: Console, result: ModelCompareResult) -> None:
    console.print(_block("⚖️ 多模型对比结果", [f"问题：{result.prompt}"]))
    for item in result.results:
        console.print(MINOR)
        console.print(
            f"  [{item.model_name}]  {item.latency_ms:.0f} ms · "
            f"Token {item.prompt_tokens}/{item.completion_tokens}",
            style="bold cyan",
        )
        if item.error:
            console.print(f"  ❌ {item.error}", style="red")
        elif item.output:
            console.print(Markdown(item.output))
        else:
            console.print("  （模型返回空内容）", style="yellow")
    console.print(MINOR)


def render_preset_selection(
    console: Console,
    presets: list[Preset],
    model_name: str,
    *,
    title: str | None = None,
    show_selected_model: bool = True,
    default_preset_id: str | None = None,
) -> None:
    rows = [f"已选模型：{model_name}", ""] if show_selected_model else []
    none_marker = "  [默认]" if default_preset_id is None else ""
    rows.append(f"[0] 不使用预设  - 直接开始普通对话{none_marker}")
    rows.extend(
        f"[{i}] {p.name}  - {p.description}{'  [默认]' if p.id == default_preset_id else ''}"
        for i, p in enumerate(presets, 1)
    )
    console.print(_input_page(title or "🎭 新建聊天 · 2/2 选择会话预设", rows))


def render_chat_header(
    console: Console, session: Session, user: User, preset: Preset | None
) -> None:
    del user
    console.print(
        "\n".join(
            [
                MAJOR,
                f"  💬 Chat: {session.title} ({session.model_name} | {format_preset_name(preset)})",
                MAJOR,
                "",
            ]
        )
    )


def render_chat_commands_bar(console: Console) -> None:
    console.print(MINOR)
    console.print(
        "  Enter 发送  ·  Alt+Enter 换行  ·  生成时 Ctrl+C 停止  ·  /help 查看命令",
        style="dim",
    )


def render_user_bubble(console: Console, content: str) -> None:
    console.print(f"  [ You ]\n  {content}\n")


def render_ai_bubble(console: Console, content: str) -> None:
    console.print("  [ AI ]")
    console.print(Padding(Markdown(content), (0, 0, 0, 2)))
    console.print()


def render_ai_thinking(console: Console) -> None:
    console.print("  [ AI ]\n  正在思考...")


def render_chat_token_usage(
    console: Console,
    turn_prompt: int,
    turn_completion: int,
    total_prompt: int,
    total_completion: int,
) -> None:
    console.print(MINOR)
    console.print(
        f"  📊 Token 消耗\n     本轮: Prompt {turn_prompt} · Completion {turn_completion}\n"
        f"     累计: Prompt {total_prompt} · Completion {total_completion}"
    )


def render_session_token_stats(console: Console, stats: TokenStats) -> None:
    total = stats.total_prompt_tokens + stats.total_completion_tokens
    console.print(
        _block(
            "📊 当前会话 Token 统计",
            [
                f"提示词 Token：{stats.total_prompt_tokens}",
                f"生成 Token：{stats.total_completion_tokens}",
                f"Token 总计：{total}",
            ],
        )
    )


def render_history_sessions(
    console: Console,
    sessions: list[Session],
    user: User,
    presets: dict[str, str] | None = None,
    *,
    start_index: int = 0,
    page: int = 1,
    total_pages: int = 1,
) -> None:
    presets = presets or {}
    rows: list[str] = []
    for i, session in enumerate(sessions, start_index + 1):
        preset_name = presets.get(session.preset_id or "", "无预设")
        created = session.created_at.strftime("%Y-%m-%d %H:%M")
        updated = session.updated_at.strftime("%Y-%m-%d %H:%M")
        rows.extend(
            [
                f"[{i}] {session.title}",
                f"    模型: {session.model_name} · {preset_name}",
                f"    创建时间: {created} · 最后更新: {updated}",
                "",
            ]
        )
    navigation = []
    if page > 1:
        navigation.append("[p] 上一页")
    if page < total_pages:
        navigation.append("[n] 下一页")
    page_line = f"第 {page}/{total_pages} 页" + ("  " + "  ".join(navigation) if navigation else "")
    console.print(
        _block(
            f"🕘 历史会话（当前用户：{user.username}）",
            rows or ["暂无数据。"],
            f"{page_line}\n  [l] 加载对话  [r] 重命名  [d] 删除  [b] 返回主菜单",
        )
    )


def render_search_prompt(console: Console, user: User | None = None) -> None:
    console.print(
        _block(
            f"🔍 搜索消息（当前用户：{user.username}）" if user else "🔍 搜索消息",
            ["搜索范围：当前用户的全部历史消息"],
        )
    )


def render_search_results(
    console: Console,
    results: list[SearchResult],
    keyword: str = "",
    *,
    user: User | None = None,
    start_index: int = 0,
    page: int = 1,
    total_pages: int = 1,
) -> None:
    rows: list[str] = []
    for i, result in enumerate(results, start_index + 1):
        rows.extend(
            [
                f"[{i}] {result.session_title} · {result.created_at:%Y-%m-%d %H:%M}",
                f"    {result.content[:100]}",
                "",
            ]
        )
    title = f"🔍 搜索结果（当前用户：{user.username}）" if user else "🔍 搜索结果"
    lines = [MAJOR, f"  {title}", MINOR]
    if keyword:
        lines.extend([f'  关键词："{keyword}"', MINOR])
    lines.extend(f"  {line}" if line else "" for line in (rows or ["暂无匹配结果。"]))
    navigation = []
    if page > 1:
        navigation.append("[p] 上一页")
    if page < total_pages:
        navigation.append("[n] 下一页")
    page_line = f"  第 {page}/{total_pages} 页" + (
        "  " + "  ".join(navigation) if navigation else ""
    )
    lines.extend(
        [
            MINOR,
            page_line,
            "  [l] 加载会话  [b] 返回主菜单",
        ]
    )
    console.print(Text("\n".join(lines)))


def render_model_config(
    console: Console,
    user: User,
    default_preset_name: str,
    models: list[ModelDefinition] | None = None,
) -> None:
    del default_preset_name

    def row(index: int, model: ModelDefinition) -> str:
        marker = "  [默认]" if model.model_name == user.default_model else ""
        return f"[{index}] {model.display_name} - {model.description}{marker}"

    builtins = [model for model in (models or []) if model.is_builtin]
    custom = [model for model in (models or []) if not model.is_builtin]
    console.print(
        _input_page(
            f"⚙️ 模型管理（当前用户：{user.username}）",
            [
                "[ 系统内置 · 只读 ]",
                *[row(i, model) for i, model in enumerate(builtins, 1)],
                "",
                "[ 自定义模型 ]",
                *(
                    [row(i, model) for i, model in enumerate(custom, len(builtins) + 1)]
                    or ["暂无自定义模型。"]
                ),
                "",
                "[v] 查看模型  [a] 新增  [e] 编辑  [d] 删除",
                "[s] 设为默认模型  [t] 测试模型连接",
                "[b] 返回",
            ],
        )
    )


def render_system_settings(console: Console) -> None:
    console.print(
        _input_page(
            "🎭 会话预设管理",
            ["[c] 查看预设", "[a] 新增预设", "[e] 编辑预设", "[d] 删除预设", "[b] 返回"],
        )
    )


def render_preset_management(console: Console, user: User, presets: list[Preset]) -> None:
    builtins = [item for item in presets if item.is_builtin]
    custom = [item for item in presets if not item.is_builtin]
    rows = ["[ 系统内置 · 只读 ]"]
    rows.extend(
        f"[{index}] {item.name} (内置) - {item.description}"
        f"{'  [默认]' if item.id == user.default_preset_id else ''}"
        for index, item in enumerate(builtins, 1)
    )
    rows.extend(["", "[ 我的自定义预设 ]"])
    offset = len(builtins)
    rows.extend(
        [
            f"[{index}] {item.name} - {item.description}"
            f"{'  [默认]' if item.id == user.default_preset_id else ''}"
            for index, item in enumerate(custom, offset + 1)
        ]
        or ["暂无自定义预设。"]
    )
    rows.extend(
        [
            "",
            "[c] 查看预设",
            "[a] 新增自定义预设",
            "[e] 编辑自定义预设",
            "[d] 删除自定义预设",
            "[s] 设为默认会话预设",
            "[b] 返回主菜单",
        ]
    )
    console.print(
        _input_page(
            f"🎭 会话预设管理（当前用户：{user.username}）",
            rows,
        )
    )


def render_preset_form(console: Console, title: str) -> None:
    console.print(_block(title, []))


def render_preset_confirmation(
    console: Console, name: str, description: str, system_prompt: str
) -> None:
    preview = system_prompt[:160] + ("……" if len(system_prompt) > 160 else "")
    console.print(
        _block(
            "📋 确认新增预设",
            [
                f"名称: {name}",
                f"描述: {description or '—'}",
                "Prompt 预览:",
                preview,
                "",
                "[s] 保存    [e] 返回编辑    [b] 取消",
            ],
        )
    )


def render_preset_detail(console: Console, preset: Preset, owner: str) -> None:
    console.print(
        _block(
            f"📋 预设详情：{preset.name}",
            [
                f"名称: {preset.name}",
                f"描述: {preset.description or '—'}",
                f"类型: {'系统内置 · 只读' if preset.is_builtin else '自定义'}",
                f"归属: {owner}",
                "System Prompt:",
                preset.system_prompt,
            ],
        )
    )


def render_export_menu(console: Console, user: User | None = None) -> None:
    console.print(
        _block(
            f"📤 导出会话（当前用户：{user.username}）" if user else "📤 导出会话",
            ["[1] 从历史会话选择导出", "[2] 导出当前用户全部会话", "[b] 返回主菜单"],
        )
    )


def render_user_management(console: Console, user: User, session_count: int) -> None:
    console.print(
        _input_page(
            "👤 用户管理",
            [
                "[ 当前账户信息 ]",
                f"当前用户: {user.username}",
                f"会话数量: {session_count} 个",
                "",
                "[1] 切换用户",
                "[2] 创建新用户",
                "[3] 删除用户",
                "[b] 返回",
            ],
        )
    )


def render_user_switch(console: Console, users: list[User]) -> None:
    rows = [f"[{i}] {u.username}\n    默认模型: {u.default_model}" for i, u in enumerate(users, 1)]
    console.print(_input_page("🔄 切换用户", rows))


def render_rename_session_prompt(console: Console, session: Session) -> None:
    console.print(_input_page("✏️ 重命名会话", [f"当前标题: {session.title}"]))


def render_delete_session_confirm(
    console: Console, session: Session, preset_name: str = "—"
) -> None:
    console.print(MINOR)
    console.print(
        f"  ⚠️ 即将删除“{session.title}”及其全部消息。\n"
        f"  配置: {session.model_name} · {preset_name}\n"
        "  确认删除需输入大写 DELETE。"
    )


def render_delete_user_confirm(console: Console, user: User) -> None:
    console.print(
        _input_page(
            "⚠️ 删除用户确认",
            [
                f"即将删除用户: {user.username}",
                "此操作会删除该用户的全部会话、消息和个人设置，且无法恢复。",
                f"输入大写 DELETE {user.username.upper()} 确认，直接回车取消。",
            ],
        )
    )


def render_help_panel(console: Console) -> None:
    rows = [
        "/menu     - 返回主菜单",
        "/model    - 切换模型",
        "/preset   - 切换会话预设",
        "/new      - 新建聊天",
        "/history  - 查看历史会话",
        "/rename   - 重命名当前会话",
        "/delete   - 删除当前会话（二次确认）",
        "/export   - 导出当前会话",
        "/stats    - 查看当前会话 Token 统计",
        "/clear    - 清空终端显示，不删除会话数据",
        "/help     - 显示命令帮助",
        "/quit     - 退出程序",
    ]
    console.print(_input_page("🛠️ 可用命令", rows))


def format_preset_name(preset: Preset | None) -> str:
    if preset is None:
        return "不使用预设"
    return f"{preset.name} ({'内置' if preset.is_builtin else '自定义'})"


def render_exit_screen(console: Console, username: str | None = None) -> None:
    message = f"👋 欢迎下次再来，{username}！" if username else "👋 欢迎下次再来！"
    console.print(
        "\n".join(
            [
                MAJOR,
                "                  LANG-CHAIN",
                "                   CHAT-BOT",
                MAJOR,
                f"  {message}",
                MINOR,
            ]
        )
    )
