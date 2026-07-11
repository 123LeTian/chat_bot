"""Model catalog management with atomic, non-secret persistence."""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Any

from src.models.schemas import ModelDefinition, UserConfig
from src.storage.base import StorageBackend


class ModelManager:
    def __init__(self, storage: StorageBackend, config: Mapping[str, Any] | None = None) -> None:
        self.storage = storage
        self.config = config or {}
        configured = self.config.get("models_path", "data/model_definitions.json")
        self.path = Path(str(configured))
        if not self.path.is_absolute():
            self.path = Path(__file__).resolve().parents[2] / self.path
        self.current_user_id: str | None = None

    def set_current_user(self, user_id: str | None) -> None:
        self.current_user_id = user_id

    async def list_models(self) -> list[ModelDefinition]:
        custom = await asyncio.to_thread(self._read_custom)
        return [*self._builtin_models(), *custom]

    async def get_model(self, model_id: str) -> ModelDefinition:
        model = next((item for item in await self.list_models() if item.id == model_id), None)
        if model is None:
            raise ValueError("模型不存在")
        return model

    async def create_model(self, **fields: Any) -> ModelDefinition:
        model = ModelDefinition(**fields, is_builtin=False)
        models = self._read_custom()
        if any(item.model_name == model.model_name for item in [*self._builtin_models(), *models]):
            raise ValueError("模型名称已存在")
        models.append(model)
        await asyncio.to_thread(self._write_custom, models)
        return model

    async def update_model(self, model_id: str, **changes: Any) -> ModelDefinition:
        models = self._read_custom()
        index = next((i for i, item in enumerate(models) if item.id == model_id), None)
        if index is None:
            if any(item.id == model_id for item in self._builtin_models()):
                raise ValueError("系统内置模型为只读")
            raise ValueError("模型不存在")
        changes.pop("is_builtin", None)
        updated = models[index].model_copy(update=changes)
        models[index] = updated
        await asyncio.to_thread(self._write_custom, models)
        return updated

    async def delete_model(self, model_id: str) -> None:
        models = self._read_custom()
        kept = [item for item in models if item.id != model_id]
        if len(kept) == len(models):
            if any(item.id == model_id for item in self._builtin_models()):
                raise ValueError("系统内置模型为只读")
            raise ValueError("模型不存在")
        await asyncio.to_thread(self._write_custom, kept)

    async def set_user_default(self, user_id: str, model_name: str) -> None:
        if not any(item.model_name == model_name for item in await self.list_models()):
            raise ValueError("模型不存在")
        await self.storage.set_user_config(
            UserConfig(user_id=user_id, key="default_model", value=model_name)
        )

    async def get_user_default(self, user_id: str, fallback: str = "mock-chat") -> str:
        saved = await self.storage.get_user_config(user_id, "default_model")
        value = saved.value if saved and saved.value else fallback
        available = {item.model_name for item in await self.list_models()}
        return value if value in available else "mock-chat"

    async def test_connection(
        self,
        model_id: str,
        probe: Callable[[ModelDefinition, str | None], Awaitable[bool]] | None = None,
    ) -> bool:
        model = await self.get_model(model_id)
        secret = os.environ.get(model.api_key_env_name) if model.api_key_env_name else None
        if probe is None:
            return model.model_name.startswith("mock")
        return bool(await probe(model, secret))

    def _builtin_models(self) -> list[ModelDefinition]:
        llm = self.config.get("llm", {})
        raw = llm.get("models", []) if isinstance(llm, Mapping) else []
        result = []
        for item in raw:
            if not isinstance(item, Mapping) or not item.get("name"):
                continue
            name = str(item["name"])
            if name == "default-openai-compatible":
                continue
            result.append(
                ModelDefinition(
                    id=f"builtin:{name}",
                    display_name=name,
                    model_name=name,
                    description=str(item.get("description", "")),
                    is_builtin=True,
                )
            )
        return result or [
            ModelDefinition(
                id="builtin:mock-chat",
                display_name="mock-chat",
                model_name="mock-chat",
                description="本地测试模型",
                is_builtin=True,
            )
        ]

    def _read_custom(self) -> list[ModelDefinition]:
        if not self.path.exists():
            return []
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        return [ModelDefinition.model_validate(item) for item in raw]

    def _write_custom(self, models: list[ModelDefinition]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps([m.model_dump(mode="json") for m in models], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary, self.path)
