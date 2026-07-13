from __future__ import annotations

from collections.abc import AsyncIterator, Sequence

import pytest
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from src.core.chat_engine import (
    ChatEngine,
    ChatEngineConfig,
    ChatEngineError,
    MockChatModel,
    ModelClientFactory,
    SessionChatMessageHistory,
    estimate_tokens,
)
from src.models.schemas import Message, ModelDefinition, Preset, Session, User
from src.storage import SQLiteBackend


@pytest.fixture
async def backend(tmp_path) -> AsyncIterator[SQLiteBackend]:
    sqlite = SQLiteBackend({"storage": {"sqlite": {"path": str(tmp_path / "app.db")}}})
    await sqlite.initialize()
    try:
        yield sqlite
    finally:
        await sqlite.close()


async def create_session(backend: SQLiteBackend) -> tuple[User, Session]:
    user = await backend.create_user(User(username="alice"))
    session = await backend.create_session(
        Session(user_id=user.id, title="测试会话", model_name="mock-chat")
    )
    return user, session


async def collect_events(
    engine: ChatEngine,
    session_id: str,
    text: str,
    preset: Preset | None = None,
):
    events = []
    async for event in engine.stream_chat(session_id, text, preset):
        events.append(event)
    return events


async def test_mock_mode_runs_without_api_key_and_streams_multiple_chunks(
    backend: SQLiteBackend,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("API_KEY", raising=False)
    _user, session = await create_session(backend)
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True, model_name="mock-chat"))

    events = await collect_events(engine, session.id, "解释 asyncio 的用途")

    chunks = [event.content for event in events if event.type == "chunk"]
    done = events[-1]
    assert len(chunks) > 1
    assert done.content == "本地 mock 模型，用于无 API Key 的教学和测试。"
    assert done.token_stats is not None
    assert done.token_stats.total_prompt_tokens == 0
    assert done.token_stats.total_completion_tokens == 0


async def test_mock_reply_is_fixed_across_inputs_and_history(backend: SQLiteBackend) -> None:
    _user, session = await create_session(backend)
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True, model_name="mock-chat"))
    first = (await collect_events(engine, session.id, "first"))[-1]
    await backend.add_message(Message(session_id=session.id, role="ai", content=first.content))
    second = (await collect_events(engine, session.id, "different"))[-1]
    assert first.content == second.content == "本地 mock 模型，用于无 API Key 的教学和测试。"
    assert first.token_stats.total_prompt_tokens == second.token_stats.total_prompt_tokens == 0
    assert (
        first.token_stats.total_completion_tokens == second.token_stats.total_completion_tokens == 0
    )


def test_real_model_usage_is_not_zeroed(backend: SQLiteBackend) -> None:
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=False, api_key="fake"), model=object())
    response = type("Response", (), {"usage_metadata": {"input_tokens": 7, "output_tokens": 3}})()
    stats = engine.parse_token_usage([HumanMessage(content="hello")], "world", response)
    assert (stats.total_prompt_tokens, stats.total_completion_tokens) == (7, 3)


async def test_system_preset_prompt_and_history_are_built_as_langchain_messages(
    backend: SQLiteBackend,
) -> None:
    _user, session = await create_session(backend)
    await backend.add_message(Message(session_id=session.id, role="human", content="第一轮问题"))
    await backend.add_message(Message(session_id=session.id, role="ai", content="第一轮回答"))
    preset = Preset(name="系统预设", system_prompt="你是严谨助手。", is_builtin=True)
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True))

    history = engine.create_message_history(session.id)
    messages = await engine.build_messages(history, "第二轮问题", preset)

    assert isinstance(history, SessionChatMessageHistory)
    assert history.load_count == 1
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == "你是严谨助手。"
    assert [type(message) for message in messages[1:]] == [HumanMessage, AIMessage, HumanMessage]
    assert [message.content for message in messages[1:]] == [
        "第一轮问题",
        "第一轮回答",
        "第二轮问题",
    ]
    assert isinstance(history.messages[-1], HumanMessage)


async def test_stream_chat_constructs_message_history(backend: SQLiteBackend) -> None:
    _user, session = await create_session(backend)
    await backend.add_message(Message(session_id=session.id, role="human", content="历史问题"))
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True))

    await collect_events(engine, session.id, "继续回答")

    assert isinstance(engine.last_message_history, SessionChatMessageHistory)
    assert engine.last_message_history.load_count == 1
    assert any(
        isinstance(message, HumanMessage) and message.content == "历史问题"
        for message in engine.last_built_messages
    )


async def test_switch_model_changes_model_name_without_clearing_history(
    backend: SQLiteBackend,
) -> None:
    _user, session = await create_session(backend)
    await backend.add_message(Message(session_id=session.id, role="human", content="保留历史"))
    engine = ChatEngine(backend, ChatEngineConfig(mock_mode=True, model_name="mock-a"))

    engine.switch_model("mock-b")
    events = await collect_events(engine, session.id, "切换后继续")

    assert engine.model_name == "mock-b"
    assert events[-1].model_name == "mock-b"
    assert any(message.content == "保留历史" for message in engine.last_built_messages)


def test_token_estimation_is_non_fixed_and_non_negative() -> None:
    short = estimate_tokens("hello")
    long = estimate_tokens("hello " * 50)

    assert short >= 0
    assert long > short


class FlakyModel:
    def __init__(self, fail_times: int) -> None:
        self.fail_times = fail_times
        self.calls = 0

    async def astream(self, messages: Sequence[BaseMessage]) -> AsyncIterator[str]:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise TimeoutError("fake timeout")
        yield "ok:"
        yield str(messages[-1].content)


async def test_timeout_retries_then_succeeds(backend: SQLiteBackend) -> None:
    _user, session = await create_session(backend)
    model = FlakyModel(fail_times=1)
    engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=True, max_retries=2),
        model=model,
    )

    events = await collect_events(engine, session.id, "重试输入")

    assert model.calls == 2
    assert events[-1].content == "ok:重试输入"


async def test_timeout_retries_raise_clear_error(backend: SQLiteBackend) -> None:
    _user, session = await create_session(backend)
    model = FlakyModel(fail_times=5)
    engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=True, max_retries=1),
        model=model,
    )

    with pytest.raises(ChatEngineError, match="重试 1 次"):
        await collect_events(engine, session.id, "失败输入")

    assert model.calls == 2


async def test_default_tests_do_not_construct_real_api_model(backend: SQLiteBackend) -> None:
    _user, session = await create_session(backend)
    model = MockChatModel(model_name="mock-only")
    engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=True, model_name="mock-only"),
        model=model,
    )

    await collect_events(engine, session.id, "默认测试")

    assert model.calls == 1


def test_model_factory_uses_api_key_loaded_into_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    class FakeRealClient:
        def __init__(self, **kwargs) -> None:
            captured.update(kwargs)

    monkeypatch.delenv("API_KEY", raising=False)
    definition = ModelDefinition(
        display_name="Provider",
        model_name="provider-chat",
        api_base_url="https://provider.invalid/v1",
        api_key_env_name="API_KEY",
        is_builtin=False,
    )
    config = ChatEngineConfig(mock_mode=False, api_key="fake-config-key")

    client = ModelClientFactory(FakeRealClient).create(definition, config)

    assert isinstance(client, FakeRealClient)
    assert captured["api_key"] == "fake-config-key"
    assert captured["model"] == "provider-chat"
    assert captured["stream_usage"] is True


async def test_stream_chat_uses_provider_token_metadata(backend: SQLiteBackend) -> None:
    _user, session = await create_session(backend)

    class UsageChunk:
        def __init__(self, content: str, usage_metadata=None) -> None:
            self.content = content
            self.usage_metadata = usage_metadata

    class UsageModel:
        async def astream(self, _messages):
            yield UsageChunk("provider ")
            yield UsageChunk(
                "answer",
                {"input_tokens": 17, "output_tokens": 4},
            )

    engine = ChatEngine(
        backend,
        ChatEngineConfig(mock_mode=False, model_name="provider-chat", api_key="test-key"),
        model=UsageModel(),
    )

    events = await collect_events(engine, session.id, "token metadata")

    assert events[-1].content == "provider answer"
    assert events[-1].token_stats is not None
    assert events[-1].token_stats.total_prompt_tokens == 17
    assert events[-1].token_stats.total_completion_tokens == 4
