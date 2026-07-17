from __future__ import annotations

import json
from io import BytesIO
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, AsyncIterator
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from src.core import ChatEngine, ChatEngineConfig, ConfigManager, ModelManager, PresetManager, SessionManager, StructuredLogger, UserManager
from src.core.model_compare import ModelCompareService
from src.models.schemas import ModelCompareRequest
from src.storage import StorageFactory

ROOT = Path(__file__).resolve().parents[3]
STATIC = Path(__file__).with_name("static")


class Payload(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)


class Services:
    async def start(self) -> None:
        self.config = ConfigManager(ROOT).load()
        self.logger = StructuredLogger(self.config.get("logging", {}), ROOT)
        self.storage = StorageFactory.create(self.config)
        await self.storage.initialize()
        self.users = UserManager(self.storage, self.logger)
        self.presets = PresetManager(self.storage, self.config, self.logger)
        self.sessions = SessionManager(self.storage, self.config, self.logger)
        self.models = ModelManager(self.storage, self.config)
        self.chat = ChatEngine(self.storage, ChatEngineConfig.from_mapping(self.config), logger=self.logger, model_manager=self.models)
        llm = self.config.get("llm", {})
        self.compare = ModelCompareService(mock_mode=bool(llm.get("mock_mode", True)), model_manager=self.models, chat_config=self.config)
        await self.presets.initialize_builtin_presets()

    async def close(self) -> None:
        await self.logger.close()
        await self.storage.close()

    async def select(self, user_id: str | None) -> None:
        if not user_id:
            raise HTTPException(401, "请先选择用户")
        try:
            user = await self.users.switch_user_by_id(user_id)
        except ValueError as exc:
            raise HTTPException(404, str(exc)) from exc
        self.sessions.set_current_user(user)
        self.presets.set_current_user(user)
        self.models.set_current_user(user.id)


services = Services()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await services.start()
    yield
    await services.close()


app = FastAPI(title="LangChain Chat Web", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.exception_handler(ValueError)
async def value_error(_: Request, exc: ValueError):
    from fastapi.responses import JSONResponse
    return JSONResponse({"detail": str(exc)}, status_code=400)


@app.get("/")
async def index():
    return FileResponse(
        STATIC / "index.html",
        headers={"Cache-Control": "no-cache, must-revalidate"},
    )


def dump(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    return value


@app.get("/api/bootstrap")
async def bootstrap(x_user_id: str | None = Header(None)):
    users = await services.users.list_users()
    result: dict[str, Any] = {"users": [dump(x) for x in users]}
    if x_user_id:
        await services.select(x_user_id)
        result.update({
            "sessions": [dump(x) for x in await services.sessions.list_sessions()],
            "presets": [dump(x) for x in await services.presets.list_presets() if x],
            "models": [dump(x) for x in await services.models.list_models()],
            "statistics": dump(await services.sessions.get_current_user_statistics()),
        })
    return result


@app.post("/api/users")
async def create_user(body: Payload):
    return dump(await services.users.create_user(str(body.data.get("username", ""))))


@app.delete("/api/users/{user_id}")
async def delete_user(user_id: str):
    await services.users.delete_user(user_id, confirm=True)
    return {"ok": True}


@app.post("/api/sessions")
async def create_session(body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return dump(await services.sessions.create_session(model_name=body.data.get("model_name"), preset_id=body.data.get("preset_id")))


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return {"session": dump(await services.sessions.get_session(session_id)), "messages": [dump(x) for x in await services.sessions.list_messages(session_id)]}


@app.patch("/api/sessions/{session_id}")
async def update_session(session_id: str, body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    if "title" in body.data:
        session = await services.sessions.rename_session(session_id, str(body.data["title"]))
    elif "model_name" in body.data:
        session = await services.sessions.switch_session_model(session_id, str(body.data["model_name"]))
    else:
        session = await services.sessions.update_session_preset(session_id, body.data.get("preset_id"))
    return dump(session)


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    await services.sessions.delete_session(session_id, confirm=True)
    return {"ok": True}


@app.get("/api/sessions/{session_id}/export")
async def export_session(session_id: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return FileResponse(await services.sessions.export_session_markdown(session_id), filename="conversation.md")


@app.get("/api/export/all")
async def export_all_sessions(x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    sessions = await services.sessions.list_sessions()
    if not sessions:
        raise HTTPException(400, "当前用户还没有可导出的会话")
    archive = BytesIO()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as bundle:
        for session in sessions:
            path = await services.sessions.export_session_markdown(session.id)
            bundle.writestr(path.name, await _read_bytes(path))
    return Response(
        archive.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="all-conversations.zip"'},
    )


async def _read_bytes(path: Path) -> bytes:
    import asyncio

    return await asyncio.to_thread(path.read_bytes)


@app.post("/api/sessions/{session_id}/messages")
async def chat(session_id: str, body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    content = str(body.data.get("content", "")).strip()
    session = await services.sessions.get_session(session_id)
    preset = await services.presets.resolve_preset(session.preset_id)
    await services.chat.select_model(session.model_name)
    await services.sessions.save_user_message_before_llm(session_id, content)

    async def events():
        collected: list[str] = []
        try:
            async for event in services.chat.stream_chat(session_id, content, preset):
                if event.type == "chunk":
                    collected.append(event.content)
                if event.type == "done":
                    completion = event.token_stats.total_completion_tokens if event.token_stats else 0
                    await services.sessions.save_ai_message_after_stream(
                        session_id,
                        event.content or "".join(collected),
                        completion_tokens=completion,
                    )
                yield f"data: {json.dumps(dump(event), ensure_ascii=False)}\n\n"
        except Exception as exc:
            yield f"data: {json.dumps({'type':'error','content':str(exc)}, ensure_ascii=False)}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream")


@app.get("/api/search")
async def search(q: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return [dump(x) for x in await services.sessions.search_messages(q)]


@app.post("/api/presets")
async def create_preset(body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return dump(await services.presets.create_custom_preset(**body.data))


@app.patch("/api/presets/{preset_id}")
async def edit_preset(preset_id: str, body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return dump(await services.presets.edit_custom_preset(preset_id, **body.data))


@app.delete("/api/presets/{preset_id}")
async def delete_preset(preset_id: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    await services.presets.delete_custom_preset(preset_id, confirm=True)
    return {"ok": True}


@app.post("/api/models")
async def create_model(body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    data = dict(body.data)
    secret = str(data.pop("secret", ""))
    overwrite = bool(data.pop("overwrite", False))
    data.setdefault(
        "api_key_env_name",
        services.models.api_key_env_name_for(
            str(data.get("model_name", "")),
            str(data.get("api_base_url", "")),
        ),
    )
    return dump(
        await services.models.save_model_with_secret(
            secret=secret,
            overwrite=overwrite,
            **data,
        )
    )


@app.post("/api/models/discover")
async def discover_models(body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    api_base_url = str(body.data.get("api_base_url", ""))
    secret = str(body.data.get("secret", ""))
    return {
        "model_ids": await services.models.discover_model_ids(api_base_url, secret)
    }


@app.delete("/api/models/{model_id}")
async def delete_model(model_id: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    await services.models.delete_model(model_id)
    return {"ok": True}


@app.post("/api/models/{model_id}/test")
async def test_model(model_id: str, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return {
        "connected": await services.models.test_connection(
            model_id,
            probe=_probe_model_connection,
            raise_on_error=True,
        )
    }


async def _probe_model_connection(definition: Any, secret: str | None) -> bool:
    del secret
    model = services.chat.client_factory.create(definition, services.chat.config)
    messages = [HumanMessage(content="连接测试：请仅回复 OK。")]
    if hasattr(model, "astream"):
        received = False
        async for chunk in model.astream(messages):
            content = getattr(chunk, "content", chunk)
            if not isinstance(content, (str, list)):
                return False
            received = True
        return received
    if hasattr(model, "ainvoke"):
        response = await model.ainvoke(messages)
        return isinstance(getattr(response, "content", response), (str, list))
    return False


@app.post("/api/compare")
async def compare(body: Payload, x_user_id: str | None = Header(None)):
    await services.select(x_user_id)
    return dump(await services.compare.compare_models(ModelCompareRequest(**body.data)))
