"""TUI 菜单命令路由。"""

from __future__ import annotations

from dataclasses import dataclass

from rich.console import Console

from src.models.schemas import User
from src.ui.tui.widgets import build_main_menu_table


@dataclass(frozen=True)
class MenuCommand:
    key: str
    action: str
    label: str


MAIN_MENU_COMMANDS: tuple[MenuCommand, ...] = (
    MenuCommand("1", "new_chat", "新建会话"),
    MenuCommand("2", "history", "历史会话"),
    MenuCommand("3", "users", "用户管理"),
    MenuCommand("4", "presets", "预设管理"),
    MenuCommand("5", "search", "搜索消息"),
    MenuCommand("6", "export", "导出会话"),
    MenuCommand("7", "settings", "设置"),
    MenuCommand("q", "quit", "退出"),
)

PRESET_MENU_COMMANDS: dict[str, str] = {
    "1": "list",
    "2": "create",
    "3": "edit",
    "4": "delete",
    "b": "back",
}

USER_MENU_COMMANDS: dict[str, str] = {
    "1": "choose",
    "2": "create",
    "3": "delete",
    "b": "back",
}


def normalize_command(command: str) -> str:
    return command.strip().lower()


def route_main_menu_command(command: str) -> str:
    normalized = normalize_command(command)
    aliases = {"exit": "q", "quit": "q"}
    normalized = aliases.get(normalized, normalized)
    for item in MAIN_MENU_COMMANDS:
        if item.key == normalized:
            return item.action
    return "unknown"


def route_preset_menu_command(command: str) -> str:
    return PRESET_MENU_COMMANDS.get(normalize_command(command), "unknown")


def route_user_menu_command(command: str) -> str:
    return USER_MENU_COMMANDS.get(normalize_command(command), "unknown")


def render_main_menu(console: Console, current_user: User | None) -> None:
    console.print(build_main_menu_table(current_user))
