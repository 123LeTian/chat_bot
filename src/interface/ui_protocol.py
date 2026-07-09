"""H1 unified UI protocol.

TUI is the current implementation. A future WebUI should adapt HTTP or
WebSocket events to this same async protocol without changing core managers.
Step 8 reserves that boundary only and does not introduce any web framework.
"""

from __future__ import annotations

from collections.abc import AsyncIterable
from typing import Protocol, runtime_checkable

from src.core.chat_engine import ChatStreamEvent
from src.models.schemas import Preset, Session, User


@runtime_checkable
class UIProtocol(Protocol):
    """Async interaction abilities shared by TUI and future WebUI adapters."""

    async def start(self) -> None:
        """Start the UI event loop."""

    async def show_main_menu(self) -> str:
        """Show the main menu and return the selected command."""

    async def show_chat(self, session: Session) -> None:
        """Show a chat session."""

    async def choose_user(self) -> User | None:
        """Choose or create the current user."""

    async def choose_session(self) -> Session | None:
        """Choose a session for the current user."""

    async def choose_preset(self) -> Preset | None:
        """Choose a preset; None means no preset."""

    async def render_stream(self, events: AsyncIterable[ChatStreamEvent]) -> str:
        """Render ChatEngine stream events and return the full AI response."""

    async def show_error(self, message: str) -> None:
        """Show an error message."""
