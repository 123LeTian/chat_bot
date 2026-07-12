"""结构化 JSON 日志。"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SENSITIVE_FIELD_NAMES = {
    "api_key",
    "apikey",
    "authorization",
    "password",
    "mysql_password",
    "database_password",
    "token",
    "secret",
}


class StructuredLogger:
    """写入 JSON Lines 格式的结构化日志。"""

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        project_root: str | Path | None = None,
    ) -> None:
        logging_config = config or {}
        root = Path(project_root or Path(__file__).resolve().parents[2])
        log_dir = Path(str(logging_config.get("log_dir", "logs")))
        self.log_dir = log_dir if log_dir.is_absolute() else root / log_dir
        self.app_log = str(logging_config.get("app_log", "app.jsonl"))
        self.error_log = str(logging_config.get("error_log", "error.jsonl"))
        self.level = str(logging_config.get("level", "INFO")).upper()
        self._write_lock = asyncio.Lock()
        self._closed = False

    async def log_event(
        self,
        event: str,
        message: str,
        *,
        level: str = "INFO",
        user_id: str | None = None,
        session_id: str | None = None,
        error: str | None = None,
        **fields: Any,
    ) -> dict[str, Any]:
        if self._closed:
            raise RuntimeError("结构化日志组件已经关闭")
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level.upper(),
            "event": event,
            "message": message,
            "user_id": user_id,
            "session_id": session_id,
            "error": error,
        }
        record.update(_sanitize(fields))
        async with self._write_lock:
            if self._closed:
                raise RuntimeError("结构化日志组件已经关闭")
            await asyncio.to_thread(self._write, record)
        return record

    async def close(self) -> None:
        """等待在途写入完成，并拒绝关闭后的新日志。"""

        async with self._write_lock:
            self._closed = True

    def _write(self, record: dict[str, Any]) -> None:
        self.log_dir.mkdir(parents=True, exist_ok=True)
        filename = self.error_log if record["level"] in {"ERROR", "CRITICAL"} else self.app_log
        path = self.log_dir / filename
        with path.open("a", encoding="utf-8") as log_file:
            log_file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


def _sanitize(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            normalized = str(key).lower()
            if normalized in SENSITIVE_FIELD_NAMES or any(
                part in normalized for part in ("key", "password", "secret")
            ):
                cleaned[key] = "[REDACTED]"
            else:
                cleaned[key] = _sanitize(item)
        return cleaned
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_sanitize(item) for item in value)
    return value
