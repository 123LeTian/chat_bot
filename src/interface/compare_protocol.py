"""H2 multi-model comparison protocol."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from src.models.schemas import ModelCompareRequest, ModelCompareResult


@runtime_checkable
class ModelCompareProtocol(Protocol):
    """统一多模型对比边界，供真实服务和测试替身实现。"""

    async def compare_models(self, request: ModelCompareRequest) -> ModelCompareResult:
        """Compare multiple model names for one prompt."""
