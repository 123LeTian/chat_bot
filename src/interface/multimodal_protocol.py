"""H3 multimodal input protocol reservation."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.models.schemas import AttachmentInput, MultimodalInput


class MultimodalNotImplementedError(NotImplementedError):
    """Raised by the reserved multimodal stub."""


@runtime_checkable
class MultimodalInputProcessor(Protocol):
    """Future processor for image/file inputs.

    Step 8 reserves the boundary only. It intentionally does not perform OCR,
    image recognition, file parsing, or external service calls.
    """

    async def process(self, payload: MultimodalInput) -> MultimodalInput:
        """Process a multimodal payload in a future implementation."""


class ReservedMultimodalInputProcessor:
    """NotImplemented stub for H3."""

    async def process(self, payload: MultimodalInput) -> MultimodalInput:
        raise MultimodalNotImplementedError(
            "H3 multimodal processing is interface-reserved only in Step 8."
        )


__all__ = [
    "AttachmentInput",
    "MultimodalInput",
    "MultimodalInputProcessor",
    "MultimodalNotImplementedError",
    "ReservedMultimodalInputProcessor",
]
