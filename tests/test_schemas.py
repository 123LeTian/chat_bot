from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from src.models.schemas import (
    AudioInput,
    Message,
    ModelCompareRequest,
    ModelCompareResult,
    MultimodalInput,
    Preset,
    Session,
    ToolCallRequest,
    ToolCallResult,
    User,
    UserConfig,
)


def test_user_can_be_created() -> None:
    user = User(username="alice", default_model="mock-chat")

    assert user.id
    assert user.username == "alice"
    assert user.default_preset_id is None
    assert user.created_at.tzinfo is not None


def test_user_rejects_blank_or_spaced_username() -> None:
    with pytest.raises(ValidationError):
        User(username="")

    with pytest.raises(ValidationError):
        User(username="alice smith")


def test_message_role_validation() -> None:
    message = Message(session_id="session-1", role="human", content="你好")

    assert message.role == "human"

    with pytest.raises(ValidationError):
        Message(session_id="session-1", role="assistant", content="不允许的角色")  # type: ignore[arg-type]


def test_message_rejects_empty_content() -> None:
    with pytest.raises(ValidationError):
        Message(session_id="session-1", role="human", content="")


def test_preset_builtin_and_user_private_are_distinguishable() -> None:
    builtin = Preset(
        user_id=None,
        name="通用助手",
        description="系统内置",
        system_prompt="你是通用助手。",
        is_builtin=True,
    )
    private = Preset(
        user_id="user-1",
        name="我的助手",
        description="用户私有",
        system_prompt="你是我的私人助手。",
        is_builtin=False,
    )

    assert builtin.user_id is None
    assert builtin.is_builtin is True
    assert private.user_id == "user-1"
    assert private.is_builtin is False


def test_session_token_defaults() -> None:
    session = Session(user_id="user-1", title="测试会话", model_name="mock-chat")

    assert session.total_prompt_tokens == 0
    assert session.total_completion_tokens == 0


def test_models_are_serializable() -> None:
    user = User(username="bob")
    config = UserConfig(user_id=user.id, key="theme", value="dark")
    payload = json.loads(config.model_dump_json())

    assert payload["user_id"] == user.id
    assert payload["key"] == "theme"
    assert "updated_at" in payload


def test_reserved_models_can_be_created() -> None:
    compare_request = ModelCompareRequest(prompt="解释 asyncio", model_names=["mock-a", "mock-b"])
    compare_result = ModelCompareResult(
        request_id=compare_request.id,
        outputs={"mock-a": "结果 A", "mock-b": "结果 B"},
    )
    multimodal = MultimodalInput(text="描述图片", attachment_paths=["data/example.png"])
    audio = AudioInput(audio_path="data/example.wav", mime_type="audio/wav")
    tool_request = ToolCallRequest(tool_name="calculator", arguments={"expr": "1 + 1"})
    tool_result = ToolCallResult(
        request_id=tool_request.id,
        tool_name=tool_request.tool_name,
        success=True,
        result={"value": 2},
    )

    assert compare_result.request_id == compare_request.id
    assert multimodal.attachment_paths == ["data/example.png"]
    assert audio.mime_type == "audio/wav"
    assert tool_result.success is True
