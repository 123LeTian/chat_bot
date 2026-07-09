"""会话管理器。"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import AsyncIterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from src.models.schemas import Message, Session, TokenStats, User
from src.storage.base import StorageBackend

PROJECT_ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def _export_base_dir(config: Mapping[str, Any] | None) -> Path:
    base_dir = "data/users"
    if config:
        export_config = config.get("export", {})
        if isinstance(export_config, Mapping):
            configured = export_config.get("base_dir")
            if isinstance(configured, str) and configured:
                base_dir = configured
    path = Path(base_dir)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _safe_filename_part(value: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value).strip().strip(".")
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned[:80] or "session"


class SessionManager:
    """管理当前用户的会话、消息、搜索、导出和 token 统计。"""

    def __init__(self, storage: StorageBackend, config: Mapping[str, Any] | None = None) -> None:
        self.storage = storage
        self.config = config or {}
        self.current_user: User | None = None
        self.export_base_dir = _export_base_dir(self.config)

    def set_current_user(self, user: User | None) -> None:
        self.current_user = user

    def require_current_user(self) -> User:
        if self.current_user is None:
            raise ValueError("当前未选择用户")
        return self.current_user

    async def create_session(
        self,
        title: str = "新会话",
        model_name: str | None = None,
        preset_id: str | None = None,
    ) -> Session:
        user = self.require_current_user()
        return await self.storage.create_session(
            Session(
                user_id=user.id,
                title=title,
                model_name=model_name or user.default_model,
                preset_id=preset_id,
            )
        )

    async def get_session(self, session_id: str) -> Session:
        return await self._get_owned_session(session_id)

    async def list_sessions(self) -> list[Session]:
        user = self.require_current_user()
        return await self.storage.list_sessions(user.id)

    async def list_messages(self, session_id: str) -> list[Message]:
        await self._get_owned_session(session_id)
        return await self.storage.list_messages(session_id)

    async def rename_session(self, session_id: str, title: str) -> Session:
        await self._get_owned_session(session_id)
        return await self.storage.rename_session(session_id, title)

    async def switch_session_model(self, session_id: str, model_name: str) -> Session:
        if not model_name.strip():
            raise ValueError("模型名称不能为空")
        await self._get_owned_session(session_id)
        return await self.storage.update_session_model(session_id, model_name)

    async def delete_session(self, session_id: str, *, confirm: bool = False) -> None:
        if not confirm:
            raise ValueError("删除会话必须传入 confirm=True")
        await self._get_owned_session(session_id)
        await self.storage.delete_session(session_id)

    async def save_user_message_before_llm(
        self,
        session_id: str,
        content: str,
        *,
        prompt_tokens: int = 0,
    ) -> Message:
        session = await self._get_owned_session(session_id)
        existing_messages = await self.storage.list_messages(session_id)
        message = await self.storage.add_message(
            Message(
                session_id=session_id,
                role="human",
                content=content,
                prompt_tokens=prompt_tokens,
            )
        )

        # C6 的关键点：用户消息先落库；标题更新失败也不能回滚消息。
        if not any(item.role == "human" for item in existing_messages):
            title = content.strip()[:30] or session.title
            await self.storage.rename_session(session.id, title)
        return message

    async def save_ai_message_after_stream(
        self,
        session_id: str,
        content: str,
        *,
        completion_tokens: int = 0,
    ) -> Message:
        await self._get_owned_session(session_id)
        return await self.storage.add_message(
            Message(
                session_id=session_id,
                role="ai",
                content=content,
                completion_tokens=completion_tokens,
            )
        )

    async def collect_ai_stream_and_save(
        self,
        session_id: str,
        chunks: AsyncIterable[str],
        *,
        completion_tokens: int = 0,
    ) -> Message:
        collected: list[str] = []
        try:
            async for chunk in chunks:
                collected.append(chunk)
        except Exception:
            logger.exception("AI 流式回复失败，已保留用户消息。session_id=%s", session_id)
            raise
        return await self.save_ai_message_after_stream(
            session_id,
            "".join(collected),
            completion_tokens=completion_tokens,
        )

    async def run_llm_turn_with_persistence(
        self,
        session_id: str,
        user_content: str,
        chunks: AsyncIterable[str],
        *,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
    ) -> Message:
        await self.save_user_message_before_llm(
            session_id,
            user_content,
            prompt_tokens=prompt_tokens,
        )
        return await self.collect_ai_stream_and_save(
            session_id,
            chunks,
            completion_tokens=completion_tokens,
        )

    async def search_messages(self, keyword: str) -> list[Message]:
        user = self.require_current_user()
        return await self.storage.search_messages(user.id, keyword)

    async def update_session_tokens(
        self,
        session_id: str,
        *,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> TokenStats:
        await self._get_owned_session(session_id)
        return await self.storage.update_session_tokens(
            session_id,
            prompt_tokens,
            completion_tokens,
        )

    async def get_session_token_stats(self, session_id: str) -> TokenStats:
        await self._get_owned_session(session_id)
        return await self.storage.get_session_token_stats(session_id)

    async def export_session_markdown(self, session_id: str) -> Path:
        user = self.require_current_user()
        session = await self._get_owned_session(session_id)
        messages = await self.storage.list_messages(session_id)
        date_text = datetime.now().strftime("%Y%m%d")
        filename = f"{_safe_filename_part(session.title)}_{date_text}_{session.id[:8]}.md"
        export_dir = self.export_base_dir / _safe_filename_part(user.username) / "exports"
        export_path = export_dir / filename
        markdown = self._build_markdown(session, messages)
        await asyncio.to_thread(self._write_text, export_path, markdown)
        return export_path

    async def _get_owned_session(self, session_id: str) -> Session:
        user = self.require_current_user()
        session = await self.storage.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        if session.user_id != user.id:
            raise ValueError("不能访问其他用户的会话")
        return session

    def _build_markdown(self, session: Session, messages: list[Message]) -> str:
        lines = [
            f"# {session.title}",
            "",
            f"- Session ID: `{session.id}`",
            f"- Model: `{session.model_name}`",
            f"- Prompt Tokens: {session.total_prompt_tokens}",
            f"- Completion Tokens: {session.total_completion_tokens}",
            "",
        ]
        for message in messages:
            role = {"human": "User", "ai": "Assistant", "system": "System"}[message.role]
            lines.extend([f"## {role}", "", message.content, ""])
        return "\n".join(lines)

    def _write_text(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
