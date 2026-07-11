"""MySQL 异步存储后端。"""

from __future__ import annotations

import os
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

import aiomysql

from src.models.schemas import Message, Preset, Session, TokenStats, User, UserConfig, utc_now
from src.storage.base import StorageBackend


def _dt_to_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def _text_to_dt(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _mysql_config(config: Mapping[str, Any] | None) -> Mapping[str, Any]:
    storage = config.get("storage", {}) if config else {}
    if not isinstance(storage, Mapping):
        return {}
    mysql = storage.get("mysql", {})
    return mysql if isinstance(mysql, Mapping) else {}


def _resolve_env(value: Any) -> Any:
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        return os.getenv(value[2:-1])
    return value


class MySQLBackend(StorageBackend):
    """基于 aiomysql 连接池的存储后端。"""

    def __init__(self, config: Mapping[str, Any] | None = None) -> None:
        mysql = _mysql_config(config)
        self.host = _resolve_env(mysql.get("host")) or "127.0.0.1"
        self.port = int(_resolve_env(mysql.get("port")) or 3306)
        self.user = _resolve_env(mysql.get("user")) or "root"
        self.password = _resolve_env(mysql.get("password"))
        self.database = _resolve_env(mysql.get("database")) or "langchain_chat"
        self._pool: aiomysql.Pool | None = None

    async def initialize(self) -> None:
        if not self.password:
            raise ValueError("MySQL 密码必须来自 .env 或 config，不能硬编码为空值")
        self._pool = await aiomysql.create_pool(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            db=self.database,
            autocommit=False,
            charset="utf8mb4",
        )
        await self._executescript(
            (
                """
                CREATE TABLE IF NOT EXISTS users (
                    id VARCHAR(64) PRIMARY KEY,
                    username VARCHAR(64) NOT NULL UNIQUE,
                    default_model VARCHAR(128) NOT NULL,
                    default_preset_id VARCHAR(64) NULL,
                    created_at VARCHAR(64) NOT NULL,
                    updated_at VARCHAR(64) NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """,
                """
                CREATE TABLE IF NOT EXISTS presets (
                    id VARCHAR(64) PRIMARY KEY,
                    user_id VARCHAR(64) NULL,
                    name VARCHAR(80) NOT NULL,
                    description VARCHAR(500) NOT NULL,
                    system_prompt TEXT NOT NULL,
                    is_builtin BOOLEAN NOT NULL,
                    created_at VARCHAR(64) NOT NULL,
                    updated_at VARCHAR(64) NOT NULL,
                    CONSTRAINT fk_presets_user
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """,
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id VARCHAR(64) PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL,
                    title VARCHAR(200) NOT NULL,
                    model_name VARCHAR(128) NOT NULL,
                    preset_id VARCHAR(64) NULL,
                    total_prompt_tokens INT NOT NULL DEFAULT 0,
                    total_completion_tokens INT NOT NULL DEFAULT 0,
                    created_at VARCHAR(64) NOT NULL,
                    updated_at VARCHAR(64) NOT NULL,
                    CONSTRAINT fk_sessions_user
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    CONSTRAINT fk_sessions_preset
                        FOREIGN KEY (preset_id) REFERENCES presets(id) ON DELETE SET NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """,
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id VARCHAR(64) PRIMARY KEY,
                    session_id VARCHAR(64) NOT NULL,
                    role VARCHAR(16) NOT NULL,
                    content TEXT NOT NULL,
                    prompt_tokens INT NOT NULL DEFAULT 0,
                    completion_tokens INT NOT NULL DEFAULT 0,
                    created_at VARCHAR(64) NOT NULL,
                    CONSTRAINT fk_messages_session
                        FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """,
                """
                CREATE TABLE IF NOT EXISTS user_configs (
                    id VARCHAR(64) PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL,
                    `key` VARCHAR(128) NOT NULL,
                    value TEXT NOT NULL,
                    updated_at VARCHAR(64) NOT NULL,
                    UNIQUE KEY uq_user_configs_user_key (user_id, `key`),
                    CONSTRAINT fk_user_configs_user
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """,
            )
        )

    async def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            await self._pool.wait_closed()
            self._pool = None

    async def create_user(self, user: User) -> User:
        try:
            await self._execute(
                """
                INSERT INTO users (
                    id, username, default_model, default_preset_id, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s)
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
        except aiomysql.IntegrityError as exc:
            raise ValueError(f"用户已存在或外键无效: {user.username}") from exc
        return user

    async def get_user_by_username(self, username: str) -> User | None:
        row = await self._fetchone("SELECT * FROM users WHERE username = %s", (username,))
        return self._row_to_user(row) if row else None

    async def get_user_by_id(self, user_id: str) -> User | None:
        row = await self._fetchone("SELECT * FROM users WHERE id = %s", (user_id,))
        return self._row_to_user(row) if row else None

    async def list_users(self) -> list[User]:
        rows = await self._fetchall("SELECT * FROM users ORDER BY created_at ASC", ())
        return [self._row_to_user(row) for row in rows]

    async def delete_user(self, user_id: str) -> None:
        await self._execute("DELETE FROM users WHERE id = %s", (user_id,))

    async def create_preset(self, preset: Preset) -> Preset:
        try:
            await self._execute(
                """
                INSERT INTO presets (
                    id, user_id, name, description, system_prompt,
                    is_builtin, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    preset.id,
                    preset.user_id,
                    preset.name,
                    preset.description,
                    preset.system_prompt,
                    preset.is_builtin,
                    _dt_to_text(preset.created_at),
                    _dt_to_text(preset.updated_at),
                ),
            )
        except aiomysql.IntegrityError as exc:
            raise ValueError(f"预设无法创建: {preset.name}") from exc
        return preset

    async def get_preset(self, preset_id: str) -> Preset | None:
        row = await self._fetchone("SELECT * FROM presets WHERE id = %s", (preset_id,))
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
                WHERE user_id IS NULL OR user_id = %s
                ORDER BY is_builtin DESC, created_at ASC
                """,
                (user_id,),
            )
        return [self._row_to_preset(row) for row in rows]

    async def update_preset(self, preset: Preset) -> Preset:
        updated = preset.model_copy(update={"updated_at": utc_now()})
        rowcount = await self._execute(
            """
            UPDATE presets
            SET user_id = %s, name = %s, description = %s, system_prompt = %s,
                is_builtin = %s, updated_at = %s
            WHERE id = %s
            """,
            (
                updated.user_id,
                updated.name,
                updated.description,
                updated.system_prompt,
                updated.is_builtin,
                _dt_to_text(updated.updated_at),
                updated.id,
            ),
        )
        if rowcount == 0:
            raise ValueError(f"预设不存在: {preset.id}")
        return updated

    async def delete_preset(self, preset_id: str) -> None:
        await self._execute("DELETE FROM presets WHERE id = %s", (preset_id,))

    async def create_session(self, session: Session) -> Session:
        try:
            await self._execute(
                """
                INSERT INTO sessions (
                    id, user_id, title, model_name, preset_id, total_prompt_tokens,
                    total_completion_tokens, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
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
        except aiomysql.IntegrityError as exc:
            raise ValueError(f"会话无法创建: {session.id}") from exc
        return session

    async def get_session(self, session_id: str) -> Session | None:
        row = await self._fetchone("SELECT * FROM sessions WHERE id = %s", (session_id,))
        return self._row_to_session(row) if row else None

    async def list_sessions(self, user_id: str) -> list[Session]:
        rows = await self._fetchall(
            "SELECT * FROM sessions WHERE user_id = %s ORDER BY updated_at DESC",
            (user_id,),
        )
        return [self._row_to_session(row) for row in rows]

    async def rename_session(self, session_id: str, title: str) -> Session:
        rowcount = await self._execute(
            "UPDATE sessions SET title = %s, updated_at = %s WHERE id = %s",
            (title, _dt_to_text(utc_now()), session_id),
        )
        if rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        session = await self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        return session

    async def update_session_model(self, session_id: str, model_name: str) -> Session:
        rowcount = await self._execute(
            "UPDATE sessions SET model_name = %s, updated_at = %s WHERE id = %s",
            (model_name, _dt_to_text(utc_now()), session_id),
        )
        if rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        session = await self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        return session

    async def update_session_preset(self, session_id: str, preset_id: str | None) -> Session:
        rowcount = await self._execute(
            "UPDATE sessions SET preset_id = %s, updated_at = %s WHERE id = %s",
            (preset_id, _dt_to_text(utc_now()), session_id),
        )
        if rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        session = await self.get_session(session_id)
        if session is None:
            raise ValueError(f"会话不存在: {session_id}")
        return session

    async def delete_session(self, session_id: str) -> None:
        await self._execute("DELETE FROM sessions WHERE id = %s", (session_id,))

    async def add_message(self, message: Message) -> Message:
        try:
            await self._execute(
                """
                INSERT INTO messages (
                    id, session_id, role, content, prompt_tokens, completion_tokens, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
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
            await self._execute(
                "UPDATE sessions SET updated_at = %s WHERE id = %s",
                (_dt_to_text(message.created_at), message.session_id),
            )
        except aiomysql.IntegrityError as exc:
            raise ValueError(f"消息无法创建: {message.id}") from exc
        return message

    async def list_messages(self, session_id: str) -> list[Message]:
        rows = await self._fetchall(
            "SELECT * FROM messages WHERE session_id = %s ORDER BY created_at ASC",
            (session_id,),
        )
        return [self._row_to_message(row) for row in rows]

    async def search_messages(self, user_id: str, keyword: str) -> list[Message]:
        rows = await self._fetchall(
            """
            SELECT messages.*
            FROM messages
            JOIN sessions ON sessions.id = messages.session_id
            WHERE sessions.user_id = %s AND messages.content LIKE %s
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
        rowcount = await self._execute(
            """
            UPDATE sessions
            SET total_prompt_tokens = total_prompt_tokens + %s,
                total_completion_tokens = total_completion_tokens + %s,
                updated_at = %s
            WHERE id = %s
            """,
            (prompt_tokens, completion_tokens, _dt_to_text(utc_now()), session_id),
        )
        if rowcount == 0:
            raise ValueError(f"会话不存在: {session_id}")
        return await self.get_session_token_stats(session_id)

    async def get_session_token_stats(self, session_id: str) -> TokenStats:
        row = await self._fetchone(
            """
            SELECT id, total_prompt_tokens, total_completion_tokens
            FROM sessions
            WHERE id = %s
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
            "SELECT * FROM user_configs WHERE user_id = %s AND `key` = %s",
            (user_id, key),
        )
        return self._row_to_user_config(row) if row else None

    async def set_user_config(self, config: UserConfig) -> UserConfig:
        updated = config.model_copy(update={"updated_at": utc_now()})
        try:
            await self._execute(
                """
                INSERT INTO user_configs (id, user_id, `key`, value, updated_at)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    id = VALUES(id),
                    value = VALUES(value),
                    updated_at = VALUES(updated_at)
                """,
                (
                    updated.id,
                    updated.user_id,
                    updated.key,
                    updated.value,
                    _dt_to_text(updated.updated_at),
                ),
            )
        except aiomysql.IntegrityError as exc:
            raise ValueError(f"用户配置无法写入: {config.key}") from exc
        saved = await self.get_user_config(config.user_id, config.key)
        if saved is None:
            raise ValueError(f"用户配置无法写入: {config.key}")
        return saved

    def _pool_required(self) -> aiomysql.Pool:
        if self._pool is None:
            raise RuntimeError("MySQLBackend 尚未 initialize")
        return self._pool

    async def _executescript(self, statements: tuple[str, ...]) -> None:
        pool = self._pool_required()
        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                for statement in statements:
                    await cursor.execute(statement)
            await conn.commit()

    async def _execute(self, sql: str, params: tuple[Any, ...]) -> int:
        pool = self._pool_required()
        async with pool.acquire() as conn:
            async with conn.cursor() as cursor:
                await cursor.execute(sql, params)
                rowcount = cursor.rowcount
            await conn.commit()
        return rowcount

    async def _fetchone(self, sql: str, params: tuple[Any, ...]) -> dict[str, Any] | None:
        pool = self._pool_required()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute(sql, params)
                return await cursor.fetchone()

    async def _fetchall(self, sql: str, params: tuple[Any, ...]) -> list[dict[str, Any]]:
        pool = self._pool_required()
        async with pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                await cursor.execute(sql, params)
                return list(await cursor.fetchall())

    def _row_to_user(self, row: Mapping[str, Any]) -> User:
        return User(
            id=row["id"],
            username=row["username"],
            default_model=row["default_model"],
            default_preset_id=row["default_preset_id"],
            created_at=_text_to_dt(row["created_at"]),
            updated_at=_text_to_dt(row["updated_at"]),
        )

    def _row_to_preset(self, row: Mapping[str, Any]) -> Preset:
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

    def _row_to_session(self, row: Mapping[str, Any]) -> Session:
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

    def _row_to_message(self, row: Mapping[str, Any]) -> Message:
        return Message(
            id=row["id"],
            session_id=row["session_id"],
            role=row["role"],
            content=row["content"],
            prompt_tokens=row["prompt_tokens"],
            completion_tokens=row["completion_tokens"],
            created_at=_text_to_dt(row["created_at"]),
        )

    def _row_to_user_config(self, row: Mapping[str, Any]) -> UserConfig:
        return UserConfig(
            id=row["id"],
            user_id=row["user_id"],
            key=row["key"],
            value=row["value"],
            updated_at=_text_to_dt(row["updated_at"]),
        )
