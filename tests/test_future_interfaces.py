from __future__ import annotations

import pytest

from src.interface import (
    AudioNotImplementedError,
    ModelCompareProtocol,
    MultimodalInputProcessor,
    MultimodalNotImplementedError,
    ReservedMultimodalInputProcessor,
    ReservedSpeechToText,
    ReservedTextToSpeech,
    SpeechToTextProtocol,
    TextToSpeechProtocol,
    ToolProtocol,
    ToolRegistry,
    UIProtocol,
)
from src.interface.audio_protocol import AudioInput, TextToSpeechRequest
from src.interface.multimodal_protocol import AttachmentInput, MultimodalInput
from src.interface.tool_protocol import ToolCallRequest, ToolCallResult, ToolDefinition


def test_future_protocols_are_importable() -> None:
    assert UIProtocol is not None
    assert ModelCompareProtocol is not None
    assert MultimodalInputProcessor is not None
    assert SpeechToTextProtocol is not None
    assert TextToSpeechProtocol is not None
    assert ToolProtocol is not None


async def test_multimodal_stub_raises_controlled_not_implemented() -> None:
    processor = ReservedMultimodalInputProcessor()
    payload = MultimodalInput(
        text="describe",
        attachments=[AttachmentInput(path="data/example.png", media_type="image")],
    )

    with pytest.raises(MultimodalNotImplementedError, match="interface-reserved"):
        await processor.process(payload)


async def test_audio_stubs_raise_controlled_not_implemented() -> None:
    stt = ReservedSpeechToText()
    tts = ReservedTextToSpeech()

    with pytest.raises(AudioNotImplementedError, match="interface-reserved"):
        await stt.transcribe(AudioInput(audio_path="data/example.wav"))

    with pytest.raises(AudioNotImplementedError, match="interface-reserved"):
        await tts.synthesize(TextToSpeechRequest(text="hello"))


def test_tool_registry_registers_and_lists_safe_tools() -> None:
    registry = ToolRegistry()
    tool = FakeTool("safe_lookup")

    registry.register(tool)

    assert registry.names() == ("safe_lookup",)
    assert registry.get("safe_lookup") is tool
    assert registry.list_tools()[0].name == "safe_lookup"


def test_tool_registry_rejects_dangerous_tool_names() -> None:
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="Dangerous"):
        registry.register(FakeTool("shell"))


class FakeTool:
    def __init__(self, name: str) -> None:
        self.definition = ToolDefinition(name=name, description="safe test tool")

    async def call(self, request: ToolCallRequest) -> ToolCallResult:
        return ToolCallResult(
            request_id=request.id,
            tool_name=request.tool_name,
            success=True,
            result={"ok": True},
        )
