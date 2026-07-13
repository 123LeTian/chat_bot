from __future__ import annotations

import inspect

import pytest
from pydantic import ValidationError

from src.core import ModelCompareService
from src.core.chat_engine import ChatEngineConfig
from src.models.schemas import ModelCompareRequest, ModelDefinition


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


def test_model_compare_service_requires_manager_for_real_mode() -> None:
    with pytest.raises(ValueError, match="ModelManager"):
        ModelCompareService(mock_mode=False)


def test_model_compare_request_rejects_duplicate_models() -> None:
    with pytest.raises(ValidationError, match="不能重复选择"):
        ModelCompareRequest(prompt="compare", model_names=["model-a", "MODEL-A"])


async def test_model_compare_service_calls_configured_models_and_uses_provider_usage() -> None:
    class FakeManager:
        async def get_model_by_name(self, model_name: str) -> ModelDefinition:
            return ModelDefinition(
                display_name=model_name,
                model_name=model_name,
                api_base_url="https://provider.example/v1",
                api_key_env_name=f"{model_name.upper()}_KEY",
            )

    class FakeClient:
        def __init__(self, model_name: str) -> None:
            self.model_name = model_name

        async def astream(self, _messages):
            yield type(
                "Chunk",
                (),
                {
                    "content": f"来自 {self.model_name} 的回答",
                    "usage_metadata": {"input_tokens": 9, "output_tokens": 4},
                },
            )()

    class FakeFactory:
        def create(self, definition, _config):
            return FakeClient(definition.model_name)

    service = ModelCompareService(
        mock_mode=False,
        model_manager=FakeManager(),  # type: ignore[arg-type]
        chat_config=ChatEngineConfig(mock_mode=False, api_key="unused"),
        client_factory=FakeFactory(),  # type: ignore[arg-type]
    )

    result = await service.compare_models(
        ModelCompareRequest(prompt="比较问题", model_names=["model-a", "model-b"])
    )

    assert result.outputs == {
        "model-a": "来自 model-a 的回答",
        "model-b": "来自 model-b 的回答",
    }
    assert all(item.prompt_tokens == 9 for item in result.results)
    assert all(item.completion_tokens == 4 for item in result.results)


async def test_real_model_compare_isolates_failure_and_hides_raw_error() -> None:
    class FakeManager:
        async def get_model_by_name(self, model_name: str) -> ModelDefinition:
            return ModelDefinition(
                display_name=model_name,
                model_name=model_name,
                api_base_url="https://provider.example/v1",
                api_key_env_name=f"{model_name.upper()}_KEY",
            )

    class SuccessfulClient:
        async def astream(self, _messages):
            yield type("Chunk", (), {"content": "成功回答"})()

    class FakeFactory:
        def create(self, definition, _config):
            if definition.model_name == "model-b":
                raise RuntimeError("raw-secret-provider-error")
            return SuccessfulClient()

    service = ModelCompareService(
        mock_mode=False,
        model_manager=FakeManager(),  # type: ignore[arg-type]
        chat_config=ChatEngineConfig(mock_mode=False, api_key="unused"),
        client_factory=FakeFactory(),  # type: ignore[arg-type]
    )

    result = await service.compare_models(
        ModelCompareRequest(prompt="比较问题", model_names=["model-a", "model-b"])
    )

    assert result.outputs == {"model-a": "成功回答"}
    assert "model-b" in result.errors
    assert "raw-secret-provider-error" not in result.errors["model-b"]
