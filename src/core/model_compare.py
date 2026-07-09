"""H2 mock/stub multi-model comparison service."""

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from time import perf_counter

from src.interface.compare_protocol import ModelCompareProtocol
from src.models.schemas import (
    ModelCompareCandidateResult,
    ModelCompareRequest,
    ModelCompareResult,
)


class ModelCompareService(ModelCompareProtocol):
    """Mock/stub service for parallel model comparison.

    The default Step 8 implementation never calls real model APIs. It uses
    asyncio.gather to preserve the concurrency boundary future providers will
    need, while keeping tests stable without API keys.
    """

    def __init__(
        self,
        *,
        mock_mode: bool = True,
        fail_model_names: Iterable[str] | None = None,
    ) -> None:
        if not mock_mode:
            raise ValueError("Step 8 ModelCompareService only supports mock_mode=True.")
        self.mock_mode = mock_mode
        self.fail_model_names = {name.lower() for name in (fail_model_names or [])}

    async def compare_models(self, request: ModelCompareRequest) -> ModelCompareResult:
        tasks = [
            self._compare_one(request.prompt, model_name)
            for model_name in request.model_names
        ]
        results = await asyncio.gather(*tasks)
        return ModelCompareResult(
            request_id=request.id,
            prompt=request.prompt,
            results=results,
            outputs={
                item.model_name: item.output
                for item in results
                if item.error is None
            },
            errors={
                item.model_name: item.error
                for item in results
                if item.error is not None
            },
        )

    async def _compare_one(self, prompt: str, model_name: str) -> ModelCompareCandidateResult:
        start = perf_counter()
        await asyncio.sleep(0)
        try:
            if model_name.lower() in self.fail_model_names:
                raise RuntimeError(f"mock failure for {model_name}")
            output = f"Mock compare result from {model_name}: {prompt[:60]}"
            return ModelCompareCandidateResult(
                prompt=prompt,
                model_name=model_name,
                output=output,
                prompt_tokens=_estimate_tokens(prompt),
                completion_tokens=_estimate_tokens(output),
                latency_ms=_elapsed_ms(start),
                error=None,
            )
        except Exception as exc:
            return ModelCompareCandidateResult(
                prompt=prompt,
                model_name=model_name,
                output="",
                prompt_tokens=_estimate_tokens(prompt),
                completion_tokens=0,
                latency_ms=_elapsed_ms(start),
                error=str(exc),
            )


def _estimate_tokens(text: str) -> int:
    return max(1, len(text.split()) or len(text) // 4 or 1)


def _elapsed_ms(start: float) -> float:
    return round((perf_counter() - start) * 1000, 3)
