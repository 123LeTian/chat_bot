"""预设管理器。"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from src.core.logging_manager import StructuredLogger
from src.models.schemas import Preset, User, UserConfig
from src.storage.base import StorageBackend

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _config_presets_path(config: Mapping[str, Any] | None) -> Path:
    presets_path = "config/presets.yaml"
    if config:
        configured = config.get("presets_path")
        if isinstance(configured, str) and configured:
            presets_path = configured
    path = Path(presets_path)
    return path if path.is_absolute() else PROJECT_ROOT / path


class PresetManager:
    """管理系统内置预设和当前用户私有预设。"""

    def __init__(
        self,
        storage: StorageBackend,
        config: Mapping[str, Any] | None = None,
        logger: StructuredLogger | None = None,
    ) -> None:
        self.storage = storage
        self.config = config or {}
        self.logger = logger
        self.current_user: User | None = None
        self.presets_path = _config_presets_path(self.config)

    def set_current_user(self, user: User | None) -> None:
        self.current_user = user

    def require_current_user(self) -> User:
        if self.current_user is None:
            raise ValueError("当前未选择用户")
        return self.current_user

    async def initialize_builtin_presets(self) -> list[Preset]:
        loaded = await self._load_builtin_presets()
        existing = await self.storage.list_presets(None)
        existing_by_name = {preset.name: preset for preset in existing if preset.is_builtin}
        created: list[Preset] = []

        for item in loaded:
            current = existing_by_name.get(item["name"])
            if current is not None:
                if (
                    current.description != item.get("description", "")
                    or current.system_prompt != item["system_prompt"]
                ):
                    await self.storage.update_preset(
                        current.model_copy(
                            update={
                                "description": item.get("description", ""),
                                "system_prompt": item["system_prompt"],
                            }
                        )
                    )
                continue
            preset = await self.storage.create_preset(
                Preset(
                    user_id=None,
                    name=item["name"],
                    description=item.get("description", ""),
                    system_prompt=item["system_prompt"],
                    is_builtin=True,
                )
            )
            existing_by_name[preset.name] = preset
            created.append(preset)
        return created

    async def list_presets(self, *, include_none: bool = False) -> list[Preset | None]:
        user = self.require_current_user()
        presets = await self.storage.list_presets(user.id)
        if include_none:
            return [None, *presets]
        return presets

    async def create_custom_preset(
        self,
        name: str,
        system_prompt: str,
        description: str = "",
    ) -> Preset:
        user = self.require_current_user()
        clean_name = name.strip()
        clean_prompt = system_prompt.strip()
        if not clean_name:
            raise ValueError("预设名称不能为空")
        if not clean_prompt:
            raise ValueError("System Prompt 不能为空")
        await self._ensure_unique_name(clean_name, user.id)
        return await self.storage.create_preset(
            Preset(
                user_id=user.id,
                name=clean_name,
                description=description,
                system_prompt=clean_prompt,
                is_builtin=False,
            )
        )

    async def edit_custom_preset(
        self,
        preset_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        system_prompt: str | None = None,
    ) -> Preset:
        user = self.require_current_user()
        preset = await self._get_owned_custom_preset(preset_id, user)
        if name is not None:
            clean_name = name.strip()
            if not clean_name:
                raise ValueError("预设名称不能为空")
            await self._ensure_unique_name(clean_name, user.id, exclude_id=preset_id)
            name = clean_name
        if system_prompt is not None:
            system_prompt = system_prompt.strip()
            if not system_prompt:
                raise ValueError("System Prompt 不能为空")
        updated = preset.model_copy(
            update={
                "name": name if name is not None else preset.name,
                "description": description if description is not None else preset.description,
                "system_prompt": (
                    system_prompt if system_prompt is not None else preset.system_prompt
                ),
            }
        )
        return await self.storage.update_preset(updated)

    async def _ensure_unique_name(
        self, name: str, user_id: str, *, exclude_id: str | None = None
    ) -> None:
        presets = await self.storage.list_presets(user_id)
        if any(
            item.user_id == user_id and item.id != exclude_id and item.name == name
            for item in presets
        ):
            raise ValueError(f"自定义预设名称已存在：{name}")

    async def delete_custom_preset(self, preset_id: str, *, confirm: bool = False) -> None:
        if not confirm:
            raise ValueError("删除预设必须传入 confirm=True")
        user = self.require_current_user()
        await self._get_owned_custom_preset(preset_id, user)
        await self.storage.delete_preset(preset_id)
        if user.default_preset_id == preset_id:
            await self.set_user_default(None)

    async def resolve_preset(self, preset_id: str | None) -> Preset | None:
        if preset_id is None:
            return None
        preset = await self.storage.get_preset(preset_id)
        if preset is None:
            raise ValueError(f"预设不存在: {preset_id}")
        if preset.is_builtin:
            return preset
        user = self.require_current_user()
        if preset.user_id != user.id:
            raise ValueError("不能访问其他用户的预设")
        return preset

    async def get_user_default(self) -> Preset | None:
        user = self.require_current_user()
        saved = await self.storage.get_user_config(user.id, "default_preset_id")
        preset_id = saved.value if saved and saved.value else user.default_preset_id
        if not preset_id:
            user.default_preset_id = None
            return None
        try:
            preset = await self.resolve_preset(preset_id)
        except ValueError:
            await self.set_user_default(None)
            return None
        user.default_preset_id = preset.id if preset else None
        return preset

    async def set_user_default(self, preset_id: str | None) -> Preset | None:
        user = self.require_current_user()
        preset = await self.resolve_preset(preset_id) if preset_id else None
        await self.storage.set_user_config(
            UserConfig(user_id=user.id, key="default_preset_id", value=preset.id if preset else "")
        )
        user.default_preset_id = preset.id if preset else None
        return preset

    async def _get_owned_custom_preset(self, preset_id: str, user: User) -> Preset:
        preset = await self.storage.get_preset(preset_id)
        if preset is None:
            raise ValueError(f"预设不存在: {preset_id}")
        if preset.is_builtin or preset.user_id is None:
            raise ValueError("系统内置预设不允许编辑或删除")
        if preset.user_id != user.id:
            raise ValueError("不能编辑或删除其他用户的预设")
        return preset

    async def _load_builtin_presets(self) -> list[dict[str, str]]:
        def read_yaml() -> dict[str, Any]:
            with self.presets_path.open("r", encoding="utf-8") as presets_file:
                loaded = yaml.safe_load(presets_file) or {}
            if not isinstance(loaded, dict):
                raise ValueError("config/presets.yaml 顶层必须是映射结构")
            return loaded

        loaded = await asyncio.to_thread(read_yaml)
        raw_presets = loaded.get("presets", [])
        if not isinstance(raw_presets, list):
            raise ValueError("config/presets.yaml 的 presets 必须是数组")

        presets: list[dict[str, str]] = []
        for item in raw_presets:
            if not isinstance(item, dict):
                raise ValueError("每个内置预设必须是映射结构")
            name = item.get("name")
            system_prompt = item.get("system_prompt")
            if not isinstance(name, str) or not name.strip():
                raise ValueError("内置预设 name 不能为空")
            if not isinstance(system_prompt, str) or not system_prompt.strip():
                raise ValueError(f"内置预设 {name} 的 system_prompt 不能为空")
            description = item.get("description", "")
            presets.append(
                {
                    "name": name,
                    "description": description if isinstance(description, str) else "",
                    "system_prompt": system_prompt,
                }
            )
        return presets

    async def _log(self, event: str, message: str, **fields: object) -> None:
        if self.logger is not None:
            await self.logger.log_event(event, message, **fields)
