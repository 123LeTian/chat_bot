"""H2 多模型并行对比服务。"""

from __future__ import annotations

import asyncio
from collections.abc import Iterable, Mapping
from time import perf_counter
from typing import Any

from langchain_core.messages import HumanMessage

from src.core.chat_engine import (
    ChatEngineConfig,
    ModelClientFactory,
    _chunk_to_text,
    _extract_usage,
)
from src.core.model_manager import ModelManager
from src.interface.compare_protocol import ModelCompareProtocol
from src.models.schemas import (
    ModelCompareCandidateResult,
    ModelCompareRequest,
    ModelCompareResult,
)


class ModelCompareService(ModelCompareProtocol):
    """把同一提示词并行发送给多个已配置模型，并隔离单模型失败。"""

    def __init__(
        self,
        *,
        mock_mode: bool = True,
        fail_model_names: Iterable[str] | None = None,
        model_manager: ModelManager | None = None,
        chat_config: ChatEngineConfig | Mapping[str, Any] | None = None,
        client_factory: ModelClientFactory | None = None,
    ) -> None:
        if not mock_mode and model_manager is None:
            raise ValueError("真实多模型对比需要 ModelManager")
        self.mock_mode = mock_mode
        self.fail_model_names = {name.lower() for name in (fail_model_names or [])}
        self.model_manager = model_manager
        self.chat_config = (
            chat_config
            if isinstance(chat_config, ChatEngineConfig)
            else ChatEngineConfig.from_mapping(chat_config)
        )
        self.client_factory = client_factory or ModelClientFactory()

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
        try:
            if self.mock_mode:
                await asyncio.sleep(0)
                if model_name.lower() in self.fail_model_names:
                    raise RuntimeError(f"mock failure for {model_name}")
                output = f"Mock compare result from {model_name}: {prompt[:60]}"
                prompt_tokens = _estimate_tokens(prompt)
                completion_tokens = _estimate_tokens(output)
            else:
                output, prompt_tokens, completion_tokens = await self._call_configured_model(
                    prompt, model_name
                )
            return ModelCompareCandidateResult(
                prompt=prompt,
                model_name=model_name,
                output=output,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=_elapsed_ms(start),
                error=None,
            )
        except Exception as exc:
            error = (
                str(exc)
                if self.mock_mode
                else f"{type(exc).__name__}：模型调用失败，请检查连接、权限或额度。"
            )
            return ModelCompareCandidateResult(
                prompt=prompt,
                model_name=model_name,
                output="",
                prompt_tokens=_estimate_tokens(prompt),
                completion_tokens=0,
                latency_ms=_elapsed_ms(start),
                error=error,
            )

    async def _call_configured_model(
        self, prompt: str, model_name: str
    ) -> tuple[str, int, int]:
        if self.model_manager is None:
            raise RuntimeError("模型管理器不可用")
        definition = await self.model_manager.get_model_by_name(model_name)
        model = self.client_factory.create(definition, self.chat_config)
        chunks: list[str] = []
        usage: tuple[int, int] | None = None
        async for chunk in model.astream([HumanMessage(content=prompt)]):
            chunks.append(_chunk_to_text(chunk))
            usage = _extract_usage(chunk) or usage
        output = "".join(chunks)
        if usage is not None:
            return output, max(usage[0], 0), max(usage[1], 0)
        return output, _estimate_tokens(prompt), _estimate_tokens(output)


def _estimate_tokens(text: str) -> int:
    return max(1, len(text.split()) or len(text) // 4 or 1)


def _elapsed_ms(start: float) -> float:
    return round((perf_counter() - start) * 1000, 3)
