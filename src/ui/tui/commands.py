"""TUI 聊天命令解析与路由。

所有命令以 / 开头，不会被发送给 LLM。
"""

from __future__ import annotations

from dataclasses import dataclass

from src.compat import StrEnum


class CommandResult(StrEnum):
    STAY = "stay"
    RETURN_CHAT = "return_chat"
    EXIT_CHAT_TO_MENU = "exit_chat"
    EXIT_APP = "exit_app"


@dataclass(frozen=True)
class ChatCommand:
    """解析后的聊天命令。"""

    name: str
    args: str = ""


# 命令名 → 描述
COMMAND_HELP: dict[str, str] = {
    "menu": "返回主菜单",
    "new": "新建聊天",
    "history": "打开历史会话",
    "rename": "重命名当前会话",
    "delete": "删除当前会话",
    "export": "导出当前会话",
    "stats": "查看当前会话 Token 统计",
    "model": "切换当前会话模型",
    "preset": "切换当前会话预设",
    "clear": "清空屏幕但不删除会话",
    "quit": "退出应用",
    "help": "显示帮助",
}


def parse_chat_command(text: str) -> ChatCommand | None:
    """解析聊天命令。

    如果文本以 / 开头，解析为命令；否则返回 None（视为普通消息）。

    >>> parse_chat_command("/menu")
    ChatCommand(name='menu', args='')
    >>> parse_chat_command("/model gpt-4.1")
    ChatCommand(name='model', args='gpt-4.1')
    >>> parse_chat_command("hello")
    None
    """
    stripped = text.strip()
    if not stripped.startswith("/"):
        return None

    # 去掉开头的 /
    body = stripped[1:]
    if not body:
        return None

    # 分割命令名和参数
    parts = body.split(maxsplit=1)
    name = parts[0].lower()
    if name == "q":
        name = "quit"
    args = parts[1] if len(parts) > 1 else ""

    return ChatCommand(name=name, args=args)


def is_chat_command(text: str) -> bool:
    """判断文本是否为聊天命令。"""
    return parse_chat_command(text) is not None


def command_requires_session(name: str) -> bool:
    """判断命令是否需要当前有活跃会话。"""
    return name in {"rename", "delete", "export", "stats", "model", "preset", "clear"}
