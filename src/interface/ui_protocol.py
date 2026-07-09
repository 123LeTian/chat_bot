"""统一 UI 协议。

TUI 是当前实现，后续 WebUI 可以按同一协议适配业务层。
"""

from __future__ import annotations

from collections.abc import AsyncIterable
from typing import Protocol, runtime_checkable

from src.core.chat_engine import ChatStreamEvent
from src.models.schemas import Preset, Session, User


@runtime_checkable
class UIProtocol(Protocol):
    """所有 UI 实现需要提供的异步交互能力。"""

    async def start(self) -> None:
        """启动 UI 主循环。"""

    async def show_main_menu(self) -> str:
        """展示主菜单并返回用户选择。"""

    async def show_chat(self, session: Session) -> None:
        """展示指定会话的聊天界面。"""

    async def choose_user(self) -> User | None:
        """选择或创建当前用户。"""

    async def choose_session(self) -> Session | None:
        """选择当前用户的历史会话。"""

    async def choose_preset(self) -> Preset | None:
        """选择会话预设，None 表示不使用预设。"""

    async def render_stream(self, events: AsyncIterable[ChatStreamEvent]) -> str:
        """渲染 ChatEngine 流式事件并返回完整 AI 回复。"""

    async def show_error(self, message: str) -> None:
        """展示错误信息。"""
