"""聊天界面渲染逻辑。"""

from __future__ import annotations

from collections.abc import AsyncIterable
from dataclasses import dataclass

from rich.console import Console
from rich.live import Live
from rich.text import Text

from src.core.chat_engine import ChatStreamEvent
from src.models.schemas import TokenStats


@dataclass(frozen=True)
class StreamRenderResult:
    content: str
    token_stats: TokenStats | None
    model_name: str | None


async def render_chat_stream(
    console: Console,
    events: AsyncIterable[ChatStreamEvent],
) -> StreamRenderResult:
    """渲染 LLM 流式输出。

    返回完整的 StreamRenderResult，供上层做消息持久化。
    """
    chunks: list[str] = []
    token_stats: TokenStats | None = None
    model_name: str | None = None

    waiting = Live(
        Text("  [ AI ]\n  thinking..."), console=console, transient=True, refresh_per_second=10
    )
    waiting.start()
    started_reply = False
    try:
        async for event in events:
            model_name = event.model_name or model_name
            if event.type == "chunk":
                if not started_reply:
                    waiting.stop()
                    console.print("  [ AI ]")
                    started_reply = True
                chunks.append(event.content)
                console.print(event.content, end="", highlight=False)
            elif event.type == "done":
                token_stats = event.token_stats
                if not started_reply:
                    waiting.stop()
                    console.print("  [ AI ]")
                    started_reply = True
                if not chunks:
                    chunks.append(event.content)
                    console.print(event.content, end="", highlight=False)
    finally:
        waiting.stop()

    console.print()
    return StreamRenderResult(
        content="".join(chunks),
        token_stats=token_stats,
        model_name=model_name,
    )
