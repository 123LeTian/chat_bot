"""配置管理器。"""

from __future__ import annotations

import os
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parents[2]

SENSITIVE_ENV_KEYS = {
    "API_KEY",
    "API_BASE_URL",
    "MODEL_NAME",
    "MOCK_MODE",
    "STORAGE_TYPE",
    "MYSQL_HOST",
    "MYSQL_PORT",
    "MYSQL_USER",
    "MYSQL_PASSWORD",
    "MYSQL_DATABASE",
}

DEFAULT_CONFIG: dict[str, Any] = {
    "storage": {
        "type": "sqlite",
        "sqlite": {"path": "data/sqlite/app.db"},
        "file_backend": {"path": "data/file_backend"},
        "mysql": {
            "host": None,
            "port": None,
            "user": None,
            "password": None,
            "database": None,
        },
    },
    "llm": {
        "default_model": "mock-chat",
        "api_base_url": None,
        "api_key": None,
        "timeout_seconds": 30,
        "max_retries": 2,
        "mock_mode": True,
        "models": [
            {
                "name": "mock-chat",
                "provider": "mock",
                "description": "本地 mock 模型，用于无 API Key 的教学和测试。",
            }
        ],
    },
    "tui": {
        "app_title": "langchain-chat",
        "enable_markdown": True,
        "stream_refresh_per_token": True,
        "input_multiline": True,
    },
    "export": {
        "base_dir": "data/users",
        "markdown_extension": ".md",
        "filename_date_format": "%Y%m%d",
    },
    "logging": {
        "level": "INFO",
        "log_dir": "logs",
        "app_log": "app.jsonl",
        "error_log": "error.jsonl",
        "format": "json",
    },
}


class ConfigError(RuntimeError):
    """配置加载或校验错误。"""


class ConfigManager:
    """按默认值、config.yaml、logging.yaml、.env/环境变量顺序加载配置。"""

    def __init__(
        self,
        project_root: str | Path | None = None,
        config_path: str | Path = "config.yaml",
        logging_config_path: str | Path = "config/logging.yaml",
        env_path: str | Path = ".env",
    ) -> None:
        self.project_root = Path(project_root or PROJECT_ROOT)
        self.config_path = self._resolve(config_path)
        self.logging_config_path = self._resolve(logging_config_path)
        self.env_path = self._resolve(env_path)

    def load(self, *, require_files: bool = True, validate: bool = True) -> dict[str, Any]:
        config = deepcopy(DEFAULT_CONFIG)
        if require_files and not self.config_path.exists():
            raise ConfigError(f"缺失配置文件: {self.config_path}")
        if self.config_path.exists():
            config = _deep_merge(config, self._read_yaml(self.config_path))

        if require_files and not self.logging_config_path.exists():
            raise ConfigError(f"缺失日志配置文件: {self.logging_config_path}")
        if self.logging_config_path.exists():
            config["logging"] = _deep_merge(
                config.get("logging", {}),
                self._read_yaml(self.logging_config_path),
            )

        env_values = self._load_env_values()
        self._apply_env_overrides(config, env_values)
        if validate:
            self._validate(config)
        return config

    def _resolve(self, path: str | Path) -> Path:
        candidate = Path(path)
        return candidate if candidate.is_absolute() else self.project_root / candidate

    def _read_yaml(self, path: Path) -> dict[str, Any]:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ConfigError(f"配置文件顶层必须是映射结构: {path}")
        return loaded

    def _load_env_values(self) -> dict[str, str]:
        values: dict[str, str] = {}
        if self.env_path.exists():
            for key, value in dotenv_values(self.env_path).items():
                if key in SENSITIVE_ENV_KEYS and value is not None:
                    values[key] = value
        for key in SENSITIVE_ENV_KEYS:
            if key in os.environ:
                values[key] = os.environ[key]
        return values

    def _apply_env_overrides(self, config: dict[str, Any], env_values: dict[str, str]) -> None:
        storage = _ensure_mapping(config, "storage")
        llm = _ensure_mapping(config, "llm")
        mysql = _ensure_mapping(storage, "mysql")

        if value := env_values.get("STORAGE_TYPE"):
            storage["type"] = value
        if value := env_values.get("MYSQL_HOST"):
            mysql["host"] = value
        if value := env_values.get("MYSQL_PORT"):
            mysql["port"] = int(value)
        if value := env_values.get("MYSQL_USER"):
            mysql["user"] = value
        if value := env_values.get("MYSQL_PASSWORD"):
            mysql["password"] = value
        if value := env_values.get("MYSQL_DATABASE"):
            mysql["database"] = value

        if value := env_values.get("API_BASE_URL"):
            llm["api_base_url"] = value
        if value := env_values.get("API_KEY"):
            llm["api_key"] = value
        if value := env_values.get("MODEL_NAME"):
            llm["default_model"] = value
        if value := env_values.get("MOCK_MODE"):
            llm["mock_mode"] = _parse_bool(value)

    def _validate(self, config: dict[str, Any]) -> None:
        storage = config.get("storage")
        if not isinstance(storage, dict):
            raise ConfigError("storage 配置必须是映射结构")
        storage_type = storage.get("type")
        if storage_type not in {"sqlite", "mysql", "file"}:
            raise ConfigError("storage.type 必须是 sqlite、mysql 或 file")

        llm = config.get("llm")
        if not isinstance(llm, dict):
            raise ConfigError("llm 配置必须是映射结构")
        if not isinstance(llm.get("default_model"), str) or not llm["default_model"].strip():
            raise ConfigError("llm.default_model 不能为空")
        mock_mode = bool(llm.get("mock_mode", True))
        if not mock_mode and not llm.get("api_key"):
            raise ConfigError("MOCK_MODE=false 时必须配置 API_KEY")

        logging_config = config.get("logging")
        if not isinstance(logging_config, dict):
            raise ConfigError("logging 配置必须是映射结构")
        for key in ("log_dir", "app_log", "error_log"):
            if not isinstance(logging_config.get(key), str) or not logging_config[key].strip():
                raise ConfigError(f"logging.{key} 不能为空")


def _ensure_mapping(config: dict[str, Any], key: str) -> dict[str, Any]:
    value = config.setdefault(key, {})
    if not isinstance(value, dict):
        raise ConfigError(f"{key} 配置必须是映射结构")
    return value


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}
