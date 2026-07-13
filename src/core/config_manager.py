"""配置管理器。"""

from __future__ import annotations

import os
from copy import deepcopy
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]

class EnvironmentSettings(BaseSettings):
    """Typed environment overrides loaded from .env and the process."""

    model_config = SettingsConfigDict(extra="ignore", case_sensitive=True)

    api_key: str | None = Field(default=None, alias="API_KEY")
    api_base_url: str | None = Field(default=None, alias="API_BASE_URL")
    model_name: str | None = Field(default=None, alias="MODEL_NAME")
    mock_mode: bool | None = Field(default=None, alias="MOCK_MODE")
    storage_type: str | None = Field(default=None, alias="STORAGE_TYPE")
    mysql_host: str | None = Field(default=None, alias="MYSQL_HOST")
    mysql_port: int | None = Field(default=None, alias="MYSQL_PORT")
    mysql_user: str | None = Field(default=None, alias="MYSQL_USER")
    mysql_password: str | None = Field(default=None, alias="MYSQL_PASSWORD")
    mysql_database: str | None = Field(default=None, alias="MYSQL_DATABASE")

    @field_validator("*", mode="before")
    @classmethod
    def empty_string_is_unset(cls, value: object) -> object:
        return None if isinstance(value, str) and not value.strip() else value


class ConfigSection(BaseModel):
    """Base class that preserves supported extension keys."""

    model_config = ConfigDict(extra="allow")


class SQLiteSettings(ConfigSection):
    path: str = "data/sqlite/app.db"


class FileBackendSettings(ConfigSection):
    path: str = "data/file_backend"


class MySQLSettings(ConfigSection):
    host: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)
    user: str | None = None
    password: str | None = None
    database: str | None = None

    @field_validator("*", mode="before")
    @classmethod
    def unresolved_placeholder_is_unset(cls, value: object) -> object:
        if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
            return None
        return value


class StorageSettings(ConfigSection):
    type: Literal["sqlite", "mysql", "file"] = "sqlite"
    sqlite: SQLiteSettings = Field(default_factory=SQLiteSettings)
    file_backend: FileBackendSettings = Field(default_factory=FileBackendSettings)
    mysql: MySQLSettings = Field(default_factory=MySQLSettings)


class LLMProviderSettings(ConfigSection):
    name: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    description: str = ""


class LLMSettings(ConfigSection):
    default_model: str = Field(default="mock-chat", min_length=1)
    api_base_url: str | None = None
    api_key: str | None = None
    timeout_seconds: float = Field(default=30, gt=0)
    max_retries: int = Field(default=2, ge=0)
    mock_mode: bool = True
    models: list[LLMProviderSettings] = Field(default_factory=list)


class TUISettings(ConfigSection):
    app_title: str = Field(default="langchain-chat", min_length=1)
    enable_markdown: bool = True
    stream_refresh_per_token: bool = True
    input_multiline: bool = True


class ExportSettings(ConfigSection):
    base_dir: str = Field(default="data/users", min_length=1)
    markdown_extension: str = Field(default=".md", pattern=r"^\.[A-Za-z0-9]+$")
    filename_date_format: str = Field(default="%Y%m%d", min_length=1)


class LoggingSettings(ConfigSection):
    level: str = Field(default="INFO", min_length=1)
    log_dir: str = Field(default="logs", min_length=1)
    app_log: str = Field(default="app.jsonl", min_length=1)
    error_log: str = Field(default="error.jsonl", min_length=1)
    format: Literal["json"] = "json"


class AppSettings(ConfigSection):
    env: Literal["dev", "test", "prod"] = "dev"


class ApplicationSettings(BaseSettings):
    """Typed representation of merged YAML and environment configuration."""

    model_config = SettingsConfigDict(extra="allow")

    app: AppSettings = Field(default_factory=AppSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    tui: TUISettings = Field(default_factory=TUISettings)
    export: ExportSettings = Field(default_factory=ExportSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
DEFAULT_CONFIG: dict[str, Any] = {
    "app": {"env": "dev"},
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
    """Load safe defaults, base/environment YAML, environment secrets, then process env."""

    def __init__(
        self,
        project_root: str | Path | None = None,
        config_path: str | Path = "config.yaml",
        logging_config_path: str | Path = "config/logging.yaml",
        env_path: str | Path | None = None,
    ) -> None:
        self.project_root = Path(project_root or PROJECT_ROOT)
        self.config_path = self._resolve(config_path)
        self.logging_config_path = self._resolve(logging_config_path)
        self.environment = self._select_environment()
        self.environment_config_path = self.project_root / f"config.{self.environment}.yaml"
        self.env_path = (
            self._resolve(env_path)
            if env_path is not None
            else self.project_root / f".env.{self.environment}"
        )

    def load(self, *, require_files: bool = True, validate: bool = True) -> dict[str, Any]:
        config = deepcopy(DEFAULT_CONFIG)
        if require_files and not self.config_path.exists():
            raise ConfigError(f"缺失配置文件: {self.config_path}")
        if self.config_path.exists():
            config = _deep_merge(config, self._read_yaml(self.config_path))

        if require_files and not self.environment_config_path.exists():
            raise ConfigError(f"缺失环境配置文件: {self.environment_config_path}")
        if self.environment_config_path.exists():
            config = _deep_merge(config, self._read_yaml(self.environment_config_path))
        config["app"] = _deep_merge(config.get("app", {}), {"env": self.environment})
        config["dotenv_path"] = str(self.env_path)
        config["dotenv_template_path"] = str(
            self.project_root / f".env.{self.environment}.example"
        )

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
            try:
                config = ApplicationSettings.model_validate(config).model_dump(mode="python")
            except ValidationError as exc:
                raise ConfigError("配置文件字段类型或取值无效") from exc
            self._validate(config)
        return config

    def _resolve(self, path: str | Path) -> Path:
        candidate = Path(path)
        return candidate if candidate.is_absolute() else self.project_root / candidate

    @staticmethod
    def _select_environment() -> Literal["dev", "test", "prod"]:
        value = os.environ.get("APP_ENV", "dev")
        if value not in {"dev", "test", "prod"}:
            raise ConfigError("APP_ENV 必须严格设置为 dev、test 或 prod")
        return value  # type: ignore[return-value]

    def _read_yaml(self, path: Path) -> dict[str, Any]:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(loaded, dict):
            raise ConfigError(f"配置文件顶层必须是映射结构: {path}")
        return loaded

    def _load_env_values(self) -> dict[str, object]:
        try:
            settings = EnvironmentSettings(
                _env_file=self.env_path if self.env_path.exists() else None,
                _env_file_encoding="utf-8",
            )
        except ValidationError as exc:
            raise ConfigError("环境变量配置格式无效，请检查布尔值和端口等字段") from exc
        return settings.model_dump(by_alias=True, exclude_none=True)

    def _apply_env_overrides(self, config: dict[str, Any], env_values: dict[str, object]) -> None:
        storage = _ensure_mapping(config, "storage")
        llm = _ensure_mapping(config, "llm")
        mysql = _ensure_mapping(storage, "mysql")

        if value := env_values.get("STORAGE_TYPE"):
            storage["type"] = value
        if value := env_values.get("MYSQL_HOST"):
            mysql["host"] = value
        if value := env_values.get("MYSQL_PORT"):
            mysql["port"] = value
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
        if (value := env_values.get("MOCK_MODE")) is not None:
            llm["mock_mode"] = value

    def _validate(self, config: dict[str, Any]) -> None:
        storage = config.get("storage")
        if not isinstance(storage, dict):
            raise ConfigError("storage 配置必须是映射结构")
        storage_type = storage.get("type")
        if storage_type not in {"sqlite", "mysql", "file"}:
            raise ConfigError("storage.type 必须是 sqlite、mysql 或 file")
        if self.environment == "prod":
            if storage_type != "mysql":
                raise ConfigError("prod 环境必须使用 MySQL 存储")
            mysql = storage.get("mysql")
            required = ("host", "port", "user", "password", "database")
            if not isinstance(mysql, dict) or any(not mysql.get(key) for key in required):
                raise ConfigError("prod 环境缺少必需的 MySQL 配置")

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
