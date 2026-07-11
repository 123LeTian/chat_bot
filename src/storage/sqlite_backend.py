"""SQLite 异步存储后端。"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import aiosqlite

from src.models.schemas import Message, Preset, Session, TokenStats, User, UserConfig, utc_now
from src.storage.base import StorageBackend


def _dt_to_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def _text_to_dt(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _sqlite_config(config: Mapping[str, Any] | None) -> Mapping[str, Any]:
    storage = config.get("storage", {}) if config else {}
    if not isinstance(storage, Mapping):
        return {}
    sqlite = storage.get("sqlite", {})
    return sqlite if isinstance(sqlite, Mapping) else {}


class SQLiteBackend(StorageBackend):
    """基于 aiosqlite 的默认持久化后端。"""

    def __init__(
        self,
        config: Mapping[str, Any] | None = None,
        db_path: str | Path | None = None,
    ) -> None:
        sqlite = _sqlite_config(config)
        configured_path = sqlite.get("path", "data/sqlite/app.db")
        self.db_path = Path(db_path or configured_path)
        self._conn: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute("PRAGMA foreign_keys = ON")
        await self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                default_model TEXT NOT NULL,
                default_preset_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS presets (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                system_prompt TEXT NOT NULL,
                is_builtin INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                model_name TEXT NOT NULL,
                preset_id TEXT,
                total_prompt_tokens INTEGER NOT NULL DEFAULT 0,
                total_completion_tokens INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (preset_id) REFERENCES presets(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                prompt_tokens INTEGER NOT NULL DEFAULT 0,
                completion_tokens INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_configs (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE (user_id, key),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    def _connection(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("SQLiteBackend 尚未 initialize")
        return self._conn

    async def create_user(self, user: User) -> User:
        conn = self._connection()
        try:
            await conn.execute(
                """
                INSERT INTO users (
                    id, username, default_model, default_preset_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    user.id,
                    user.username,
                    user.default_model,
                    user.default_preset_id,
                    _dt_to_text(user.created_at),
                    _dt_to_text(user.updated_at),
                ),
            )
            await conn.commit()
        except aiosqlite.IntegrityError as exc:
            raise ValueError(f"用户已存在或外键无效: {user.username}") from exc
        return user

    async def get_user_by_username(self, username: str) -> User | None:
        row = await self._fetchone("SELECT * FROM users WHERE username = ?", (username,))
        return self._row_to_user(row) if row else None

    async def get_user_by_id(self, user_id: str) -> User | None:
        row = await self._fetchone("SELECT * FROM users WHERE id = ?", (user_id,))
        return self._row_to_user(row) if row else None

    async def list_users(self) -> list[User]:
        rows = await self._fetchall("SELECT * FROM users ORDER BY created_at ASC", ())
        return [self._row_to_user(row) for row in rows]

    async def delete_user(self, user_id: str) -> None:
        conn = self._connection()
        await conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        await conn.commit()

    async def create_preset(self, preset: Preset) -> Preset:
        conn = self._connection()
        try:
            await conn.execute(
                """
                INSERT INTO presets (
                    id, user_id, name, description, system_prompt,
                    is_builtin, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    preset.id,
                    preset.user_id,
                    preset.name,
                    preset.description,
                    preset.system_prompt,
                    int(preset.is_builtin),
                    _dt_to_text(preset.created_at),
                    _dt_to_text(preset.updated_at),
                ),
            )
            await conn.commit()
        except aiosqlite.IntegrityError as exc:
            raise ValueError(f"预设无法创建: {preset.name}") from exc
        return preset

    async def get_preset(self, preset_id: str) -> Preset | None:
        row = await self._fetchone("SELECT * FROM presets WHERE id = ?", (preset_id,))
        return self._row_to_preset(row) if row else None

    async def list_presets(self, user_id: str | None = None) -> list[Preset]:
        if user_id is None:
            rows = await self._fetchall(
                """
                SELECT * FROM presets
                WHERE user_id IS NULL
                ORDER BY is_builtin DESC, created_at ASC
                """,
                (),
            )
        else:
            rows = await self._fetchall(
                """
                SELECT * FROM presets
                WHERE user_id IS NULL OR user_id = ?
                ORDER BY is_builtin DESC, created_at ASC
                """,
                (user_id,),
            )
        return [self._row_to_preset(row) for row in rows]

    async def update_preset(self, preset: Preset) -> Preset:
        conn = self._connection()
        updated = preset.model_copy(update={"updated_at": utc_now()})
        cursor = await conn.execute(
            """
            UPDATE presets
            SET user_id = ?, name = ?, description = ?,
                system_prompt = ?, is_builtin = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                updated.user_id,
                updated.name,
                updated.description,
                updated.system_prompt,
                int(updated.is_builtin),
                _dt_to_text(updated.updated_at),
                updated.id,
            ),
        )
        await conn.commit()
        if cursor.rowcount == 0:
            raise ValueError(f"预设不存在: {preset.id}")
        return updated

    async def delete_preset(self, preset_id: str) -> None:
        conn = self._connection()
        await conn.execute("DELETE FROM presets WHERE id = ?", (preset_id,))
        await conn.commit()

    async def create_session(self, session: Session) -> Session:
        conn = self._connection()
        try:
            await conn.execute(
                """
                INSERT INTO sessions (
                    id, user_id, title, model_name, preset_id, total_prompt_tokens,
                    total_completion_tokens, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session.id,
                    session.user_id,
                    session.title,
                    session.model_name,
                    session.preset_id,
                    session.total_prompt_tokens,
                    session.total_completion_tokens,
                    _dt_to_text(session.created_at),
                    _dt_to_text(session.updated_at),
                ),
            )
            await conn.commit()
        except aiosqlite.IntegrityError as exc:
            raise ValueError(f"会话无法创建: {session.id}") from exc
        return session

    async def get_session(self, session_id: str) -> Session | None:
        row = await self._fetchone("SELECT * FROM sessions WHERE id = ?", (session_id,))
        return self._row_to_session(row) if row else None

    async def list_sessions(self, user_id: str) -> list[Session]:
        rows = await self._fetchall(
            "SELECT * FROM sessions WHERE user_id = ? ORDER BY updated_at DESC",
            (user_id,),
        )
        return [self._row_to_session(row) for row in rows]

    async def rename_session(self, session_id: str, title: str) -> Session:
        conn = self._connection()
        updated_at = utc_now()
        cursor = await conn.execute(
            "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
            (title, _dt_to_text(updated_at), session_id),
        )
        await conn.commit()
        if cursor.rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        session = await self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        return session

    async def update_session_model(self, session_id: str, model_name: str) -> Session:
        conn = self._connection()
        updated_at = utc_now()
        cursor = await conn.execute(
            "UPDATE sessions SET model_name = ?, updated_at = ? WHERE id = ?",
            (model_name, _dt_to_text(updated_at), session_id),
        )
        await conn.commit()
        if cursor.rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        session = await self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        return session

    async def update_session_preset(self, session_id: str, preset_id: str | None) -> Session:
        conn = self._connection()
        updated_at = utc_now()
        cursor = await conn.execute(
            "UPDATE sessions SET preset_id = ?, updated_at = ? WHERE id = ?",
            (preset_id, _dt_to_text(updated_at), session_id),
        )
        await conn.commit()
        if cursor.rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        session = await self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        return session

    async def delete_session(self, session_id: str) -> None:
        conn = self._connection()
        await conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        await conn.commit()

    async def add_message(self, message: Message) -> Message:
        conn = self._connection()
        try:
            await conn.execute(
                """
                INSERT INTO messages (
                    id, session_id, role, content, prompt_tokens, completion_tokens, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message.id,
                    message.session_id,
                    message.role,
                    message.content,
                    message.prompt_tokens,
                    message.completion_tokens,
                    _dt_to_text(message.created_at),
                ),
            )
            await conn.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (_dt_to_text(message.created_at), message.session_id),
            )
            await conn.commit()
        except aiosqlite.IntegrityError as exc:
            raise ValueError(f"消息无法创建: {message.id}") from exc
        return message

    async def list_messages(self, session_id: str) -> list[Message]:
        rows = await self._fetchall(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC",
            (session_id,),
        )
        return [self._row_to_message(row) for row in rows]

    async def search_messages(self, user_id: str, keyword: str) -> list[Message]:
        rows = await self._fetchall(
            """
            SELECT messages.*
            FROM messages
            JOIN sessions ON sessions.id = messages.session_id
            WHERE sessions.user_id = ? AND messages.content LIKE ?
            ORDER BY messages.created_at ASC
            """,
            (user_id, f"%{keyword}%"),
        )
        return [self._row_to_message(row) for row in rows]

    async def update_session_tokens(
        self,
        session_id: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> TokenStats:
        conn = self._connection()
        cursor = await conn.execute(
            """
            UPDATE sessions
            SET total_prompt_tokens = total_prompt_tokens + ?,
                total_completion_tokens = total_completion_tokens + ?,
                updated_at = ?
            WHERE id = ?
            """,
            (prompt_tokens, completion_tokens, _dt_to_text(utc_now()), session_id),
        )
        await conn.commit()
        if cursor.rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        return await self.get_session_token_stats(session_id)

    async def get_session_token_stats(self, session_id: str) -> TokenStats:
        row = await self._fetchone(
            """
            SELECT id, total_prompt_tokens, total_completion_tokens
            FROM sessions
            WHERE id = ?
            """,
            (session_id,),
        )
        if row is None:
            return TokenStats(session_id=session_id)
        return TokenStats(
            session_id=row["id"],
            total_prompt_tokens=row["total_prompt_tokens"],
            total_completion_tokens=row["total_completion_tokens"],
        )

    async def get_user_config(self, user_id: str, key: str) -> UserConfig | None:
        row = await self._fetchone(
            "SELECT * FROM user_configs WHERE user_id = ? AND key = ?",
            (user_id, key),
        )
        return self._row_to_user_config(row) if row else None

    async def set_user_config(self, config: UserConfig) -> UserConfig:
        conn = self._connection()
        updated = config.model_copy(update={"updated_at": utc_now()})
        try:
            await conn.execute(
                """
                INSERT INTO user_configs (id, user_id, key, value, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                """,
                (
                    updated.id,
                    updated.user_id,
                    updated.key,
                    updated.value,
                    _dt_to_text(updated.updated_at),
                ),
            )
            await conn.commit()
        except aiosqlite.IntegrityError as exc:
            raise ValueError(f"用户配置无法写入: {config.key}") from exc
        saved = await self.get_user_config(config.user_id, config.key)
        if saved is None:
            raise ValueError(f"用户配置无法写入: {config.key}")
        return saved

    async def _fetchone(self, sql: str, params: tuple[Any, ...]) -> aiosqlite.Row | None:
        async with self._connection().execute(sql, params) as cursor:
            return await cursor.fetchone()

    async def _fetchall(self, sql: str, params: tuple[Any, ...]) -> list[aiosqlite.Row]:
        async with self._connection().execute(sql, params) as cursor:
            return await cursor.fetchall()

    def _row_to_user(self, row: aiosqlite.Row) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            default_model=row["default_model"],
            default_preset_id=row["default_preset_id"],
            created_at=_text_to_dt(row["created_at"]),
            updated_at=_text_to_dt(row["updated_at"]),
        )

    def _row_to_preset(self, row: aiosqlite.Row) -> Preset:
        return Preset(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            description=row["description"],
            system_prompt=row["system_prompt"],
            is_builtin=bool(row["is_builtin"]),
            created_at=_text_to_dt(row["created_at"]),
            updated_at=_text_to_dt(row["updated_at"]),
        )

    def _row_to_session(self, row: aiosqlite.Row) -> Session:
        return Session(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            model_name=row["model_name"],
            preset_id=row["preset_id"],
            total_prompt_tokens=row["total_prompt_tokens"],
            total_completion_tokens=row["total_completion_tokens"],
            created_at=_text_to_dt(row["created_at"]),
            updated_at=_text_to_dt(row["updated_at"]),
        )

    def _row_to_message(self, row: aiosqlite.Row) -> Message:
        return Message(
            id=row["id"],
            session_id=row["session_id"],
            role=row["role"],
            content=row["content"],
            prompt_tokens=row["prompt_tokens"],
            completion_tokens=row["completion_tokens"],
            created_at=_text_to_dt(row["created_at"]),
        )

    def _row_to_user_config(self, row: aiosqlite.Row) -> UserConfig:
        return UserConfig(
            id=row["id"],
            user_id=row["user_id"],
            key=row["key"],
            value=row["value"],
            updated_at=_text_to_dt(row["updated_at"]),
        )
