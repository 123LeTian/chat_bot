from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from src.core import UserManager
from src.models.schemas import Message, Preset, Session
from src.storage import SQLiteBackend


@pytest.fixture
async def backend(tmp_path) -> AsyncIterator[SQLiteBackend]:
    storage = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await storage.initialize()
    try:
        yield storage
    finally:
        await storage.close()


async def test_create_user_success_and_duplicate_failure(backend) -> None:
    manager = UserManager(backend)

    alice = await manager.create_user("alice")

    assert alice.username == "alice"
    assert manager.current_user == alice
    with pytest.raises(ValueError, match="用户名已存在"):
        await manager.create_user("alice")


async def test_switch_user_success(backend) -> None:
    manager = UserManager(backend)
    await manager.create_user("alice")
    bob = await manager.create_user("bob", switch=False)

    switched = await manager.switch_user("bob")

    assert switched == bob
    assert manager.require_current_user().username == "bob"


async def test_delete_user_requires_confirmation(backend) -> None:
    manager = UserManager(backend)
    alice = await manager.create_user("alice")

    with pytest.raises(ValueError, match="confirm=True"):
        await manager.delete_user(alice.id)

    assert await backend.get_user_by_id(alice.id) == alice


async def test_delete_user_cascades_related_data(backend) -> None:
    manager = UserManager(backend)
    alice = await manager.create_user("alice")
    preset = await backend.create_preset(
        Preset(user_id=alice.id, name="私有", system_prompt="只属于 Alice")
    )
    session = await backend.create_session(
        Session(user_id=alice.id, title="待删除", model_name="mock-chat", preset_id=preset.id)
    )
    await backend.add_message(Message(session_id=session.id, role="human", content="保留？"))

    await manager.delete_user(alice.id, confirm=True)

    assert manager.current_user is None
    assert await backend.get_user_by_id(alice.id) is None
    assert await backend.get_preset(preset.id) is None
    assert await backend.get_session(session.id) is None
    assert await backend.list_messages(session.id) == []


async def test_user_isolation_for_current_user_state(backend) -> None:
    manager = UserManager(backend)
    alice = await manager.create_user("alice")
    bob = await manager.create_user("bob", switch=False)

    assert manager.require_current_user() == alice
    await manager.switch_user_by_id(bob.id)

    assert manager.require_current_user() == bob
    assert {user.username for user in await manager.list_users()} == {"alice", "bob"}
