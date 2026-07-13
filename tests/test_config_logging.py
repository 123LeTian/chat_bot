from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator

import pytest

from src.core import (
    ChatEngine,
    ChatEngineConfig,
    ConfigManager,
    SessionManager,
    StructuredLogger,
    UserManager,
)
from src.core.config_manager import ConfigError, EnvironmentSettings
from src.storage import SQLiteBackend


def _write_environment_yaml(root, env: str = "test", content: str = "{}\n") -> None:
    (root / f"config.{env}.yaml").write_text(content, encoding="utf-8")


def test_config_manager_loads_yaml_logging_and_env_overrides(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text(
        """
storage:
  type: sqlite
  sqlite:
    path: custom.db
llm:
  default_model: yaml-model
  mock_mode: true
  timeout_seconds: 9
  max_retries: 4
export:
  base_dir: exports
""",
        encoding="utf-8",
    )
    (tmp_path / "config" / "logging.yaml").write_text(
        """
level: DEBUG
log_dir: runtime-logs
app_log: app-events.jsonl
error_log: errors.jsonl
format: json
""",
        encoding="utf-8",
    )
    _write_environment_yaml(tmp_path)
    (tmp_path / ".env.test").write_text(
        """
MODEL_NAME=env-model
MOCK_MODE=true
API_BASE_URL=https://example.test/v1
MYSQL_PASSWORD=secret-db-password
""",
        encoding="utf-8",
    )
    monkeypatch.delenv("API_KEY", raising=False)

    config = ConfigManager(tmp_path).load()
    chat_config = ChatEngineConfig.from_mapping(config)

    assert config["storage"]["sqlite"]["path"] == "custom.db"
    assert config["storage"]["mysql"]["password"] == "secret-db-password"
    assert config["logging"]["app_log"] == "app-events.jsonl"
    assert chat_config.model_name == "env-model"
    assert chat_config.api_base_url == "https://example.test/v1"
    assert chat_config.mock_mode is True
    assert chat_config.timeout_seconds == 9
    assert chat_config.max_retries == 4


def test_environment_settings_types_and_process_precedence(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "MOCK_MODE=true\nMYSQL_PORT=3306\nMODEL_NAME=file-model\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("MODEL_NAME", "process-model")

    settings = EnvironmentSettings(_env_file=env_path, _env_file_encoding="utf-8")

    assert settings.mock_mode is True
    assert settings.mysql_port == 3306
    assert settings.model_name == "process-model"


def test_config_manager_rejects_invalid_typed_environment_without_echoing_value(
    tmp_path,
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text("storage:\n  type: sqlite\n", encoding="utf-8")
    (tmp_path / "config" / "logging.yaml").write_text("log_dir: logs\n", encoding="utf-8")
    _write_environment_yaml(tmp_path)
    invalid_value = "not-a-secret-port"
    (tmp_path / ".env.test").write_text(f"MYSQL_PORT={invalid_value}\n", encoding="utf-8")

    with pytest.raises(ConfigError, match="环境变量配置格式无效") as error:
        ConfigManager(tmp_path).load()

    assert invalid_value not in str(error.value)


def test_config_manager_validates_complete_yaml_tree(tmp_path) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text(
        """
storage:
  type: sqlite
llm:
  default_model: mock-chat
  timeout_seconds: invalid-timeout
export:
  markdown_extension: markdown
""",
        encoding="utf-8",
    )
    (tmp_path / "config" / "logging.yaml").write_text(
        "log_dir: logs\nformat: json\n",
        encoding="utf-8",
    )
    _write_environment_yaml(tmp_path)

    with pytest.raises(ConfigError, match="配置文件字段类型或取值无效"):
        ConfigManager(tmp_path).load()


def test_app_env_defaults_to_dev_and_rejects_invalid_values(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text("storage:\n  type: sqlite\n", encoding="utf-8")
    (tmp_path / "config" / "logging.yaml").write_text("log_dir: logs\n", encoding="utf-8")
    _write_environment_yaml(tmp_path)
    monkeypatch.delenv("APP_ENV", raising=False)
    _write_environment_yaml(tmp_path, "dev")
    manager = ConfigManager(tmp_path)
    assert manager.environment == "dev"
    assert manager.load()["app"]["env"] == "dev"

    for invalid in ("", "DEV", "staging", " dev"):
        monkeypatch.setenv("APP_ENV", invalid)
        with pytest.raises(ConfigError, match="APP_ENV"):
            ConfigManager(tmp_path)


def test_environment_yaml_deep_merge_and_environment_secret_isolation(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text(
        "llm:\n  default_model: base\n  timeout_seconds: 17\n  max_retries: 5\n",
        encoding="utf-8",
    )
    (tmp_path / "config" / "logging.yaml").write_text("log_dir: logs\n", encoding="utf-8")
    for env in ("dev", "test", "prod"):
        storage = "mysql" if env == "prod" else "sqlite"
        extra = (
            "  mysql:\n    host: host\n    port: 3306\n    user: user\n"
            "    password: password\n    database: db\n"
            if env == "prod"
            else f"  sqlite:\n    path: {env}.db\n"
        )
        _write_environment_yaml(
            tmp_path,
            env,
            f"storage:\n  type: {storage}\n{extra}llm:\n  default_model: {env}-yaml\n",
        )
        (tmp_path / f".env.{env}").write_text(
            f"MODEL_NAME={env}-secret-sentinel\nMOCK_MODE=true\n", encoding="utf-8"
        )

    for env in ("dev", "test", "prod"):
        monkeypatch.setenv("APP_ENV", env)
        monkeypatch.delenv("MODEL_NAME", raising=False)
        config = ConfigManager(tmp_path).load()
        assert config["llm"]["default_model"] == f"{env}-secret-sentinel"
        assert config["llm"]["timeout_seconds"] == 17
        assert config["llm"]["max_retries"] == 5

    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("MODEL_NAME", "process-model")
    assert ConfigManager(tmp_path).load()["llm"]["default_model"] == "process-model"

    monkeypatch.setenv("MOCK_MODE", "false")
    monkeypatch.setenv("API_KEY", "configured-test-placeholder")
    assert ConfigManager(tmp_path).load()["llm"]["mock_mode"] is False


def test_prod_requires_complete_mysql_configuration(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config.yaml").write_text("storage:\n  type: sqlite\n", encoding="utf-8")
    (tmp_path / "config" / "logging.yaml").write_text("log_dir: logs\n", encoding="utf-8")
    _write_environment_yaml(tmp_path, "prod", "storage:\n  type: mysql\n")
    monkeypatch.setenv("APP_ENV", "prod")
    for name in ("MYSQL_HOST", "MYSQL_PORT", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE"):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ConfigError, match="缺少必需的 MySQL"):
        ConfigManager(tmp_path).load()


async def test_structured_logger_writes_jsonl_and_redacts_sensitive_fields(tmp_path) -> None:
    logger = StructuredLogger(
        {
            "log_dir": "logs",
            "app_log": "app.jsonl",
            "error_log": "error.jsonl",
        },
        tmp_path,
    )

    record = await logger.log_event(
        "config_checked",
        "config checked",
        api_key="real-api-key",
        mysql_password="real-db-password",
        nested={"secret": "real-secret", "safe": "value"},
    )

    log_path = tmp_path / "logs" / "app.jsonl"
    written = json.loads(log_path.read_text(encoding="utf-8").strip())

    assert record["event"] == "config_checked"
    assert written["api_key"] == "[REDACTED]"
    assert written["mysql_password"] == "[REDACTED]"
    assert written["nested"]["secret"] == "[REDACTED]"
    assert written["nested"]["safe"] == "value"
    assert "real-api-key" not in log_path.read_text(encoding="utf-8")
    assert "real-db-password" not in log_path.read_text(encoding="utf-8")
    await logger.close()


async def test_business_path_moves_log_file_io_off_event_loop_thread(
    backend,
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    structured_logger = StructuredLogger({"log_dir": "logs"}, tmp_path)
    event_loop_thread = threading.get_ident()
    writer_threads: list[int] = []
    original_write = structured_logger._write

    def recording_write(record) -> None:
        writer_threads.append(threading.get_ident())
        original_write(record)

    monkeypatch.setattr(structured_logger, "_write", recording_write)
    user_manager = UserManager(backend, structured_logger)

    await user_manager.create_user("async-boundary-user")
    await structured_logger.close()

    assert writer_threads
    assert all(thread_id != event_loop_thread for thread_id in writer_threads)
    record = json.loads((tmp_path / "logs" / "app.jsonl").read_text(encoding="utf-8"))
    assert record["event"] == "user_created"


async def test_tui_startup_moves_config_file_io_off_event_loop_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.main as main_module

    event_loop_thread = threading.get_ident()
    loader_threads: list[int] = []

    def controlled_loader():
        loader_threads.append(threading.get_ident())
        raise RuntimeError("stop after config boundary")

    monkeypatch.setattr(main_module, "load_config", controlled_loader)

    with pytest.raises(RuntimeError, match="config boundary"):
        await main_module.run_tui()

    assert loader_threads
    assert all(thread_id != event_loop_thread for thread_id in loader_threads)


async def test_concurrent_logging_writes_complete_json_lines_and_flushes_on_close(tmp_path) -> None:
    structured_logger = StructuredLogger({"log_dir": "nested/logs"}, tmp_path)
    event_count = 100

    pending_writes = [
        asyncio.create_task(
            structured_logger.log_event(
                "concurrent_event",
                "并发日志",
                sequence=index,
                nested={"api_key": f"secret-{index}", "safe": index},
            )
        )
        for index in range(event_count)
    ]
    await asyncio.sleep(0)
    await structured_logger.close()
    await asyncio.gather(*pending_writes)

    lines = (tmp_path / "nested" / "logs" / "app.jsonl").read_text(
        encoding="utf-8"
    ).splitlines()
    records = [json.loads(line) for line in lines]
    assert len(records) == event_count
    assert {record["sequence"] for record in records} == set(range(event_count))
    assert all(record["nested"]["api_key"] == "[REDACTED]" for record in records)
    assert all(record["nested"]["safe"] == record["sequence"] for record in records)

    with pytest.raises(RuntimeError, match="已经关闭"):
        await structured_logger.log_event("late_event", "关闭后的日志")


async def test_structured_logger_write_failure_is_propagated_and_close_remains_safe(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    structured_logger = StructuredLogger({"log_dir": "logs"}, tmp_path)

    def failing_write(_record) -> None:
        raise OSError("受控写入失败")

    monkeypatch.setattr(structured_logger, "_write", failing_write)
    with pytest.raises(OSError, match="受控写入失败"):
        await structured_logger.log_event("write_failed", "写入失败")

    await structured_logger.close()


@pytest.fixture
async def backend(tmp_path) -> AsyncIterator[SQLiteBackend]:
    storage = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await storage.initialize()
    try:
        yield storage
    finally:
        await storage.close()


async def test_required_structured_events_are_emitted(backend, tmp_path) -> None:
    structured_logger = StructuredLogger({"log_dir": "logs"}, tmp_path)
    user_manager = UserManager(backend, structured_logger)
    user = await user_manager.create_user("event-user")
    await user_manager.switch_user("event-user")

    session_manager = SessionManager(
        backend,
        {"export": {"base_dir": str(tmp_path / "users")}},
        structured_logger,
    )
    session_manager.set_current_user(user)
    session = await session_manager.create_session()
    await session_manager.save_user_message_before_llm(session.id, "hello events")

    chat_engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=True, model_name="mock-chat"),
        logger=structured_logger,
    )
    events = [event async for event in chat_engine.stream_chat(session.id, "hello events")]
    done_event = events[-1]
    await session_manager.save_ai_message_after_stream(
        session.id,
        done_event.content,
        completion_tokens=done_event.token_stats.total_completion_tokens,
    )
    await session_manager.export_session_markdown(session.id)

    app_log = (tmp_path / "logs" / "app.jsonl").read_text(encoding="utf-8")
    emitted = [json.loads(line)["event"] for line in app_log.splitlines()]

    for event_name in (
        "user_created",
        "user_switched",
        "session_created",
        "message_saved",
        "llm_call_started",
        "export_created",
    ):
        assert event_name in emitted


async def test_llm_failure_event_is_emitted(backend, tmp_path) -> None:
    structured_logger = StructuredLogger({"log_dir": "logs"}, tmp_path)
    engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=True, max_retries=0),
        model=FailingModel(),
        logger=structured_logger,
    )

    with pytest.raises(Exception, match="LLM"):
        _ = [event async for event in engine.stream_chat("session-id", "hello")]

    error_log = (tmp_path / "logs" / "error.jsonl").read_text(encoding="utf-8")
    assert json.loads(error_log.splitlines()[-1])["event"] == "llm_call_failed"


class FailingModel:
    async def astream(self, messages):
        raise RuntimeError("boom")
        yield ""
