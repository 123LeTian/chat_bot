from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime

import pytest

from src.core import SessionManager, UserManager
from src.models.schemas import Message, Session, User
from src.storage import SQLiteBackend


@pytest.fixture
async def backend(tmp_path) -> AsyncIterator[SQLiteBackend]:
    storage = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await storage.initialize()
    try:
        yield storage
    finally:
        await storage.close()


async def ok_stream() -> AsyncIterator[str]:
    yield "你好"
    yield "，世界"


async def failing_stream() -> AsyncIterator[str]:
    yield "部分"
    raise RuntimeError("LLM failed")


async def create_user_and_session_manager(backend, username: str, export_base) -> SessionManager:
    user_manager = UserManager(backend)
    user = await user_manager.create_user(username)
    manager = SessionManager(backend, {"export": {"base_dir": str(export_base)}})
    manager.set_current_user(user)
    return manager


async def test_create_list_and_load_history_messages(backend, tmp_path) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")

    session = await manager.create_session()
    await manager.save_user_message_before_llm(session.id, "第一条消息")
    await manager.save_ai_message_after_stream(session.id, "AI 回复")

    sessions = await manager.list_sessions()
    messages = await manager.list_messages(session.id)
    loaded = await manager.get_session(session.id)

    assert sessions[0].id == session.id
    assert loaded.id == session.id
    assert loaded.user_id == manager.require_current_user().id
    assert loaded.model_name == "mock-chat"
    assert [message.role for message in messages] == ["human", "ai"]
    assert [message.content for message in messages] == ["第一条消息", "AI 回复"]


async def test_first_user_message_generates_title(backend, tmp_path) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    session = await manager.create_session()
    content = "这是一个非常长的首轮用户消息，用来生成前三十个字符标题"

    await manager.save_user_message_before_llm(session.id, content)
    renamed = await manager.get_session(session.id)

    assert renamed.title == content[:30]


async def test_rename_and_delete_requires_confirmation(backend, tmp_path) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    session = await manager.create_session()

    renamed = await manager.rename_session(session.id, "新标题")
    assert renamed.title == "新标题"

    with pytest.raises(ValueError, match="confirm=True"):
        await manager.delete_session(session.id)

    await manager.delete_session(session.id, confirm=True)
    assert await backend.get_session(session.id) is None


async def test_user_message_saved_before_llm_and_ai_saved_after_stream(backend, tmp_path) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    session = await manager.create_session()

    user_message = await manager.save_user_message_before_llm(session.id, "先保存用户消息")
    ai_message = await manager.collect_ai_stream_and_save(session.id, ok_stream())

    messages = await manager.list_messages(session.id)
    assert messages[0].id == user_message.id
    assert messages[0].role == "human"
    assert ai_message.role == "ai"
    assert ai_message.content == "你好，世界"


async def test_llm_failure_keeps_user_message(backend, tmp_path, caplog) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    session = await manager.create_session()

    with pytest.raises(RuntimeError, match="LLM failed"):
        await manager.run_llm_turn_with_persistence(
            session.id,
            "即使失败也要保存",
            failing_stream(),
        )

    messages = await manager.list_messages(session.id)
    assert [(message.role, message.content) for message in messages] == [
        ("human", "即使失败也要保存")
    ]
    assert "已保留用户消息" in caplog.text


async def test_search_only_current_user(backend, tmp_path) -> None:
    alice_manager = await create_user_and_session_manager(backend, "alice", tmp_path / "alice")
    alice_session = await alice_manager.create_session()
    await alice_manager.save_user_message_before_llm(alice_session.id, "shared keyword alice")

    bob_user = await backend.create_user(User(username="bob"))
    bob_session = await backend.create_session(
        Session(user_id=bob_user.id, title="Bob", model_name="mock-chat")
    )
    await backend.add_message(
        Message(session_id=bob_session.id, role="human", content="shared keyword bob")
    )

    results = await alice_manager.search_messages("shared keyword")
    updated_alice_session = await backend.get_session(alice_session.id)

    assert [message.session_id for message in results] == [alice_session.id]
    assert updated_alice_session is not None
    assert results[0].session_title == updated_alice_session.title
    assert results[0].message_role == "human"
    assert results[0].created_at is not None
    assert results[0].content == "shared keyword alice"


async def test_markdown_export_path_and_content(backend, tmp_path) -> None:
    export_base = tmp_path / "users"
    manager = await create_user_and_session_manager(backend, "alice", export_base)
    session = await manager.create_session(title="导出 会话")
    await manager.save_user_message_before_llm(session.id, "导出内容")
    await manager.update_session_tokens(session.id, prompt_tokens=2, completion_tokens=3)

    export_path = await manager.export_session_markdown(session.id)

    assert export_path.parent == export_base / "alice" / "exports"
    assert "导出内容" in export_path.name
    assert datetime.now().strftime("%Y%m%d") in export_path.name
    content = export_path.read_text(encoding="utf-8")
    assert "# 导出内容" in content
    assert "导出内容" in content
    assert "Model: `mock-chat`" in content
    assert "Preset:" in content
    assert "Created At:" in content
    assert "Message Count: 1" in content
    assert "Prompt Tokens: 2" in content
    assert "Completion Tokens: 3" in content
    assert "Total Tokens: 5" in content
    assert "Time:" in content


async def test_current_user_statistics_include_sessions_messages_and_tokens(
    backend,
    tmp_path,
) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    first = await manager.create_session()
    second = await manager.create_session(title="second")
    await manager.save_user_message_before_llm(first.id, "first message")
    await manager.save_ai_message_after_stream(first.id, "first answer")
    await manager.save_user_message_before_llm(second.id, "second message")
    await manager.update_session_tokens(first.id, prompt_tokens=2, completion_tokens=3)
    await manager.update_session_tokens(second.id, prompt_tokens=5, completion_tokens=7)

    stats = await manager.get_current_user_statistics()

    assert stats.session_count == 2
    assert stats.message_count == 3
    assert stats.total_prompt_tokens == 7
    assert stats.total_completion_tokens == 10
    assert stats.total_tokens == 17


async def test_token_stats_accumulate(backend, tmp_path) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    session = await manager.create_session()

    await manager.update_session_tokens(session.id, prompt_tokens=2, completion_tokens=3)
    stats = await manager.update_session_tokens(session.id, prompt_tokens=5, completion_tokens=7)

    assert stats.total_prompt_tokens == 7
    assert stats.total_completion_tokens == 10

async def test_switch_session_model_persists_and_keeps_history(backend, tmp_path) -> None:
    manager = await create_user_and_session_manager(backend, "alice", tmp_path / "exports")
    session = await manager.create_session(model_name="mock-chat")
    await manager.save_user_message_before_llm(session.id, "历史问题")

    updated = await manager.switch_session_model(session.id, "mock-next")
    loaded = await manager.get_session(session.id)
    listed = await manager.list_sessions()
    messages = await manager.list_messages(session.id)

    assert updated.model_name == "mock-next"
    assert loaded.model_name == "mock-next"
    assert listed[0].model_name == "mock-next"
    assert [(message.role, message.content) for message in messages] == [("human", "历史问题")]
