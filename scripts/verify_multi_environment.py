"""REQ-001 live acceptance against isolated dev, test, and prod data sources."""

from __future__ import annotations

import asyncio
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from src.core import ChatEngine, ChatEngineConfig, ConfigManager, SessionManager, UserManager
from src.models.schemas import utc_now
from src.storage import StorageFactory
from src.storage.base import StorageBackend
from src.storage.mysql_backend import MySQLBackend

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PREFIX = "requirement_change_round01_"


@dataclass
class EnvironmentRun:
    name: str
    config: dict[str, object]
    storage: StorageBackend
    user_manager: UserManager
    username: str
    user_id: str
    export_path: Path


async def _run_business_flow(environment: str, run_id: str) -> EnvironmentRun:
    os.environ["APP_ENV"] = environment
    config = ConfigManager(PROJECT_ROOT).load()
    storage = StorageFactory.create(config)
    await storage.initialize()
    username = f"{PREFIX}{environment}_{run_id}"
    user_manager = UserManager(storage)
    user = await user_manager.create_user(username)
    session_manager = SessionManager(storage, config)
    session_manager.set_current_user(user)
    session = await session_manager.create_session(
        title=f"{environment} acceptance",
        model_name="mock-chat",
    )
    prompt = f"{PREFIX}{environment}_message_{run_id}"
    await session_manager.save_user_message_before_llm(session.id, prompt)
    engine = ChatEngine(storage, ChatEngineConfig(mock_mode=True, model_name="mock-chat"))
    events = [event async for event in engine.stream_chat(session.id, prompt)]
    done = events[-1]
    await session_manager.save_ai_message_after_stream(
        session.id,
        done.content,
        completion_tokens=done.token_stats.total_completion_tokens,
    )
    export_path = await session_manager.export_session_markdown(session.id)
    if not export_path.exists():
        raise AssertionError(f"{environment} export was not created")
    return EnvironmentRun(
        name=environment,
        config=config,
        storage=storage,
        user_manager=user_manager,
        username=username,
        user_id=user.id,
        export_path=export_path,
    )


async def _verify_cross_isolation(runs: list[EnvironmentRun]) -> None:
    for run in runs:
        for candidate in runs:
            found = await run.storage.get_user_by_username(candidate.username)
            if run.name == candidate.name:
                assert found is not None
            else:
                assert found is None


async def _verify_mysql_transaction(prod: EnvironmentRun, run_id: str) -> None:
    if not isinstance(prod.storage, MySQLBackend) or prod.storage._pool is None:
        raise AssertionError("prod did not create a real MySQL connection pool")
    rollback_id = f"{PREFIX}rollback_id_{run_id}"
    rollback_username = f"{PREFIX}rollback_{run_id}"
    timestamp = utc_now().isoformat()
    async with prod.storage._pool.acquire() as connection:
        async with connection.cursor() as cursor:
            await connection.begin()
            await cursor.execute(
                """
                INSERT INTO users (
                    id, username, default_model, default_preset_id, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (rollback_id, rollback_username, "mock-chat", None, timestamp, timestamp),
            )
            await connection.rollback()
            await cursor.execute("SELECT COUNT(*) FROM users WHERE id = %s", (rollback_id,))
            row = await cursor.fetchone()
            assert row is not None and row[0] == 0
            await cursor.execute("SELECT DATABASE(), @@autocommit")
            location = await cursor.fetchone()
            assert location is not None
            assert location[0] == "req001_isolated"
            assert location[1] == 0


async def _verify_prod_zero_residue(prod: EnvironmentRun) -> None:
    if not isinstance(prod.storage, MySQLBackend) or prod.storage._pool is None:
        raise AssertionError("prod did not create a real MySQL connection pool")
    async with prod.storage._pool.acquire() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute(
                "SELECT COUNT(*) FROM users WHERE username LIKE %s",
                (f"{PREFIX}%",),
            )
            row = await cursor.fetchone()
            assert row is not None and row[0] == 0


async def main() -> int:
    original_environment = os.environ.get("APP_ENV")
    run_id = uuid4().hex[:12]
    runs: list[EnvironmentRun] = []
    checks: list[str] = []
    try:
        for environment in ("dev", "test", "prod"):
            runs.append(await _run_business_flow(environment, run_id))
            checks.append(f"{environment}_flow=passed")
        await _verify_cross_isolation(runs)
        checks.append("cross_isolation=passed")
        await _verify_mysql_transaction(runs[-1], run_id)
        checks.append("prod_transaction=passed")
    finally:
        for run in reversed(runs):
            try:
                await run.user_manager.delete_user(run.user_id, confirm=True)
            finally:
                await run.storage.close()
                shutil.rmtree(run.export_path.parent, ignore_errors=True)
        if original_environment is None:
            os.environ.pop("APP_ENV", None)
        else:
            os.environ["APP_ENV"] = original_environment

    os.environ["APP_ENV"] = "prod"
    prod_config = ConfigManager(PROJECT_ROOT).load()
    prod_storage = StorageFactory.create(prod_config)
    await prod_storage.initialize()
    try:
        zero_residue_run = EnvironmentRun(
            name="prod",
            config=prod_config,
            storage=prod_storage,
            user_manager=UserManager(prod_storage),
            username="",
            user_id="",
            export_path=PROJECT_ROOT,
        )
        await _verify_prod_zero_residue(zero_residue_run)
        checks.append("prod_cleanup_zero_residue=passed")
    finally:
        await prod_storage.close()
        if original_environment is None:
            os.environ.pop("APP_ENV", None)
        else:
            os.environ["APP_ENV"] = original_environment

    print(" ".join(checks))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
