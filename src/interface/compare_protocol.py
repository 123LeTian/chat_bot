"""H2 multi-model comparison protocol."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.models.schemas import ModelCompareRequest, ModelCompareResult


@runtime_checkable
class ModelCompareProtocol(Protocol):
    """Protocol for future multi-model comparison providers."""

    async def compare_models(self, request: ModelCompareRequest) -> ModelCompareResult:
        """Compare multiple model names for one prompt."""
