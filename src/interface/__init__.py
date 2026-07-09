"""Interface definition layer."""

from src.interface.audio_protocol import (
    AudioNotImplementedError,
    ReservedSpeechToText,
    ReservedTextToSpeech,
    SpeechToTextProtocol,
    TextToSpeechProtocol,
)
from src.interface.compare_protocol import ModelCompareProtocol
from src.interface.multimodal_protocol import (
    MultimodalInputProcessor,
    MultimodalNotImplementedError,
    ReservedMultimodalInputProcessor,
)
from src.interface.tool_protocol import ToolProtocol, ToolRegistry
from src.interface.ui_protocol import UIProtocol

__all__ = [
    "AudioNotImplementedError",
    "ModelCompareProtocol",
    "MultimodalInputProcessor",
    "MultimodalNotImplementedError",
    "ReservedMultimodalInputProcessor",
    "ReservedSpeechToText",
    "ReservedTextToSpeech",
    "SpeechToTextProtocol",
    "TextToSpeechProtocol",
    "ToolProtocol",
    "ToolRegistry",
    "UIProtocol",
]
