"""聊天界面渲染逻辑。"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable
from contextlib import suppress
from dataclasses import dataclass

from rich.console import Console
from rich.live import Live
from rich.text import Text

from src.core.chat_engine import ChatStreamEvent
from src.models.schemas import Preset, TokenStats
from src.ui.tui.screens import format_preset_name


@dataclass(frozen=True)
class StreamRenderResult:
    content: str
    token_stats: TokenStats | None
    model_name: str | None


async def render_chat_stream(
    console: Console,
    events: AsyncIterable[ChatStreamEvent],
    *,
    model_name: str | None = None,
    preset: Preset | None = None,
) -> StreamRenderResult:
    """渲染 LLM 流式输出。

    返回完整的 StreamRenderResult，供上层做消息持久化。
    """
    chunks: list[str] = []
    token_stats: TokenStats | None = None
    actual_model_name: str | None = model_name

    def waiting_text(dots: int) -> Text:
        label = actual_model_name or "未知模型"
        return Text(
            f"  [ AI ] ({label} | {format_preset_name(preset)})\n"
            f"  thinking{'.' * dots}"
        )

    waiting = Live(waiting_text(3), console=console, transient=True, refresh_per_second=10)
    waiting.start()
    waiting_stopped = False
    async def animate_waiting() -> None:
        dots = 1
        while True:
            update = getattr(waiting, "update", None)
            if callable(update):
                update(waiting_text(dots), refresh=True)
            dots = dots % 3 + 1
            await asyncio.sleep(0.4)

    animation = asyncio.create_task(animate_waiting())

    async def stop_waiting() -> None:
        nonlocal waiting_stopped
        if waiting_stopped:
            return
        if not animation.done():
            animation.cancel()
        with suppress(asyncio.CancelledError):
            await animation
        waiting.stop()
        waiting_stopped = True

    started_reply = False
    try:
        async for event in events:
            actual_model_name = event.model_name or actual_model_name
            if event.type == "chunk":
                if not event.content:
                    continue
                if not started_reply:
                    await stop_waiting()
                    label = actual_model_name or "未知模型"
                    console.print(f"  [ AI ] ({label} | {format_preset_name(preset)})")
                    started_reply = True
                chunks.append(event.content)
                console.print(event.content, end="", highlight=False)
            elif event.type == "done":
                token_stats = event.token_stats
                if not started_reply:
                    await stop_waiting()
                    if not event.content:
                        raise ValueError("模型返回了空响应")
                    label = actual_model_name or "未知模型"
                    console.print(f"  [ AI ] ({label} | {format_preset_name(preset)})")
                    started_reply = True
                if not chunks:
                    chunks.append(event.content)
                    console.print(event.content, end="", highlight=False)
    finally:
        await stop_waiting()

    console.print()
    return StreamRenderResult(
        content="".join(chunks),
        token_stats=token_stats,
        model_name=actual_model_name,
    )
