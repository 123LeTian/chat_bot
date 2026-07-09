"""H4 audio input/output protocol reservation."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.models.schemas import AudioInput, SpeechToTextResult, TextToSpeechRequest


class AudioNotImplementedError(NotImplementedError):
    """Raised by reserved audio stubs."""


@runtime_checkable
class SpeechToTextProtocol(Protocol):
    """Future speech-to-text boundary."""

    async def transcribe(self, audio: AudioInput) -> SpeechToTextResult:
        """Transcribe audio in a future implementation."""


@runtime_checkable
class TextToSpeechProtocol(Protocol):
    """Future text-to-speech boundary."""

    async def synthesize(self, request: TextToSpeechRequest) -> AudioInput:
        """Synthesize speech in a future implementation."""


class ReservedSpeechToText:
    """NotImplemented stub for H4 speech-to-text."""

    async def transcribe(self, audio: AudioInput) -> SpeechToTextResult:
        raise AudioNotImplementedError(
            "H4 speech-to-text is interface-reserved only in Step 8."
        )


class ReservedTextToSpeech:
    """NotImplemented stub for H4 text-to-speech."""

    async def synthesize(self, request: TextToSpeechRequest) -> AudioInput:
        raise AudioNotImplementedError(
            "H4 text-to-speech is interface-reserved only in Step 8."
        )


__all__ = [
    "AudioInput",
    "AudioNotImplementedError",
    "ReservedSpeechToText",
    "ReservedTextToSpeech",
    "SpeechToTextProtocol",
    "SpeechToTextResult",
    "TextToSpeechProtocol",
    "TextToSpeechRequest",
]
