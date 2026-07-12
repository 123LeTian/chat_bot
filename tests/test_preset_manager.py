from __future__ import annotations

from collections.abc import AsyncIterator

import pytest

from src.core import PresetManager, UserManager
from src.storage import SQLiteBackend


@pytest.fixture
async def backend(tmp_path) -> AsyncIterator[SQLiteBackend]:
    storage = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await storage.initialize()
    try:
        yield storage
    finally:
        await storage.close()


@pytest.fixture
def presets_file(tmp_path):
    path = tmp_path / "presets.yaml"
    path.write_text(
        """
presets:
  - name: 内置助手
    description: 系统内置
    system_prompt: 你是内置助手。
  - name: 翻译助手
    description: 翻译
    system_prompt: 请翻译用户输入。
""",
        encoding="utf-8",
    )
    return path


async def test_initialize_builtin_presets_is_idempotent(backend, presets_file) -> None:
    manager = PresetManager(backend, {"presets_path": str(presets_file)})

    first = await manager.initialize_builtin_presets()
    second = await manager.initialize_builtin_presets()

    assert len(first) == 2
    assert second == []
    builtins = await backend.list_presets(None)
    assert {preset.name for preset in builtins} == {"内置助手", "翻译助手"}
    assert all(preset.is_builtin for preset in builtins)


async def test_initialize_updates_builtin_in_place_without_touching_custom(
    backend, presets_file
) -> None:
    user = await UserManager(backend).create_user("sync-user")
    manager = PresetManager(backend, {"presets_path": str(presets_file)})
    manager.set_current_user(user)
    await manager.initialize_builtin_presets()
    builtin = next(item for item in await backend.list_presets(None) if item.name == "翻译助手")
    custom = await manager.create_custom_preset("翻译助手", "我的私有规则", "私有描述")
    presets_file.write_text(
        """presets:
  - name: 翻译助手
    description: 新描述
    system_prompt: 新的完整系统规则。
""",
        encoding="utf-8",
    )

    await manager.initialize_builtin_presets()
    updated = await backend.get_preset(builtin.id)
    untouched = await backend.get_preset(custom.id)

    assert updated is not None and updated.id == builtin.id
    assert (updated.description, updated.system_prompt) == ("新描述", "新的完整系统规则。")
    assert untouched is not None and untouched.system_prompt == "我的私有规则"


async def test_custom_preset_create_edit_delete_and_no_preset_support(
    backend,
    presets_file,
) -> None:
    user_manager = UserManager(backend)
    alice = await user_manager.create_user("alice")
    manager = PresetManager(backend, {"presets_path": str(presets_file)})
    manager.set_current_user(alice)
    await manager.initialize_builtin_presets()

    custom = await manager.create_custom_preset(
        name="我的助手",
        description="初版",
        system_prompt="只回答 Alice。",
    )
    edited = await manager.edit_custom_preset(
        custom.id,
        name="我的新版助手",
        description="新版",
    )
    listed = await manager.list_presets(include_none=True)

    assert listed[0] is None
    assert edited.name == "我的新版助手"
    assert edited.description == "新版"
    assert edited.system_prompt == "只回答 Alice。"
    assert custom.id in {preset.id for preset in listed if preset is not None}
    assert await manager.resolve_preset(None) is None

    await manager.delete_custom_preset(custom.id, confirm=True)

    assert await backend.get_preset(custom.id) is None


async def test_builtin_preset_cannot_be_deleted_or_edited(backend, presets_file) -> None:
    user_manager = UserManager(backend)
    alice = await user_manager.create_user("alice")
    manager = PresetManager(backend, {"presets_path": str(presets_file)})
    manager.set_current_user(alice)
    await manager.initialize_builtin_presets()
    builtin = (await backend.list_presets(None))[0]

    with pytest.raises(ValueError, match="系统内置预设"):
        await manager.edit_custom_preset(builtin.id, name="不允许")

    with pytest.raises(ValueError, match="confirm=True"):
        await manager.delete_custom_preset(builtin.id)

    with pytest.raises(ValueError, match="系统内置预设"):
        await manager.delete_custom_preset(builtin.id, confirm=True)


async def test_custom_presets_are_isolated_between_users(backend, presets_file) -> None:
    user_manager = UserManager(backend)
    alice = await user_manager.create_user("alice")
    bob = await user_manager.create_user("bob", switch=False)
    manager = PresetManager(backend, {"presets_path": str(presets_file)})
    await manager.initialize_builtin_presets()

    manager.set_current_user(alice)
    alice_preset = await manager.create_custom_preset("Alice 私有", "只属于 Alice")
    manager.set_current_user(bob)
    bob_preset = await manager.create_custom_preset("Bob 私有", "只属于 Bob")

    bob_visible = await manager.list_presets()
    assert bob_preset.id in {preset.id for preset in bob_visible}
    assert alice_preset.id not in {preset.id for preset in bob_visible}

    with pytest.raises(ValueError, match="其他用户"):
        await manager.edit_custom_preset(alice_preset.id, name="越权")

async def test_default_preset_persists_and_deleted_default_falls_back(
    backend, presets_file
) -> None:
    user = await UserManager(backend).create_user("default-preset-user")
    manager = PresetManager(backend, {"presets_path": str(presets_file)})
    manager.set_current_user(user)
    preset = await manager.create_custom_preset("custom-default", "system")

    await manager.set_user_default(preset.id)
    reloaded_user = await backend.get_user_by_id(user.id)
    reloaded = PresetManager(backend, {"presets_path": str(presets_file)})
    reloaded.set_current_user(reloaded_user)
    assert (await reloaded.get_user_default()).id == preset.id

    await reloaded.delete_custom_preset(preset.id, confirm=True)
    assert await reloaded.get_user_default() is None
