"""REQ-001 live acceptance against isolated dev, test, and prod data sources."""

from __future__ import annotations

import asyncio
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from src.core import (
    ChatEngine,
    ChatEngineConfig,
    ConfigManager,
    PresetManager,
    SessionManager,
    UserManager,
)
from src.models.schemas import User, UserConfig, utc_now
from src.storage import StorageFactory
from src.storage.base import StorageBackend
from src.storage.mysql_backend import MySQLBackend

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PREFIX = "requirement_change_round02_"
MYSQL_TABLE_MARKERS = {
    "users": "username",
    "sessions": "title",
    "messages": "content",
    "presets": "name",
    "user_configs": "value",
}


@dataclass
class EnvironmentRun:
    name: str
    config: dict[str, object]
    storage: StorageBackend
    user_manager: UserManager
    username: str
    user_id: str
    session_id: str
    preset_id: str
    export_path: Path


async def _run_business_flow(environment: str, run_id: str) -> EnvironmentRun:
    os.environ["APP_ENV"] = environment
    config = ConfigManager(PROJECT_ROOT).load()
    storage = StorageFactory.create(config)
    await storage.initialize()
    username = f"{PREFIX}{environment}_{run_id}"
    user_manager = UserManager(storage)
    user = await user_manager.create_user(username)
    loaded_user = await storage.get_user_by_username(username)
    assert loaded_user is not None and loaded_user.id == user.id
    assert loaded_user.created_at.tzinfo is not None
    try:
        await storage.create_user(User(username=username))
    except ValueError:
        pass
    else:
        raise AssertionError(f"{environment} did not enforce unique usernames")
    preset_manager = PresetManager(storage, config)
    preset_manager.set_current_user(user)
    await preset_manager.initialize_builtin_presets()
    preset = await preset_manager.create_custom_preset(
        f"{PREFIX}{environment}_preset_{run_id}",
        "Answer using the controlled acceptance preset.",
    )
    await preset_manager.set_user_default(preset.id)
    await storage.set_user_config(
        UserConfig(
            user_id=user.id,
            key="acceptance_marker",
            value=f"{PREFIX}{environment}_config_{run_id}",
        )
    )
    updated_marker = f"{PREFIX}{environment}_config_updated_{run_id}"
    await storage.set_user_config(
        UserConfig(
            user_id=user.id,
            key="acceptance_marker",
            value=updated_marker,
        )
    )
    saved_marker = await storage.get_user_config(user.id, "acceptance_marker")
    assert saved_marker is not None and saved_marker.value == updated_marker
    session_manager = SessionManager(storage, config)
    session_manager.set_current_user(user)
    session = await session_manager.create_session(
        title=f"{PREFIX}{environment}_session_{run_id}",
        model_name="mock-chat",
        preset_id=preset.id,
    )
    engine = ChatEngine(storage, ChatEngineConfig(mock_mode=True, model_name="mock-chat"))

    for turn in (1, 2):
        prompt = f"{PREFIX}{environment}_message_{turn}_{run_id}"
        await session_manager.save_user_message_before_llm(session.id, prompt)
        events = [event async for event in engine.stream_chat(session.id, prompt, preset)]
        chunks = [event.content for event in events if event.type == "chunk"]
        done = events[-1]
        assert chunks and "".join(chunks) == done.content
        assert done.token_stats is not None
        await session_manager.save_ai_message_after_stream(
            session.id,
            done.content,
            completion_tokens=done.token_stats.total_completion_tokens,
        )
        await session_manager.update_session_tokens(
            session.id,
            prompt_tokens=done.token_stats.total_prompt_tokens,
            completion_tokens=done.token_stats.total_completion_tokens,
        )

    loaded_messages = await session_manager.list_messages(session.id)
    assert [message.role for message in loaded_messages] == ["human", "ai", "human", "ai"]
    assert all(message.created_at.tzinfo is not None for message in loaded_messages)
    built_contents = [str(message.content) for message in engine.last_built_messages]
    assert len(built_contents) >= 4
    assert f"{PREFIX}{environment}_message_1_{run_id}" in built_contents
    assert f"{PREFIX}{environment}_message_2_{run_id}" in built_contents
    titled = await session_manager.get_session(session.id)
    assert titled.title == f"{PREFIX}{environment}_message_1_{run_id}"[:30]
    assert titled.total_prompt_tokens == 0
    assert titled.total_completion_tokens == 0
    assert titled.created_at.tzinfo is not None and titled.updated_at.tzinfo is not None
    loaded_preset = await storage.get_preset(preset.id)
    assert loaded_preset is not None and loaded_preset.user_id == user.id
    assert loaded_preset.created_at.tzinfo is not None

    disposable_preset = await preset_manager.create_custom_preset(
        f"{PREFIX}{environment}_disposable_{run_id}",
        "Temporary relationship probe.",
    )
    disposable_session = await session_manager.create_session(
        title="preset relationship probe",
        model_name="mock-chat",
        preset_id=disposable_preset.id,
    )
    assert disposable_session.id != session.id
    await preset_manager.delete_custom_preset(disposable_preset.id, confirm=True)
    detached_session = await session_manager.get_session(disposable_session.id)
    assert detached_session.preset_id is None
    await session_manager.delete_session(disposable_session.id, confirm=True)

    switched_model = f"mock-chat-{environment}-switched"
    engine.switch_model(switched_model)
    switched = await session_manager.switch_session_model(session.id, switched_model)
    assert switched.model_name == engine.model_name
    matches = await session_manager.search_messages(f"{environment}_message")
    assert len(matches) == 2 and all(match.session_id == session.id for match in matches)
    final_title = f"{PREFIX}{environment}_renamed_{run_id}"
    renamed = await session_manager.rename_session(session.id, final_title)
    assert renamed.title == final_title
    export_path = await session_manager.export_session_markdown(session.id)
    if not export_path.exists():
        raise AssertionError(f"{environment} export was not created")
    exported = await asyncio.to_thread(export_path.read_text, encoding="utf-8")
    assert all(message.content in exported for message in loaded_messages)
    return EnvironmentRun(
        name=environment,
        config=config,
        storage=storage,
        user_manager=user_manager,
        username=username,
        user_id=user.id,
        session_id=session.id,
        preset_id=preset.id,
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


async def _cleanup_incomplete_run(environment: str, run_id: str) -> None:
    os.environ["APP_ENV"] = environment
    config = ConfigManager(PROJECT_ROOT).load()
    storage = StorageFactory.create(config)
    await storage.initialize()
    try:
        username = f"{PREFIX}{environment}_{run_id}"
        user = await storage.get_user_by_username(username)
        if user is not None:
            await UserManager(storage).delete_user(user.id, confirm=True)
    finally:
        await storage.close()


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
            assert location[0] == prod.storage.database
            assert location[1] == 0


async def _query_prod_marker_counts(prod: EnvironmentRun) -> dict[str, int]:
    if not isinstance(prod.storage, MySQLBackend) or prod.storage._pool is None:
        raise AssertionError("prod did not create a real MySQL connection pool")
    counts: dict[str, int] = {}
    async with prod.storage._pool.acquire() as connection:
        async with connection.cursor() as cursor:
            for table, column in MYSQL_TABLE_MARKERS.items():
                await cursor.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE {column} LIKE %s",
                    (f"{PREFIX}%",),
                )
                row = await cursor.fetchone()
                assert row is not None
                counts[table] = int(row[0])
    return counts


async def _verify_prod_writes(prod: EnvironmentRun) -> None:
    counts = await _query_prod_marker_counts(prod)
    assert counts == {
        "users": 1,
        "sessions": 1,
        "messages": 2,
        "presets": 1,
        "user_configs": 1,
    }


async def _verify_prod_zero_residue(prod: EnvironmentRun) -> None:
    counts = await _query_prod_marker_counts(prod)
    assert counts == dict.fromkeys(MYSQL_TABLE_MARKERS, 0)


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
        await _verify_prod_writes(runs[-1])
        checks.append("prod_five_entity_writes=passed")
        await _verify_mysql_transaction(runs[-1], run_id)
        checks.append("prod_transaction=passed")
    finally:
        for run in reversed(runs):
            try:
                await run.user_manager.delete_user(run.user_id, confirm=True)
            finally:
                await run.storage.close()
                shutil.rmtree(run.export_path.parent, ignore_errors=True)
        completed_environments = {run.name for run in runs}
        for environment in ("dev", "test", "prod"):
            if environment not in completed_environments:
                await _cleanup_incomplete_run(environment, run_id)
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
            session_id="",
            preset_id="",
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
