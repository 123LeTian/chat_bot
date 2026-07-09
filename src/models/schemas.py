"""Pydantic 数据模型。

本模块只定义数据结构与基础校验，不包含业务流程或存储实现。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

MessageRole = Literal["human", "ai", "system"]


def new_id() -> str:
    """生成字符串形式的 UUID，便于 SQLite/MySQL/File 后端统一存储。"""

    return str(uuid4())


def utc_now() -> datetime:
    """统一使用带时区的 UTC 时间，避免不同存储后端出现时间歧义。"""

    return datetime.now(timezone.utc)


class AppBaseModel(BaseModel):
    """项目内 Pydantic 模型基类。"""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        arbitrary_types_allowed=False,
    )


class User(AppBaseModel):
    id: str = Field(default_factory=new_id)
    username: str = Field(min_length=1, max_length=64)
    default_model: str = Field(default="mock-chat", min_length=1, max_length=128)
    default_preset_id: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if any(char.isspace() for char in value):
            raise ValueError("username 不能包含空白字符")
        return value


class Session(AppBaseModel):
    id: str = Field(default_factory=new_id)
    user_id: str = Field(min_length=1)
    title: str = Field(default="新会话", min_length=1, max_length=200)
    model_name: str = Field(min_length=1, max_length=128)
    preset_id: str | None = None
    total_prompt_tokens: int = Field(default=0, ge=0)
    total_completion_tokens: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Message(AppBaseModel):
    id: str = Field(default_factory=new_id)
    session_id: str = Field(min_length=1)
    role: MessageRole
    content: str = Field(min_length=1)
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)


class Preset(AppBaseModel):
    id: str = Field(default_factory=new_id)
    # None 表示系统内置预设；有 user_id 表示用户私有预设。
    user_id: str | None = None
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    system_prompt: str = Field(min_length=1)
    is_builtin: bool = False
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class UserConfig(AppBaseModel):
    id: str = Field(default_factory=new_id)
    user_id: str = Field(min_length=1)
    key: str = Field(min_length=1, max_length=128)
    value: str = Field(default="")
    updated_at: datetime = Field(default_factory=utc_now)


class TokenStats(AppBaseModel):
    """会话 token 统计返回模型，供存储接口和业务层共享。"""

    session_id: str = Field(min_length=1)
    total_prompt_tokens: int = Field(default=0, ge=0)
    total_completion_tokens: int = Field(default=0, ge=0)


class ModelCompareRequest(AppBaseModel):
    """H2 预留：多模型对比请求 DTO，仅定义接口数据结构。"""

    id: str = Field(default_factory=new_id)
    prompt: str = Field(min_length=1)
    model_names: list[str] = Field(min_length=1)
    session_id: str | None = None
    created_at: datetime = Field(default_factory=utc_now)


class ModelCompareResult(AppBaseModel):
    """H2 预留：多模型对比结果 DTO；真实 stub 服务将在后续步骤实现。"""

    request_id: str = Field(min_length=1)
    outputs: dict[str, str] = Field(default_factory=dict)
    errors: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class MultimodalInput(AppBaseModel):
    """H3 预留：图文上传输入 DTO，不包含文件解析实现。"""

    text: str | None = None
    attachment_paths: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AudioInput(AppBaseModel):
    """H4 预留：语音输入/输出 DTO，不包含音频处理实现。"""

    audio_path: str
    mime_type: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCallRequest(AppBaseModel):
    """H5 预留：工具调用请求 DTO，不包含真实工具执行。"""

    id: str = Field(default_factory=new_id)
    tool_name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResult(AppBaseModel):
    """H5 预留：工具调用结果 DTO，不包含 Agent 编排实现。"""

    request_id: str = Field(min_length=1)
    tool_name: str = Field(min_length=1)
    success: bool
    result: dict[str, Any] | None = None
    error: str | None = None
