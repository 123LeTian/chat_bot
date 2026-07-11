"""聊天界面渲染逻辑。"""

from __future__ import annotations

from collections.abc import AsyncIterable
from dataclasses import dataclass

from rich.console import Console

from src.core.chat_engine import ChatStreamEvent
from src.models.schemas import TokenStats
from src.ui.tui.widgets import format_token_usage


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

    console.print("  [ AI ]")
    console.print("  正在思考...", end="\r")

    async for event in events:
        model_name = event.model_name or model_name
        if event.type == "chunk":
            chunks.append(event.content)
            console.print(event.content, end="", highlight=False)
        elif event.type == "done":
            token_stats = event.token_stats
            if not chunks:
                chunks.append(event.content)
                console.print(event.content, end="", highlight=False)

    console.print()
    console.print(format_token_usage(token_stats), style="dim")
    return StreamRenderResult(
        content="".join(chunks),
        token_stats=token_stats,
        model_name=model_name,
    )
