"""聊天界面渲染逻辑。"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterable, AsyncIterator
from contextlib import suppress
from dataclasses import dataclass

from rich.console import Console, Group
from rich.live import Live
from rich.markdown import Markdown
from rich.padding import Padding
from rich.text import Text

from src.core.chat_engine import ChatStreamEvent
from src.models.schemas import Preset, TokenStats
from src.ui.tui.screens import format_preset_name


@dataclass(frozen=True)
class StreamRenderResult:
    content: str
    token_stats: TokenStats | None
    model_name: str | None
    stopped: bool = False


async def render_chat_stream(
    console: Console,
    events: AsyncIterable[ChatStreamEvent],
    *,
    model_name: str | None = None,
    preset: Preset | None = None,
    stop_event: asyncio.Event | None = None,
) -> StreamRenderResult:
    """渲染 LLM 流式输出。

    返回完整的 StreamRenderResult，供上层做消息持久化。
    """
    chunks: list[str] = []
    token_stats: TokenStats | None = None
    actual_model_name: str | None = model_name

    def label_text() -> Text:
        label = actual_model_name or "未知模型"
        return Text(f"  [ AI ] ({label} | {format_preset_name(preset)})")

    def waiting_renderable(dots: int) -> Group:
        return Group(
            label_text(),
            Text(f"  正在等待响应{'.' * dots}", style="dim"),
        )

    def streaming_renderable(content: str) -> Group:
        return Group(
            label_text(),
            Padding(Markdown(content), (0, 0, 0, 2)),
            Text("  正在生成...", style="dim"),
        )

    live = Live(
        waiting_renderable(3),
        console=console,
        transient=True,
        refresh_per_second=12,
    )
    live.start()

    async def animate_waiting() -> None:
        dots = 1
        while True:
            update = getattr(live, "update", None)
            if callable(update):
                update(waiting_renderable(dots), refresh=True)
            dots = dots % 3 + 1
            await asyncio.sleep(0.4)

    animation = asyncio.create_task(animate_waiting())

    async def stop_animation() -> None:
        if not animation.done():
            animation.cancel()
        with suppress(asyncio.CancelledError):
            await animation

    iterator = events.__aiter__()
    stopped = False
    try:
        while True:
            try:
                event = await _next_event_or_stop(iterator, stop_event)
            except StopAsyncIteration:
                break
            if event is None:
                stopped = True
                break
            actual_model_name = event.model_name or actual_model_name
            if event.type == "chunk":
                if not event.content:
                    continue
                await stop_animation()
                chunks.append(event.content)
                live.update(streaming_renderable("".join(chunks)), refresh=False)
            elif event.type == "done":
                token_stats = event.token_stats
                if not chunks:
                    if not event.content:
                        raise ValueError("模型返回了空响应")
                    chunks.append(event.content)
    finally:
        await stop_animation()
        if stopped:
            close = getattr(iterator, "aclose", None)
            if callable(close):
                with suppress(RuntimeError):
                    await close()
        live.stop()

    content = "".join(chunks)
    console.print(label_text())
    if content:
        console.print(Padding(Markdown(content), (0, 0, 0, 2)))
    if stopped:
        console.print("  已停止生成。", style="yellow")
    return StreamRenderResult(
        content=content,
        token_stats=token_stats,
        model_name=actual_model_name,
        stopped=stopped,
    )


async def _next_event_or_stop(
    iterator: AsyncIterator[ChatStreamEvent], stop_event: asyncio.Event | None
) -> ChatStreamEvent | None:
    if stop_event is None:
        return await anext(iterator)
    if stop_event.is_set():
        return None
    next_event = asyncio.ensure_future(anext(iterator))
    stopped = asyncio.create_task(stop_event.wait())
    done, _pending = await asyncio.wait(
        {next_event, stopped},
        return_when=asyncio.FIRST_COMPLETED,
    )
    if next_event in done:
        stopped.cancel()
        with suppress(asyncio.CancelledError):
            await stopped
        return await next_event
    if stopped in done and stop_event.is_set():
        next_event.cancel()
        with suppress(asyncio.CancelledError, StopAsyncIteration):
            await next_event
        return None
    return await next_event
