"""LangChain 对话引擎核心。"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from src.core.logging_manager import StructuredLogger
from src.models.schemas import Message, ModelDefinition, Preset, TokenStats
from src.storage.base import StorageBackend

StreamEventType = Literal["chunk", "done"]


class ChatEngineError(RuntimeError):
    """对话引擎错误，供 SessionManager/TUI 捕获并记录。"""


class ChatEngineConfig(BaseModel):
    """ChatEngine 可提交配置；敏感值只从环境读取，不写入记录。"""

    model_name: str = Field(default="mock-chat", min_length=1)
    api_base_url: str | None = None
    api_key: str | None = None
    mock_mode: bool = True
    timeout_seconds: float = Field(default=30, gt=0)
    max_retries: int = Field(default=2, ge=0)
    streaming: bool = True

    @classmethod
    def from_mapping(cls, config: Mapping[str, Any] | None = None) -> ChatEngineConfig:
        llm_config = config.get("llm", {}) if config else {}
        if not isinstance(llm_config, Mapping):
            llm_config = {}

        api_key = os.getenv("API_KEY") or llm_config.get("api_key") or None
        model_name = os.getenv("MODEL_NAME") or str(llm_config.get("default_model", "mock-chat"))
        mock_value = os.getenv("MOCK_MODE")
        if mock_value is None:
            mock_mode = bool(llm_config.get("mock_mode", True)) or not api_key
        else:
            mock_mode = mock_value.lower() in {"1", "true", "yes", "on"} or not api_key

        return cls(
            model_name=model_name,
            api_base_url=os.getenv("API_BASE_URL") or llm_config.get("api_base_url") or None,
            api_key=api_key,
            mock_mode=mock_mode,
            timeout_seconds=float(llm_config.get("timeout_seconds", 30)),
            max_retries=int(llm_config.get("max_retries", 2)),
            streaming=True,
        )


@dataclass(frozen=True)
class ChatStreamEvent:
    """stream_chat 产出的事件。"""

    type: StreamEventType
    content: str
    token_stats: TokenStats | None = None
    model_name: str | None = None


class SessionChatMessageHistory(BaseChatMessageHistory):
    """从存储层加载并维护当前会话的 LangChain message history。"""

    def __init__(self, session_id: str, storage: StorageBackend) -> None:
        self.session_id = session_id
        self.storage = storage
        self._messages: list[BaseMessage] = []
        self.load_count = 0

    @property
    def messages(self) -> list[BaseMessage]:
        return list(self._messages)

    async def load(self) -> list[BaseMessage]:
        stored_messages = await self.storage.list_messages(self.session_id)
        self._messages = [stored_message_to_langchain(item) for item in stored_messages]
        self.load_count += 1
        return self.messages

    def add_message(self, message: BaseMessage) -> None:
        self._messages.append(message)

    def clear(self) -> None:
        self._messages.clear()


class MockChatModel:
    """本地 mock 流式模型；不访问真实 API，但复用 LangChain 消息构造。"""

    def __init__(self, model_name: str = "mock-chat", fail_times: int = 0) -> None:
        self.model_name = model_name
        self.fail_times = fail_times
        self.calls = 0

    async def astream(self, messages: Sequence[BaseMessage]) -> AsyncIterator[str]:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise TimeoutError("mock timeout")

        text = "本地 mock 模型，用于无 API Key 的教学和测试。"
        for chunk in _split_text(text, size=8):
            await asyncio.sleep(0)
            yield chunk


class ChatEngine:
    """负责构造 LangChain 消息、调用模型流、重试和 token 统计。"""

    def __init__(
        self,
        storage: StorageBackend,
        config: Mapping[str, Any] | ChatEngineConfig | None = None,
        model: Any | None = None,
        logger: StructuredLogger | None = None,
        model_manager: Any | None = None,
        client_factory: Any | None = None,
    ) -> None:
        self.storage = storage
        if isinstance(config, ChatEngineConfig):
            self.config = config
        else:
            self.config = ChatEngineConfig.from_mapping(config)
        self.logger = logger
        self.model_name = self.config.model_name
        self._injected_model = model
        self._model: Any | None = model
        self.last_message_history: SessionChatMessageHistory | None = None
        self.last_built_messages: list[BaseMessage] = []
        self.model_manager = model_manager
        self.client_factory = client_factory or ModelClientFactory()
        self._is_builtin_mock = self.config.mock_mode and self.model_name == "mock-chat"

    async def stream_chat(
        self,
        session_id: str,
        user_input: str,
        preset: Preset | None = None,
    ) -> AsyncIterator[ChatStreamEvent]:
        if not user_input.strip():
            raise ChatEngineError("用户输入不能为空")

        message_history = self.create_message_history(session_id)
        messages = await self.build_messages(message_history, user_input, preset)
        output_chunks: list[str] = []
        usage_response: Any | None = None
        await self._log_llm_started(session_id)
        async for chunk in self._stream_with_retry(messages):
            text = _chunk_to_text(chunk)
            output_chunks.append(text)
            if _extract_usage(chunk) is not None:
                usage_response = chunk
            yield ChatStreamEvent(type="chunk", content=text, model_name=self.model_name)

        content = "".join(output_chunks)
        stats = self.parse_token_usage(messages, content, usage_response)
        yield ChatStreamEvent(
            type="done",
            content=content,
            token_stats=stats,
            model_name=self.model_name,
        )

    async def build_messages(
        self,
        message_history: SessionChatMessageHistory,
        user_input: str,
        preset: Preset | None = None,
    ) -> list[BaseMessage]:
        history_messages = await message_history.load()
        messages: list[BaseMessage] = []
        if preset is not None:
            messages.append(SystemMessage(content=preset.system_prompt))
        messages.extend(history_messages)
        current = HumanMessage(content=user_input)
        latest_history = history_messages[-1] if history_messages else None
        already_saved = (
            isinstance(latest_history, HumanMessage) and str(latest_history.content) == user_input
        )
        if not already_saved:
            messages.append(current)
            # 当前用户输入加入 history 实例，供测试和后续链路验证 memory 参与。
            message_history.add_message(current)
        self.last_message_history = message_history
        self.last_built_messages = list(messages)
        return messages

    def create_message_history(self, session_id: str) -> SessionChatMessageHistory:
        return SessionChatMessageHistory(session_id=session_id, storage=self.storage)

    def switch_model(self, model_name: str) -> None:
        if not model_name.strip():
            raise ChatEngineError("模型名称不能为空")
        self.model_name = model_name
        if self._injected_model is None:
            self._model = None
        self._is_builtin_mock = self.config.mock_mode and model_name == "mock-chat"

    async def select_model(self, model_name: str) -> None:
        """Resolve a catalog model and replace the runtime client atomically."""
        if self.model_manager is None:
            self.switch_model(model_name)
            return
        definition = await self.model_manager.get_model_by_name(model_name)
        model = self.client_factory.create(definition, self.config)
        self.model_name = definition.model_name
        self.config.model_name = definition.model_name
        self.config.mock_mode = definition.is_builtin and definition.model_name == "mock-chat"
        self._is_builtin_mock = self.config.mock_mode
        self._injected_model = None
        self._model = model

    async def prepare_model(self, model_name: str) -> tuple[ModelDefinition, Any]:
        """Build a target client without changing the active runtime state."""
        if self.model_manager is None:
            definition = ModelDefinition(
                display_name=model_name,
                model_name=model_name,
                is_builtin=model_name.startswith("mock"),
            )
            model = self._model if self._model is not None else MockChatModel(model_name)
            return definition, model
        definition = await self.model_manager.get_model_by_name(model_name)
        return definition, self.client_factory.create(definition, self.config)

    def commit_prepared_model(self, definition: ModelDefinition, model: Any) -> None:
        """Publish a previously prepared client using assignment-only operations."""
        is_mock = definition.is_builtin and definition.model_name == "mock-chat"
        self.model_name = definition.model_name
        self.config.model_name = definition.model_name
        self.config.mock_mode = is_mock
        self._is_builtin_mock = is_mock
        self._injected_model = None
        self._model = model

    def is_model_ready(self, model_name: str) -> bool:
        return self.model_name == model_name and self._model is not None

    def parse_token_usage(
        self,
        prompt_messages: Sequence[BaseMessage],
        completion_text: str,
        response: Any | None,
    ) -> TokenStats:
        if self._is_builtin_mock:
            prompt_tokens = completion_tokens = 0
            return TokenStats(
                session_id="chat-engine-turn",
                total_prompt_tokens=0,
                total_completion_tokens=0,
            )
        usage = _extract_usage(response)
        if usage is not None:
            prompt_tokens, completion_tokens = usage
        else:
            prompt_text = "\n".join(str(message.content) for message in prompt_messages)
            prompt_tokens = estimate_tokens(prompt_text)
            completion_tokens = estimate_tokens(completion_text)
        return TokenStats(
            session_id="chat-engine-turn",
            total_prompt_tokens=max(prompt_tokens, 0),
            total_completion_tokens=max(completion_tokens, 0),
        )

    async def _stream_with_retry(self, messages: Sequence[BaseMessage]) -> AsyncIterator[Any]:
        attempts = self.config.max_retries + 1
        last_error: Exception | None = None
        for attempt in range(attempts):
            try:
                async for chunk in self._call_model_astream(messages):
                    yield chunk
                return
            except TimeoutError as exc:
                last_error = exc
                if attempt >= attempts - 1:
                    break
                await asyncio.sleep(0)
            except asyncio.TimeoutError as exc:
                last_error = exc
                if attempt >= attempts - 1:
                    break
                await asyncio.sleep(0)
            except Exception as exc:
                await self._log_llm_failure(exc)
                raise ChatEngineError(f"LLM 调用失败: {exc}") from exc
        error = ChatEngineError(f"LLM 调用超时，已重试 {self.config.max_retries} 次")
        await self._log_llm_failure(error)
        raise error from last_error

    async def _log_llm_started(self, session_id: str) -> None:
        if self.logger is not None:
            await self.logger.log_event(
                "llm_call_started",
                "LLM 调用开始",
                session_id=session_id,
                model_name=self.model_name,
                mock_mode=self.config.mock_mode,
            )

    async def _log_llm_failure(self, exc: Exception) -> None:
        if self.logger is not None:
            await self.logger.log_event(
                "llm_call_failed",
                "LLM 调用失败",
                level="ERROR",
                error=str(exc),
                model_name=self.model_name,
            )

    async def _call_model_astream(self, messages: Sequence[BaseMessage]) -> AsyncIterator[Any]:
        model = self._get_model()
        async for chunk in model.astream(messages):
            yield chunk

    def _get_model(self) -> Any:
        if self._model is not None:
            return self._model
        if self.config.mock_mode:
            self._model = MockChatModel(self.model_name)
        else:
            if not self.config.api_key:
                raise ChatEngineError("真实模式需要 API_KEY")
            self._model = ChatOpenAI(
                model=self.model_name,
                api_key=self.config.api_key,
                base_url=self.config.api_base_url,
                streaming=self.config.streaming,
                stream_usage=True,
                timeout=self.config.timeout_seconds,
                max_retries=self.config.max_retries,
            )
        return self._model


class ModelClientFactory:
    """Single construction path shared by chat and connection probes."""

    def __init__(self, real_client_class: Any = ChatOpenAI) -> None:
        self.real_client_class = real_client_class

    def create(self, definition: ModelDefinition, config: ChatEngineConfig) -> Any:
        if definition.is_builtin and definition.model_name == "mock-chat":
            return MockChatModel("mock-chat")
        if not definition.api_base_url or not definition.api_key_env_name:
            raise ChatEngineError("自定义模型缺少 API Base URL 或 API Key 环境变量名")
        secret = os.environ.get(definition.api_key_env_name)
        if not secret and definition.api_key_env_name == "API_KEY":
            secret = config.api_key
        if not secret:
            raise ChatEngineError(
                f"自定义模型缺少环境变量 {definition.api_key_env_name}，请先配置密钥"
            )
        return self.real_client_class(
            model=definition.model_name,
            api_key=secret,
            base_url=definition.api_base_url,
            streaming=config.streaming,
            stream_usage=True,
            timeout=config.timeout_seconds,
            max_retries=config.max_retries,
        )


def stored_message_to_langchain(message: Message) -> BaseMessage:
    if message.role == "human":
        return HumanMessage(content=message.content)
    if message.role == "ai":
        return AIMessage(content=message.content)
    if message.role == "system":
        return SystemMessage(content=message.content)
    raise ChatEngineError(f"不支持的消息角色: {message.role}")


def estimate_tokens(text: str) -> int:
    stripped = text.strip()
    if not stripped:
        return 0
    # 简单估算用于 mock 和无法读取 usage_metadata 的情况，不写死固定 token。
    return max(1, len(stripped) // 4 + (1 if len(stripped) % 4 else 0))


def _extract_usage(response: Any | None) -> tuple[int, int] | None:
    if response is None:
        return None
    usage = getattr(response, "usage_metadata", None)
    if isinstance(usage, Mapping):
        prompt = usage.get("input_tokens", usage.get("prompt_tokens"))
        completion = usage.get("output_tokens", usage.get("completion_tokens"))
        if isinstance(prompt, int) and isinstance(completion, int):
            return prompt, completion
    metadata = getattr(response, "response_metadata", None)
    if isinstance(metadata, Mapping):
        token_usage = metadata.get("token_usage")
        if isinstance(token_usage, Mapping):
            prompt = token_usage.get("prompt_tokens")
            completion = token_usage.get("completion_tokens")
            if isinstance(prompt, int) and isinstance(completion, int):
                return prompt, completion
    return None


def _chunk_to_text(chunk: Any) -> str:
    content = getattr(chunk, "content", chunk)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(str(item) for item in content)
    return str(content)


def _latest_human_content(messages: Sequence[BaseMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    return ""


def _split_text(text: str, size: int) -> list[str]:
    return [text[index : index + size] for index in range(0, len(text), size)]
