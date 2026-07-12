"""会话管理器。"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import AsyncIterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from src.core.logging_manager import StructuredLogger
from src.models.schemas import Message, Session, TokenStats, User
from src.storage.base import StorageBackend

PROJECT_ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SearchResult:
    """当前用户消息搜索结果。"""

    content: str
    session_id: str
    session_title: str
    message_role: str
    created_at: datetime


@dataclass(frozen=True)
class UserStatistics:
    """当前用户会话、消息和 token 汇总统计。"""

    user_id: str
    session_count: int
    message_count: int
    total_prompt_tokens: int
    total_completion_tokens: int

    @property
    def total_tokens(self) -> int:
        return self.total_prompt_tokens + self.total_completion_tokens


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

    def __init__(
        self,
        storage: StorageBackend,
        config: Mapping[str, Any] | None = None,
        logger: StructuredLogger | None = None,
    ) -> None:
        self.storage = storage
        self.config = config or {}
        self.logger = logger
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
        session = await self.storage.create_session(
            Session(
                user_id=user.id,
                title=title,
                model_name=model_name or user.default_model,
                preset_id=preset_id,
            )
        )
        await self._log("session_created", "会话已创建", user_id=user.id, session_id=session.id)
        return session

    async def get_session(self, session_id: str) -> Session:
        session = await self._get_owned_session(session_id)
        await self._log(
            "session_loaded",
            "会话已加载",
            user_id=self.require_current_user().id,
            session_id=session.id,
        )
        return session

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

    async def update_session_preset(self, session_id: str, preset_id: str | None) -> Session:
        await self._get_owned_session(session_id)
        if preset_id is not None:
            preset = await self.storage.get_preset(preset_id)
            if preset is None:
                raise ValueError(f"预设不存在: {preset_id}")
            user = self.require_current_user()
            if not preset.is_builtin and preset.user_id != user.id:
                raise ValueError("不能使用其他用户的预设")
        return await self.storage.update_session_preset(session_id, preset_id)

    async def delete_session(self, session_id: str, *, confirm: bool = False) -> None:
        if not confirm:
            raise ValueError("删除会话必须传入 confirm=True")
        session = await self._get_owned_session(session_id)
        await self.storage.delete_session(session_id)
        await self._log(
            "session_deleted", "会话已删除", user_id=session.user_id, session_id=session_id
        )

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
        await self._log(
            "message_saved",
            "用户消息已保存",
            user_id=session.user_id,
            session_id=session_id,
            role="human",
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
        session = await self._get_owned_session(session_id)
        message = await self.storage.add_message(
            Message(
                session_id=session_id,
                role="ai",
                content=content,
                completion_tokens=completion_tokens,
            )
        )
        await self._log(
            "message_saved",
            "AI 消息已保存",
            user_id=session.user_id,
            session_id=session_id,
            role="ai",
        )
        return message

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
            await self._log(
                "llm_call_failed",
                "AI 流式回复失败，已保留用户消息",
                level="ERROR",
                session_id=session_id,
                error="stream_failed",
            )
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

    async def search_messages(self, keyword: str) -> list[SearchResult]:
        user = self.require_current_user()
        messages = await self.storage.search_messages(user.id, keyword)
        sessions = await self.storage.list_sessions(user.id)
        session_titles = {session.id: session.title for session in sessions}
        return [
            SearchResult(
                content=message.content,
                session_id=message.session_id,
                session_title=session_titles.get(message.session_id, "未知会话"),
                message_role=message.role,
                created_at=message.created_at,
            )
            for message in messages
        ]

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

    async def get_current_user_statistics(self) -> UserStatistics:
        user = self.require_current_user()
        sessions = await self.storage.list_sessions(user.id)
        message_count = 0
        for session in sessions:
            message_count += len(await self.storage.list_messages(session.id))
        return UserStatistics(
            user_id=user.id,
            session_count=len(sessions),
            message_count=message_count,
            total_prompt_tokens=sum(session.total_prompt_tokens for session in sessions),
            total_completion_tokens=sum(session.total_completion_tokens for session in sessions),
        )

    async def export_session_markdown(self, session_id: str) -> Path:
        user = self.require_current_user()
        session = await self._get_owned_session(session_id)
        messages = await self.storage.list_messages(session_id)
        preset_name = "不使用预设"
        if session.preset_id is not None:
            preset = await self.storage.get_preset(session.preset_id)
            preset_name = preset.name if preset is not None else "预设不存在"
        date_text = datetime.now().strftime("%Y%m%d")
        filename = f"{_safe_filename_part(session.title)}_{date_text}_{session.id[:8]}.md"
        export_dir = self.export_base_dir / _safe_filename_part(user.username) / "exports"
        export_path = export_dir / filename
        markdown = self._build_markdown(session, messages, preset_name)
        await asyncio.to_thread(self._write_text, export_path, markdown)
        await self._log(
            "export_created",
            "会话 Markdown 已导出",
            user_id=user.id,
            session_id=session_id,
            export_path=str(export_path),
        )
        return export_path

    async def _get_owned_session(self, session_id: str) -> Session:
        user = self.require_current_user()
        session = await self.storage.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        if session.user_id != user.id:
            raise ValueError("不能访问其他用户的会话")
        return session

    def _build_markdown(
        self,
        session: Session,
        messages: list[Message],
        preset_name: str = "不使用预设",
    ) -> str:
        lines = [
            f"# {session.title}",
            "",
            f"- Session ID: `{session.id}`",
            f"- Model: `{session.model_name}`",
            f"- Preset: {preset_name}",
            f"- Created At: {session.created_at.isoformat()}",
            f"- Message Count: {len(messages)}",
            f"- Prompt Tokens: {session.total_prompt_tokens}",
            f"- Completion Tokens: {session.total_completion_tokens}",
            f"- Total Tokens: {session.total_prompt_tokens + session.total_completion_tokens}",
            "",
        ]
        for message in messages:
            role = {"human": "User", "ai": "Assistant", "system": "System"}[message.role]
            lines.extend(
                [
                    f"## {role}",
                    "",
                    f"- Time: {message.created_at.isoformat()}",
                    f"- Prompt Tokens: {message.prompt_tokens}",
                    f"- Completion Tokens: {message.completion_tokens}",
                    "",
                    message.content,
                    "",
                ]
            )
        return "\n".join(lines)

    def _write_text(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    async def _log(self, event: str, message: str, **fields: object) -> None:
        if self.logger is not None:
            await self.logger.log_event(event, message, **fields)
