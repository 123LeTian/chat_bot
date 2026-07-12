"""用户管理器。"""

from __future__ import annotations

from src.core.logging_manager import StructuredLogger
from src.models.schemas import User
from src.storage.base import StorageBackend


class UserManager:
    """管理用户生命周期和当前用户状态。"""

    def __init__(self, storage: StorageBackend, logger: StructuredLogger | None = None) -> None:
        self.storage = storage
        self.logger = logger
        self.current_user: User | None = None

    async def create_user(
        self,
        username: str,
        default_model: str = "mock-chat",
        default_preset_id: str | None = None,
        switch: bool = True,
    ) -> User:
        if await self.storage.get_user_by_username(username) is not None:
            raise ValueError(f"用户名已存在: {username}")

        user = await self.storage.create_user(
            User(
                username=username,
                default_model=default_model,
                default_preset_id=default_preset_id,
            )
        )
        if switch:
            self.current_user = user
        await self._log("user_created", "用户已创建", user_id=user.id, username=user.username)
        return user

    async def switch_user(self, username: str) -> User:
        user = await self.storage.get_user_by_username(username)
        if user is None:
            raise ValueError(f"用户不存在: {username}")
        self.current_user = user
        await self._log("user_switched", "用户已切换", user_id=user.id)
        return user

    async def switch_user_by_id(self, user_id: str) -> User:
        user = await self.storage.get_user_by_id(user_id)
        if user is None:
            raise ValueError(f"用户不存在: {user_id}")
        self.current_user = user
        await self._log("user_switched", "用户已切换", user_id=user.id)
        return user

    async def list_users(self) -> list[User]:
        return await self.storage.list_users()

    async def delete_user(self, user_id: str, *, confirm: bool = False) -> None:
        if not confirm:
            raise ValueError("删除用户必须传入 confirm=True")
        await self.storage.delete_user(user_id)
        await self._log("user_deleted", "用户已删除", user_id=user_id)
        if self.current_user is not None and self.current_user.id == user_id:
            self.current_user = None

    def require_current_user(self) -> User:
        if self.current_user is None:
            raise ValueError("当前未选择用户")
        return self.current_user

    async def _log(self, event: str, message: str, **fields: object) -> None:
        if self.logger is not None:
            await self.logger.log_event(event, message, **fields)
