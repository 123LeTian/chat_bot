"""JSON 文件存储后端。"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from copy import deepcopy
from pathlib import Path
from typing import Any

from src.models.schemas import Message, Preset, Session, TokenStats, User, UserConfig, utc_now
from src.storage.base import StorageBackend

STORE_KEYS = ("users", "presets", "sessions", "messages", "user_configs")


def _file_config(config: Mapping[str, Any] | None) -> Mapping[str, Any]:
    storage = config.get("storage", {}) if config else {}
    if not isinstance(storage, Mapping):
        return {}
    file_backend = storage.get("file_backend", {})
    return file_backend if isinstance(file_backend, Mapping) else {}


def _empty_store() -> dict[str, list[dict[str, Any]]]:
    return {key: [] for key in STORE_KEYS}


class FileBackend(StorageBackend):
    """使用 JSON 文件持久化的教学后端。

    不追求高并发；每次变更后写回整个 store，文件 IO 通过 asyncio.to_thread
    包裹，避免在 async 主路径中直接阻塞。
    """

    def __init__(
        self,
        config: Mapping[str, Any] | None = None,
        base_path: str | Path | None = None,
    ) -> None:
        file_config = _file_config(config)
        configured_path = file_config.get("path", "data/file_backend")
        path = Path(base_path or configured_path)
        self.store_path = path if path.suffix == ".json" else path / "store.json"
        self._data: dict[str, list[dict[str, Any]]] | None = None
        self._lock = asyncio.Lock()

    async def initialize(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._data = await asyncio.to_thread(self._load_or_create)

    async def close(self) -> None:
        self._data = None

    async def create_user(self, user: User) -> User:
        async with self._lock:
            data = self._store()
            if any(item["username"] == user.username for item in data["users"]):
                raise ValueError(f"用户已存在: {user.username}")
            data["users"].append(user.model_dump(mode="json"))
            await self._save()
        return user

    async def get_user_by_username(self, username: str) -> User | None:
        item = self._find_one("users", username=username)
        return User.model_validate(item) if item else None

    async def get_user_by_id(self, user_id: str) -> User | None:
        item = self._find_one("users", id=user_id)
        return User.model_validate(item) if item else None

    async def list_users(self) -> list[User]:
        users = sorted(self._store()["users"], key=lambda item: item["created_at"])
        return [User.model_validate(item) for item in users]

    async def delete_user(self, user_id: str) -> None:
        async with self._lock:
            data = self._store()
            session_ids = {item["id"] for item in data["sessions"] if item["user_id"] == user_id}
            data["users"] = [item for item in data["users"] if item["id"] != user_id]
            data["sessions"] = [item for item in data["sessions"] if item["user_id"] != user_id]
            data["messages"] = [
                item for item in data["messages"] if item["session_id"] not in session_ids
            ]
            data["presets"] = [item for item in data["presets"] if item["user_id"] != user_id]
            data["user_configs"] = [
                item for item in data["user_configs"] if item["user_id"] != user_id
            ]
            await self._save()

    async def create_preset(self, preset: Preset) -> Preset:
        async with self._lock:
            data = self._store()
            if preset.user_id is not None and not self._exists("users", id=preset.user_id):
                raise ValueError(f"用户不存在: {preset.user_id}")
            data["presets"].append(preset.model_dump(mode="json"))
            await self._save()
        return preset

    async def get_preset(self, preset_id: str) -> Preset | None:
        item = self._find_one("presets", id=preset_id)
        return Preset.model_validate(item) if item else None

    async def list_presets(self, user_id: str | None = None) -> list[Preset]:
        presets = self._store()["presets"]
        if user_id is None:
            filtered = [item for item in presets if item["user_id"] is None]
        else:
            filtered = [
                item for item in presets if item["user_id"] is None or item["user_id"] == user_id
            ]
        filtered.sort(key=lambda item: (not item["is_builtin"], item["created_at"]))
        return [Preset.model_validate(item) for item in filtered]

    async def update_preset(self, preset: Preset) -> Preset:
        async with self._lock:
            data = self._store()
            updated = preset.model_copy(update={"updated_at": utc_now()})
            for index, item in enumerate(data["presets"]):
                if item["id"] == preset.id:
                    data["presets"][index] = updated.model_dump(mode="json")
                    await self._save()
                    return updated
        raise ValueError(f"预设不存在: {preset.id}")

    async def delete_preset(self, preset_id: str) -> None:
        async with self._lock:
            data = self._store()
            data["presets"] = [item for item in data["presets"] if item["id"] != preset_id]
            for session in data["sessions"]:
                if session["preset_id"] == preset_id:
                    session["preset_id"] = None
            await self._save()

    async def create_session(self, session: Session) -> Session:
        async with self._lock:
            data = self._store()
            if not self._exists("users", id=session.user_id):
                raise ValueError(f"用户不存在: {session.user_id}")
            if session.preset_id is not None and not self._exists("presets", id=session.preset_id):
                raise ValueError(f"预设不存在: {session.preset_id}")
            data["sessions"].append(session.model_dump(mode="json"))
            await self._save()
        return session

    async def get_session(self, session_id: str) -> Session | None:
        item = self._find_one("sessions", id=session_id)
        return Session.model_validate(item) if item else None

    async def list_sessions(self, user_id: str) -> list[Session]:
        sessions = [item for item in self._store()["sessions"] if item["user_id"] == user_id]
        sessions.sort(key=lambda item: item["updated_at"], reverse=True)
        return [Session.model_validate(item) for item in sessions]

    async def rename_session(self, session_id: str, title: str) -> Session:
        async with self._lock:
            data = self._store()
            for item in data["sessions"]:
                if item["id"] == session_id:
                    item["title"] = title
                    item["updated_at"] = utc_now().isoformat()
                    await self._save()
                    return Session.model_validate(item)
        raise ValueError(f"会话不存在: {session_id}")

    async def update_session_model(self, session_id: str, model_name: str) -> Session:
        async with self._lock:
            data = self._store()
            for item in data["sessions"]:
                if item["id"] == session_id:
                    item["model_name"] = model_name
                    item["updated_at"] = utc_now().isoformat()
                    await self._save()
                    return Session.model_validate(item)
        raise ValueError(f"会话不存在: {session_id}")

    async def update_session_preset(self, session_id: str, preset_id: str | None) -> Session:
        async with self._lock:
            data = self._store()
            for item in data["sessions"]:
                if item["id"] == session_id:
                    item["preset_id"] = preset_id
                    item["updated_at"] = utc_now().isoformat()
                    await self._save()
                    return Session.model_validate(item)
        raise ValueError(f"会话不存在: {session_id}")

    async def delete_session(self, session_id: str) -> None:
        async with self._lock:
            data = self._store()
            data["sessions"] = [item for item in data["sessions"] if item["id"] != session_id]
            data["messages"] = [
                item for item in data["messages"] if item["session_id"] != session_id
            ]
            await self._save()

    async def add_message(self, message: Message) -> Message:
        async with self._lock:
            data = self._store()
            if not self._exists("sessions", id=message.session_id):
                raise ValueError(f"会话不存在: {message.session_id}")
            data["messages"].append(message.model_dump(mode="json"))
            for session in data["sessions"]:
                if session["id"] == message.session_id:
                    session["updated_at"] = message.created_at.isoformat()
                    break
            await self._save()
        return message

    async def list_messages(self, session_id: str) -> list[Message]:
        messages = [item for item in self._store()["messages"] if item["session_id"] == session_id]
        messages.sort(key=lambda item: item["created_at"])
        return [Message.model_validate(item) for item in messages]

    async def search_messages(self, user_id: str, keyword: str) -> list[Message]:
        session_ids = {
            item["id"] for item in self._store()["sessions"] if item["user_id"] == user_id
        }
        messages = [
            item
            for item in self._store()["messages"]
            if item["session_id"] in session_ids and keyword in item["content"]
        ]
        messages.sort(key=lambda item: item["created_at"])
        return [Message.model_validate(item) for item in messages]

    async def update_session_tokens(
        self,
        session_id: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> TokenStats:
        async with self._lock:
            data = self._store()
            for item in data["sessions"]:
                if item["id"] == session_id:
                    item["total_prompt_tokens"] += prompt_tokens
                    item["total_completion_tokens"] += completion_tokens
                    item["updated_at"] = utc_now().isoformat()
                    await self._save()
                    return TokenStats(
                        session_id=session_id,
                        total_prompt_tokens=item["total_prompt_tokens"],
                        total_completion_tokens=item["total_completion_tokens"],
                    )
        raise ValueError(f"会话不存在: {session_id}")

    async def get_session_token_stats(self, session_id: str) -> TokenStats:
        item = self._find_one("sessions", id=session_id)
        if item is None:
            return TokenStats(session_id=session_id)
        return TokenStats(
            session_id=session_id,
            total_prompt_tokens=item["total_prompt_tokens"],
            total_completion_tokens=item["total_completion_tokens"],
        )

    async def get_user_config(self, user_id: str, key: str) -> UserConfig | None:
        item = self._find_one("user_configs", user_id=user_id, key=key)
        return UserConfig.model_validate(item) if item else None

    async def set_user_config(self, config: UserConfig) -> UserConfig:
        async with self._lock:
            data = self._store()
            if not self._exists("users", id=config.user_id):
                raise ValueError(f"用户不存在: {config.user_id}")
            updated = config.model_copy(update={"updated_at": utc_now()})
            for index, item in enumerate(data["user_configs"]):
                if item["user_id"] == config.user_id and item["key"] == config.key:
                    data["user_configs"][index] = updated.model_dump(mode="json")
                    await self._save()
                    return updated
            data["user_configs"].append(updated.model_dump(mode="json"))
            await self._save()
        return updated

    def _store(self) -> dict[str, list[dict[str, Any]]]:
        if self._data is None:
            raise RuntimeError("FileBackend 尚未 initialize")
        return self._data

    def _load_or_create(self) -> dict[str, list[dict[str, Any]]]:
        if not self.store_path.exists():
            store = _empty_store()
            self.store_path.write_text(
                json.dumps(store, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return store
        loaded = json.loads(self.store_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError("FileBackend store 必须是 JSON object")
        store = _empty_store()
        for key in STORE_KEYS:
            value = loaded.get(key, [])
            if not isinstance(value, list):
                raise ValueError(f"FileBackend store.{key} 必须是数组")
            store[key] = value
        return store

    async def _save(self) -> None:
        snapshot = deepcopy(self._store())
        await asyncio.to_thread(self._write_snapshot, snapshot)

    def _write_snapshot(self, snapshot: dict[str, list[dict[str, Any]]]) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.store_path.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _find_one(self, collection: str, **criteria: Any) -> dict[str, Any] | None:
        for item in self._store()[collection]:
            if all(item.get(key) == value for key, value in criteria.items()):
                return item
        return None

    def _exists(self, collection: str, **criteria: Any) -> bool:
        return self._find_one(collection, **criteria) is not None
