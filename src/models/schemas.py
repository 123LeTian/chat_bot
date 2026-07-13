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


class ModelDefinition(AppBaseModel):
    """Safe model metadata. API keys are referenced by environment-variable name only."""

    id: str = Field(default_factory=new_id)
    display_name: str = Field(min_length=1, max_length=128)
    model_name: str = Field(min_length=1, max_length=128)
    api_base_url: str = Field(default="", max_length=2048)
    api_key_env_name: str = Field(default="", max_length=128)
    description: str = Field(default="", max_length=500)
    is_builtin: bool = False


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
    """H2: one prompt and at least two models to compare."""

    id: str = Field(default_factory=new_id)
    prompt: str = Field(min_length=1)
    model_names: list[str] = Field(min_length=2)
    session_id: str | None = None
    created_at: datetime = Field(default_factory=utc_now)

    @field_validator("model_names")
    @classmethod
    def model_names_must_be_distinct(cls, value: list[str]) -> list[str]:
        normalized = [name.strip().casefold() for name in value]
        if len(set(normalized)) != len(normalized):
            raise ValueError("多模型对比不能重复选择同一模型")
        return value


class ModelCompareCandidateResult(AppBaseModel):
    """H2: result for one candidate model in a comparison run."""

    prompt: str = Field(min_length=1)
    model_name: str = Field(min_length=1, max_length=128)
    output: str = ""
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    latency_ms: float = Field(default=0, ge=0)
    error: str | None = None


class ModelCompareResult(AppBaseModel):
    """H2: aggregate result for a concurrent model comparison run."""

    request_id: str = Field(min_length=1)
    prompt: str = ""
    results: list[ModelCompareCandidateResult] = Field(default_factory=list)
    # Backward-compatible Step 2 placeholders; new code should prefer results.
    outputs: dict[str, str] = Field(default_factory=dict)
    errors: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utc_now)


class AttachmentInput(AppBaseModel):
    """H3: reserved image/file input metadata. No parsing is implemented."""

    path: str = Field(min_length=1)
    media_type: Literal["image", "file"] = "file"
    mime_type: str | None = None
    description: str = ""


class MultimodalInput(AppBaseModel):
    """H3: reserved multimodal input DTO without OCR or image recognition."""

    text: str | None = None
    attachments: list[AttachmentInput] = Field(default_factory=list)
    # Backward-compatible Step 2 placeholder.
    attachment_paths: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AudioInput(AppBaseModel):
    """H4: reserved audio input DTO without speech processing implementation."""

    audio_path: str
    mime_type: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SpeechToTextResult(AppBaseModel):
    """H4: reserved speech-to-text result DTO."""

    text: str = ""
    language: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    error: str | None = None


class TextToSpeechRequest(AppBaseModel):
    """H4: reserved text-to-speech request DTO."""

    text: str = Field(min_length=1)
    voice: str | None = None
    output_format: str = "wav"


class ToolDefinition(AppBaseModel):
    """H5: safe metadata for a future tool; no executable code is stored."""

    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    parameters_schema: dict[str, Any] = Field(default_factory=dict)


class ToolCallRequest(AppBaseModel):
    """H5: reserved tool call request DTO."""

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
