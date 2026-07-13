"""Model catalog management with atomic, non-secret persistence."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from src.models.schemas import ModelDefinition, UserConfig
from src.storage.base import StorageBackend

ENV_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ModelConnectionError(ValueError):
    """Sanitized model connection failure suitable for direct UI display."""


def model_api_key_env_name(model_name: str, api_base_url: str = "") -> str:
    """Return a deterministic, collision-resistant environment name for one model."""
    slug = re.sub(r"[^A-Za-z0-9]+", "_", model_name).strip("_").upper() or "CUSTOM"
    identity = f"{api_base_url.strip().rstrip('/').casefold()}\n{model_name}"
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:8].upper()
    return f"MODEL_{slug[:80]}_{digest}_API_KEY"


class ModelManager:
    def __init__(self, storage: StorageBackend, config: Mapping[str, Any] | None = None) -> None:
        self.storage = storage
        self.config = config or {}
        configured = self.config.get("models_path", "data/model_definitions.json")
        self.path = Path(str(configured))
        if not self.path.is_absolute():
            self.path = Path(__file__).resolve().parents[2] / self.path
        self.current_user_id: str | None = None
        dotenv_config = self.config.get("dotenv_path", ".env")
        self.dotenv_path = Path(str(dotenv_config))
        if not self.dotenv_path.is_absolute():
            self.dotenv_path = Path(__file__).resolve().parents[2] / self.dotenv_path
        template_config = self.config.get("dotenv_template_path", ".env.example")
        self.dotenv_template_path = Path(str(template_config))
        if not self.dotenv_template_path.is_absolute():
            self.dotenv_template_path = (
                Path(__file__).resolve().parents[2] / self.dotenv_template_path
            )

    def set_current_user(self, user_id: str | None) -> None:
        self.current_user_id = user_id

    async def list_models(self) -> list[ModelDefinition]:
        custom = await asyncio.to_thread(self._read_custom)
        return [*self._builtin_models(), *custom]

    async def get_model(self, model_id: str) -> ModelDefinition:
        model = next((item for item in await self.list_models() if item.id == model_id), None)
        if model is None:
            raise ValueError("模型不存在")
        await self._load_model_secret(model)
        return model

    async def get_model_by_name(self, model_name: str) -> ModelDefinition:
        model = next(
            (item for item in await self.list_models() if item.model_name == model_name), None
        )
        if model is None:
            raise ValueError("模型不存在")
        await self._load_model_secret(model)
        return model

    async def create_model(self, **fields: Any) -> ModelDefinition:
        self._validate_custom_fields(fields)
        model = ModelDefinition(**fields, is_builtin=False)
        models = await asyncio.to_thread(self._read_custom)
        if any(item.model_name == model.model_name for item in [*self._builtin_models(), *models]):
            raise ValueError("模型名称已存在")
        models.append(model)
        await asyncio.to_thread(self._write_custom, models)
        return model

    async def update_model(self, model_id: str, **changes: Any) -> ModelDefinition:
        models = await asyncio.to_thread(self._read_custom)
        index = next((i for i, item in enumerate(models) if item.id == model_id), None)
        if index is None:
            if any(item.id == model_id for item in self._builtin_models()):
                raise ValueError("系统内置模型为只读")
            raise ValueError("模型不存在")
        changes.pop("is_builtin", None)
        candidate = models[index].model_dump()
        candidate.update(changes)
        self._validate_custom_fields(candidate)
        updated = ModelDefinition.model_validate(candidate)
        models[index] = updated
        await asyncio.to_thread(self._write_custom, models)
        return updated

    async def delete_model(self, model_id: str) -> None:
        models = await asyncio.to_thread(self._read_custom)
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
        *,
        raise_on_error: bool = False,
    ) -> bool:
        model = await self.get_model(model_id)
        if model.api_key_env_name == "API_KEY":
            shared_models = [
                item
                for item in await self.list_models()
                if not item.is_builtin and item.api_key_env_name == "API_KEY"
            ]
            if len(shared_models) > 1:
                if raise_on_error:
                    raise ModelConnectionError(
                        "检测到多个旧模型共用 API_KEY。请编辑该模型并重新输入其 API Key，"
                        "完成独立密钥迁移后再测试。"
                    )
                return False
        secret = os.environ.get(model.api_key_env_name) if model.api_key_env_name else None
        if probe is None:
            return model.is_builtin and model.model_name == "mock-chat"
        try:
            connected = bool(await probe(model, secret))
            if not connected and raise_on_error:
                raise ModelConnectionError("模型返回了无效响应，请检查模型名称和服务状态。")
            return connected
        except ModelConnectionError:
            raise
        except Exception as exc:
            if raise_on_error:
                raise ModelConnectionError(_connection_error_message(exc)) from exc
            return False

    def api_key_env_name_for(self, model_name: str, api_base_url: str = "") -> str:
        return model_api_key_env_name(model_name, api_base_url)

    async def discover_model_ids(self, api_base_url: str, secret: str) -> list[str]:
        """Return model IDs from an OpenAI-compatible GET /models endpoint."""
        base_url = api_base_url.strip()
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("API Base URL 必须是包含有效主机的 http:// 或 https:// URL")
        if not secret.strip():
            raise ValueError("API Key 不能为空")
        try:
            return await asyncio.to_thread(self._fetch_model_ids, base_url, secret)
        except Exception as exc:
            raise ValueError("自动获取模型失败，请手动填写模型 ID") from exc

    @staticmethod
    def _fetch_model_ids(api_base_url: str, secret: str) -> list[str]:
        request = Request(
            f"{api_base_url.rstrip('/')}/models",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {secret}",
            },
            method="GET",
        )
        with urlopen(request, timeout=10) as response:  # noqa: S310 - URL is user configured.
            payload = json.load(response)
        data = payload.get("data") if isinstance(payload, Mapping) else None
        if not isinstance(data, list):
            raise ValueError("模型列表响应格式无效")
        model_ids: list[str] = []
        for item in data:
            model_id = item.get("id") if isinstance(item, Mapping) else None
            clean_id = model_id.strip() if isinstance(model_id, str) else ""
            if clean_id and clean_id not in model_ids:
                model_ids.append(clean_id)
        if not model_ids:
            raise ValueError("模型列表为空")
        return model_ids

    async def save_model_with_secret(
        self,
        *,
        secret: str,
        overwrite: bool = False,
        existing_model_id: str | None = None,
        **fields: Any,
    ) -> ModelDefinition:
        """Validate, atomically persist the secret, then persist non-secret metadata."""
        self._validate_custom_fields(fields, secret=secret)
        env_name = str(fields["api_key_env_name"]).strip()
        model_name = str(fields["model_name"]).strip()
        custom_models = await asyncio.to_thread(self._read_custom)
        existing = next(
            (
                item
                for item in custom_models
                if (existing_model_id and item.id == existing_model_id)
                or (not existing_model_id and item.model_name == model_name)
            ),
            None,
        )
        referenced_elsewhere = {
            item.api_key_env_name
            for item in custom_models
            if existing is None or item.id != existing.id
        }
        obsolete_env_names = {
            existing.api_key_env_name
            for existing in [existing]
            if existing is not None
            and existing.api_key_env_name
            and existing.api_key_env_name != env_name
            and existing.api_key_env_name != "API_KEY"
            and existing.api_key_env_name not in referenced_elsewhere
        }
        previous_content = await asyncio.to_thread(self._read_dotenv_content)
        environment_names = {env_name, *obsolete_env_names}
        previous_environment = {name: os.environ.get(name) for name in environment_names}
        await asyncio.to_thread(
            self.update_dotenv,
            env_name,
            secret,
            overwrite=overwrite,
            delete_names=obsolete_env_names,
        )
        try:
            if existing is not None and overwrite:
                return await self.update_model(existing.id, **fields)
            return await self.create_model(**fields)
        except Exception:
            await asyncio.to_thread(
                self._restore_dotenv_snapshot,
                previous_content,
                previous_environment,
            )
            raise

    def update_dotenv(
        self,
        env_name: str,
        secret: str,
        *,
        overwrite: bool = False,
        extra_values: Mapping[str, str] | None = None,
        delete_names: set[str] | None = None,
    ) -> None:
        if not ENV_NAME_PATTERN.fullmatch(env_name):
            raise ValueError("API Key 环境变量名格式无效")
        if not secret.strip():
            raise ValueError("API Key 不能为空")
        self._ensure_dotenv_structure()
        lines = (
            self.dotenv_path.read_text(encoding="utf-8").splitlines(keepends=True)
            if self.dotenv_path.exists()
            else []
        )
        matched = [
            i for i, line in enumerate(lines) if re.match(rf"^\s*{re.escape(env_name)}\s*=", line)
        ]
        existing_secret = self._read_dotenv_value(env_name)
        if matched and existing_secret and not overwrite:
            raise ValueError("该 API Key 环境变量已存在，需要明确确认覆盖")
        values = {env_name: secret, **(extra_values or {})}
        for name in delete_names or set():
            lines = [
                line for line in lines if not re.match(rf"^\s*{re.escape(name)}\s*=", line)
            ]
        for name, value in values.items():
            matches = [
                i for i, line in enumerate(lines) if re.match(rf"^\s*{re.escape(name)}\s*=", line)
            ]
            replacement = f"{name}={value}\n"
            if matches:
                lines[matches[0]] = replacement
                for index in reversed(matches[1:]):
                    del lines[index]
            else:
                if lines and not lines[-1].endswith(("\n", "\r")):
                    lines[-1] += "\n"
                lines.append(replacement)
        self.dotenv_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.dotenv_path.with_suffix(self.dotenv_path.suffix + ".tmp")
        try:
            temporary.write_text("".join(lines), encoding="utf-8")
            os.replace(temporary, self.dotenv_path)
        finally:
            if temporary.exists():
                temporary.unlink()
        for name, value in values.items():
            os.environ[name] = value
        for name in delete_names or set():
            os.environ.pop(name, None)

    def _restore_dotenv_snapshot(
        self,
        content: str | None,
        environment: Mapping[str, str | None],
    ) -> None:
        if content is None:
            if self.dotenv_path.exists():
                self.dotenv_path.unlink()
        else:
            temporary = self.dotenv_path.with_suffix(self.dotenv_path.suffix + ".tmp")
            try:
                temporary.write_text(content, encoding="utf-8")
                os.replace(temporary, self.dotenv_path)
            finally:
                if temporary.exists():
                    temporary.unlink()
        for name, value in environment.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def _ensure_dotenv_structure(self) -> None:
        if not self.dotenv_template_path.exists():
            if self.dotenv_path.exists():
                return
            raise ValueError("缺少 .env.example，无法安全初始化本地 .env")
        template_lines = self.dotenv_template_path.read_text(encoding="utf-8").splitlines(
            keepends=True
        )
        if not self.dotenv_path.exists():
            lines = template_lines
        else:
            lines = self.dotenv_path.read_text(encoding="utf-8").splitlines(keepends=True)
            existing = {
                match.group(1)
                for line in lines
                if (match := re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", line))
            }
            missing = [
                line
                for line in template_lines
                if (match := re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", line))
                and match.group(1) not in existing
            ]
            if not missing:
                return
            if lines and not lines[-1].endswith(("\n", "\r")):
                lines[-1] += "\n"
            lines.extend(missing)
        self.dotenv_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.dotenv_path.with_suffix(self.dotenv_path.suffix + ".tmp")
        try:
            temporary.write_text("".join(lines), encoding="utf-8")
            os.replace(temporary, self.dotenv_path)
        finally:
            if temporary.exists():
                temporary.unlink()

    def _read_dotenv_value(self, env_name: str) -> str | None:
        if not self.dotenv_path.exists():
            return None
        for line in self.dotenv_path.read_text(encoding="utf-8").splitlines():
            match = re.match(rf"^\s*{re.escape(env_name)}\s*=\s*(.*)$", line)
            if match:
                return match.group(1)
        return None

    async def _load_model_secret(self, model: ModelDefinition) -> None:
        env_name = model.api_key_env_name
        if not env_name or os.environ.get(env_name):
            return
        value = await asyncio.to_thread(self._read_dotenv_value, env_name)
        if value:
            os.environ[env_name] = value

    def _read_dotenv_content(self) -> str | None:
        if not self.dotenv_path.exists():
            return None
        return self.dotenv_path.read_text(encoding="utf-8")

    def _restore_dotenv_value(self, env_name: str, value: str | None) -> None:
        lines = (
            self.dotenv_path.read_text(encoding="utf-8").splitlines(keepends=True)
            if self.dotenv_path.exists()
            else []
        )
        lines = [line for line in lines if not re.match(rf"^\s*{re.escape(env_name)}\s*=", line)]
        if value is not None:
            lines.append(f"{env_name}={value}\n")
            os.environ[env_name] = value
        else:
            os.environ.pop(env_name, None)
        temporary = self.dotenv_path.with_suffix(self.dotenv_path.suffix + ".tmp")
        temporary.write_text("".join(lines), encoding="utf-8")
        os.replace(temporary, self.dotenv_path)

    @staticmethod
    def _validate_custom_fields(fields: Mapping[str, Any], secret: str | None = None) -> None:
        for field, label in (
            ("display_name", "显示名称"),
            ("model_name", "实际模型名称"),
            ("api_base_url", "API Base URL"),
            ("api_key_env_name", "API Key 环境变量名"),
        ):
            if not str(fields.get(field, "")).strip():
                raise ValueError(f"{label}不能为空")
        parsed = urlparse(str(fields["api_base_url"]).strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("API Base URL 必须是包含有效主机的 http:// 或 https:// URL")
        if not ENV_NAME_PATTERN.fullmatch(str(fields["api_key_env_name"]).strip()):
            raise ValueError("API Key 环境变量名格式无效")
        if secret is not None and not secret.strip():
            raise ValueError("API Key 不能为空")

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


def _connection_error_message(exc: Exception) -> str:
    status = getattr(exc, "status_code", None)
    response = getattr(exc, "response", None)
    status = status or getattr(response, "status_code", None)
    folded = f"{type(exc).__name__} {exc}".casefold()
    if status == 401 or any(
        marker in folded
        for marker in ("authentication", "unauthorized", "invalid api key", "缺少环境变量")
    ):
        return "模型鉴权失败，请检查该模型的独立 API Key。"
    if status == 403 or "forbidden" in folded or "permission" in folded:
        return "模型访问被拒绝，请检查 API Key 权限和模型授权。"
    if status == 404 or any(
        marker in folded for marker in ("not found", "model_not_found", "does not exist")
    ):
        return "模型或 API 地址不存在，请检查模型名称和 Base URL。"
    if status == 429 or any(marker in folded for marker in ("rate limit", "quota")):
        return "模型服务限流或额度不足，请稍后重试并检查账户额度。"
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)) or "timeout" in folded:
        return "模型连接超时，请检查网络或稍后重试。"
    if any(marker in folded for marker in ("connect", "network", "dns", "nameresolution")):
        return "无法连接模型服务，请检查网络和 API Base URL。"
    return "模型连接测试失败，请检查 API 地址、模型名称和服务状态。"
