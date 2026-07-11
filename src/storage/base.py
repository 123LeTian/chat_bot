"""存储层抽象接口。

本阶段只定义契约；SQLite/MySQL/File 后端将在 Step 3 实现。
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from src.models.schemas import Message, Preset, Session, TokenStats, User, UserConfig


class StorageBackend(ABC):
    """所有存储后端必须实现的异步接口。"""

    @abstractmethod
    async def initialize(self) -> None:
        """初始化连接、目录或表结构。"""

    @abstractmethod
    async def close(self) -> None:
        """关闭连接并释放资源。"""

    @abstractmethod
    async def create_user(self, user: User) -> User:
        """创建用户；用户名唯一性由具体存储后端保证。"""

    @abstractmethod
    async def get_user_by_username(self, username: str) -> User | None:
        """按用户名查找用户。"""

    @abstractmethod
    async def get_user_by_id(self, user_id: str) -> User | None:
        """按用户 ID 查找用户。"""

    @abstractmethod
    async def list_users(self) -> list[User]:
        """列出所有用户。"""

    @abstractmethod
    async def delete_user(self, user_id: str) -> None:
        """删除用户及其关联数据。"""

    @abstractmethod
    async def create_preset(self, preset: Preset) -> Preset:
        """创建预设。"""

    @abstractmethod
    async def get_preset(self, preset_id: str) -> Preset | None:
        """按 ID 获取预设。"""

    @abstractmethod
    async def list_presets(self, user_id: str | None = None) -> list[Preset]:
        """列出系统预设和指定用户预设。"""

    @abstractmethod
    async def update_preset(self, preset: Preset) -> Preset:
        """更新预设。"""

    @abstractmethod
    async def delete_preset(self, preset_id: str) -> None:
        """删除预设。"""

    @abstractmethod
    async def create_session(self, session: Session) -> Session:
        """创建会话。"""

    @abstractmethod
    async def get_session(self, session_id: str) -> Session | None:
        """按 ID 获取会话。"""

    @abstractmethod
    async def list_sessions(self, user_id: str) -> list[Session]:
        """列出指定用户的会话。"""

    @abstractmethod
    async def rename_session(self, session_id: str, title: str) -> Session:
        """重命名会话。"""

    @abstractmethod
    async def update_session_model(self, session_id: str, model_name: str) -> Session:
        """更新会话当前模型名称。"""

    @abstractmethod
    async def update_session_preset(self, session_id: str, preset_id: str | None) -> Session:
        """Persist the active preset (or no preset) for a session."""

    @abstractmethod
    async def delete_session(self, session_id: str) -> None:
        """删除会话及其消息。"""

    @abstractmethod
    async def add_message(self, message: Message) -> Message:
        """新增消息。"""

    @abstractmethod
    async def list_messages(self, session_id: str) -> list[Message]:
        """列出指定会话消息。"""

    @abstractmethod
    async def search_messages(self, user_id: str, keyword: str) -> list[Message]:
        """在指定用户范围内搜索消息。"""

    @abstractmethod
    async def update_session_tokens(
        self,
        session_id: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> TokenStats:
        """累加或更新会话 token 统计。"""

    @abstractmethod
    async def get_session_token_stats(self, session_id: str) -> TokenStats:
        """获取会话 token 统计。"""

    @abstractmethod
    async def get_user_config(self, user_id: str, key: str) -> UserConfig | None:
        """读取用户配置。"""

    @abstractmethod
    async def set_user_config(self, config: UserConfig) -> UserConfig:
        """写入用户配置。"""
