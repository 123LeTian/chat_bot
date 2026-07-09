from __future__ import annotations

import inspect

import pytest

from src.core import ModelCompareService
from src.models.schemas import ModelCompareRequest


async def test_model_compare_service_returns_one_result_per_model() -> None:
    service = ModelCompareService()
    request = ModelCompareRequest(
        prompt="Explain asyncio gather",
        model_names=["mock-a", "mock-b", "mock-c"],
    )

    result = await service.compare_models(request)

    assert result.request_id == request.id
    assert result.prompt == request.prompt
    assert [item.model_name for item in result.results] == ["mock-a", "mock-b", "mock-c"]
    assert set(result.outputs) == {"mock-a", "mock-b", "mock-c"}
    for item in result.results:
        assert item.prompt == request.prompt
        assert item.output
        assert item.prompt_tokens > 0
        assert item.completion_tokens > 0
        assert item.latency_ms >= 0
        assert item.error is None


async def test_model_compare_service_isolates_single_model_failure() -> None:
    service = ModelCompareService(fail_model_names={"mock-b"})
    request = ModelCompareRequest(
        prompt="Compare safely",
        model_names=["mock-a", "mock-b", "mock-c"],
    )

    result = await service.compare_models(request)

    by_model = {item.model_name: item for item in result.results}
    assert by_model["mock-a"].error is None
    assert by_model["mock-c"].error is None
    assert by_model["mock-b"].output == ""
    assert "mock failure" in (by_model["mock-b"].error or "")
    assert set(result.outputs) == {"mock-a", "mock-c"}
    assert set(result.errors) == {"mock-b"}


def test_model_compare_service_uses_asyncio_gather() -> None:
    source = inspect.getsource(ModelCompareService.compare_models)

    assert "asyncio.gather" in source


def test_model_compare_service_rejects_real_api_mode() -> None:
    with pytest.raises(ValueError, match="mock_mode=True"):
        ModelCompareService(mock_mode=False)
