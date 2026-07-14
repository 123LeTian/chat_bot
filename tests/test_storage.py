from __future__ import annotations

import inspect
import os
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest

from src.models.schemas import Message, Preset, Session, User, UserConfig
from src.storage import FileBackend, MySQLBackend, SQLiteBackend, StorageBackend, StorageFactory


@pytest.fixture
async def sqlite_backend(tmp_path) -> AsyncIterator[SQLiteBackend]:
    backend = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await backend.initialize()
    try:
        yield backend
    finally:
        await backend.close()


async def test_sqlite_initialize_creates_database(tmp_path) -> None:
    db_path = tmp_path / "sqlite" / "app.db"
    backend = SQLiteBackend({"storage": {"sqlite": {"path": str(db_path)}}})

    await backend.initialize()
    await backend.close()

    assert db_path.exists()


async def test_sqlite_user_preset_session_message_and_cascade(sqlite_backend) -> None:
    alice = await sqlite_backend.create_user(User(username="alice"))
    bob = await sqlite_backend.create_user(User(username="bob"))

    with pytest.raises(ValueError, match="用户已存在"):
        await sqlite_backend.create_user(User(username="alice"))

    builtin = await sqlite_backend.create_preset(
        Preset(
            name="系统助手",
            description="builtin",
            system_prompt="你是系统助手。",
            is_builtin=True,
        )
    )
    alice_preset = await sqlite_backend.create_preset(
        Preset(
            user_id=alice.id,
            name="Alice 助手",
            description="private",
            system_prompt="你只服务 Alice。",
        )
    )
    bob_preset = await sqlite_backend.create_preset(
        Preset(
            user_id=bob.id,
            name="Bob 助手",
            description="private",
            system_prompt="你只服务 Bob。",
        )
    )

    alice_presets = await sqlite_backend.list_presets(alice.id)
    assert {preset.id for preset in alice_presets} == {builtin.id, alice_preset.id}
    assert bob_preset.id not in {preset.id for preset in alice_presets}

    alice_session = await sqlite_backend.create_session(
        Session(
            user_id=alice.id,
            title="第一轮",
            model_name="mock-chat",
            preset_id=alice_preset.id,
        )
    )
    bob_session = await sqlite_backend.create_session(
        Session(user_id=bob.id, title="Bob 轮次", model_name="mock-chat")
    )

    assert [session.id for session in await sqlite_backend.list_sessions(alice.id)] == [
        alice_session.id
    ]

    human = await sqlite_backend.add_message(
        Message(session_id=alice_session.id, role="human", content="shared keyword from alice")
    )
    ai = await sqlite_backend.add_message(
        Message(
            session_id=alice_session.id,
            role="ai",
            content="answer for alice",
            completion_tokens=9,
        )
    )
    await sqlite_backend.add_message(
        Message(session_id=bob_session.id, role="human", content="shared keyword from bob")
    )

    messages = await sqlite_backend.list_messages(alice_session.id)
    assert [message.id for message in messages] == [human.id, ai.id]

    search_results = await sqlite_backend.search_messages(alice.id, "shared keyword")
    assert [message.session_id for message in search_results] == [alice_session.id]

    renamed = await sqlite_backend.rename_session(alice_session.id, "重命名会话")
    assert renamed.title == "重命名会话"

    updated_model = await sqlite_backend.update_session_model(alice_session.id, "mock-next")
    assert updated_model.model_name == "mock-next"
    assert (await sqlite_backend.get_session(alice_session.id)).model_name == "mock-next"
    assert (await sqlite_backend.list_sessions(alice.id))[0].model_name == "mock-next"
    assert [message.id for message in await sqlite_backend.list_messages(alice_session.id)] == [
        human.id,
        ai.id,
    ]

    stats = await sqlite_backend.update_session_tokens(
        alice_session.id,
        prompt_tokens=3,
        completion_tokens=5,
    )
    assert stats.total_prompt_tokens == 3
    assert stats.total_completion_tokens == 5

    saved_config = await sqlite_backend.set_user_config(
        UserConfig(user_id=alice.id, key="theme", value="dark")
    )
    assert saved_config.value == "dark"
    assert (await sqlite_backend.get_user_config(alice.id, "theme")).value == "dark"

    await sqlite_backend.delete_session(alice_session.id)
    assert await sqlite_backend.get_session(alice_session.id) is None
    assert await sqlite_backend.list_messages(alice_session.id) == []

    other_session = await sqlite_backend.create_session(
        Session(user_id=alice.id, title="待删除用户会话", model_name="mock-chat")
    )
    await sqlite_backend.add_message(
        Message(session_id=other_session.id, role="human", content="delete me")
    )
    await sqlite_backend.delete_user(alice.id)

    assert await sqlite_backend.get_user_by_id(alice.id) is None
    assert await sqlite_backend.list_sessions(alice.id) == []
    assert await sqlite_backend.list_messages(other_session.id) == []
    assert await sqlite_backend.get_preset(alice_preset.id) is None
    assert await sqlite_backend.get_user_config(alice.id, "theme") is None
    assert await sqlite_backend.get_user_by_id(bob.id) == bob


async def test_file_backend_basic_create_list_add_search(tmp_path) -> None:
    backend = FileBackend({"storage": {"file_backend": {"path": str(tmp_path)}}})
    await backend.initialize()
    try:
        alice = await backend.create_user(User(username="file-alice"))
        bob = await backend.create_user(User(username="file-bob"))
        builtin = await backend.create_preset(
            Preset(
                name="系统预设",
                description="builtin",
                system_prompt="你是系统预设。",
                is_builtin=True,
            )
        )
        private = await backend.create_preset(
            Preset(
                user_id=alice.id,
                name="私有预设",
                description="private",
                system_prompt="你是私有预设。",
            )
        )
        session = await backend.create_session(
            Session(user_id=alice.id, title="文件会话", model_name="mock-chat")
        )
        await backend.create_session(
            Session(user_id=bob.id, title="隔离会话", model_name="mock-chat")
        )
        await backend.add_message(
            Message(session_id=session.id, role="human", content="file keyword alice")
        )

        assert [user.username for user in await backend.list_users()] == ["file-alice", "file-bob"]
        assert {preset.id for preset in await backend.list_presets(alice.id)} == {
            builtin.id,
            private.id,
        }
        assert [item.id for item in await backend.list_sessions(alice.id)] == [session.id]
        assert [item.content for item in await backend.list_messages(session.id)] == [
            "file keyword alice"
        ]
        updated_model = await backend.update_session_model(session.id, "file-model-next")
        assert updated_model.model_name == "file-model-next"
        assert (await backend.get_session(session.id)).model_name == "file-model-next"
        assert [item.model_name for item in await backend.list_sessions(alice.id)] == [
            "file-model-next"
        ]
        assert [item.content for item in await backend.list_messages(session.id)] == [
            "file keyword alice"
        ]
        assert [item.session_id for item in await backend.search_messages(alice.id, "keyword")] == [
            session.id
        ]
    finally:
        await backend.close()


def test_storage_factory_returns_configured_backends(tmp_path) -> None:
    sqlite = StorageFactory.create(
        {"storage": {"type": "sqlite", "sqlite": {"path": str(tmp_path / "app.db")}}}
    )
    file_backend = StorageFactory.create(
        {"storage": {"type": "file", "file_backend": {"path": str(tmp_path / "file")}}}
    )
    mysql = StorageFactory.create({"storage": {"type": "mysql", "mysql": {}}})

    assert isinstance(sqlite, SQLiteBackend)
    assert isinstance(file_backend, FileBackend)
    assert isinstance(mysql, MySQLBackend)


def test_mysql_backend_import_construct_and_contract_complete() -> None:
    backend = MySQLBackend(
        {
            "storage": {
                "mysql": {
                    "host": "127.0.0.1",
                    "port": 3306,
                    "user": "tester",
                    "password": "${MYSQL_PASSWORD}",
                    "database": "langchain_chat_test",
                }
            }
        }
    )

    assert backend._pool is None
    assert MySQLBackend.__abstractmethods__ == frozenset()
    for name, _member in inspect.getmembers(StorageBackend, predicate=inspect.isfunction):
        if not name.startswith("_"):
            assert hasattr(backend, name)
            assert inspect.iscoroutinefunction(getattr(backend, name))


@pytest.mark.skipif(
    os.getenv("RUN_MYSQL_TESTS") != "true",
    reason="真实 MySQL 集成测试默认跳过",
)
async def test_mysql_backend_contract_when_explicitly_enabled() -> None:
    backend = MySQLBackend(
        {
            "storage": {
                "mysql": {
                    "host": "${MYSQL_HOST}",
                    "port": "${MYSQL_PORT}",
                    "user": "${MYSQL_USER}",
                    "password": "${MYSQL_PASSWORD}",
                    "database": "${MYSQL_DATABASE}",
                }
            }
        }
    )
    await backend.initialize()
    username = f"mysql-{uuid4().hex}"
    try:
        user = await backend.create_user(User(username=username))
        preset = await backend.create_preset(
            Preset(
                user_id=user.id,
                name="MySQL integration preset",
                description="isolated integration test",
                system_prompt="You are running in an isolated MySQL test.",
            )
        )
        session = await backend.create_session(
            Session(
                user_id=user.id,
                title="MySQL integration session",
                model_name="mock-chat",
                preset_id=preset.id,
            )
        )
        message = await backend.add_message(
            Message(session_id=session.id, role="human", content="mysql integration keyword")
        )

        assert await backend.get_user_by_username(username) == user
        assert [item.id for item in await backend.list_sessions(user.id)] == [session.id]
        assert [item.id for item in await backend.list_messages(session.id)] == [message.id]
        assert [item.id for item in await backend.search_messages(user.id, "keyword")] == [
            message.id
        ]

        stats = await backend.update_session_tokens(session.id, 4, 6)
        assert stats.total_prompt_tokens == 4
        assert stats.total_completion_tokens == 6
        config = await backend.set_user_config(
            UserConfig(user_id=user.id, key="integration", value="mysql")
        )
        assert await backend.get_user_config(user.id, config.key) == config

        await backend.delete_user(user.id)
        assert await backend.get_user_by_id(user.id) is None
        assert await backend.get_session(session.id) is None
        assert await backend.list_messages(session.id) == []
    finally:
        await backend.close()
