# Requirements Traceability Matrix

Step 9 review basis: original requirements document `docs/需求说明文档.md` plus this traceability matrix. Core A-G requirements are implemented and covered by unit or integration tests unless noted. H1/H3/H4/H5 are reserved interfaces, not complete feature implementations. H2 is a mock/stub multi-model comparison service and does not call real multi-model APIs by default.

| Requirement ID | Requirement Description | Implementation File(s) | Test File(s) | Status | Notes |
|---|---|---|---|---|---|
| A1 | Multi-turn context must use LangChain memory/message history, not plain list-only history. | `src/core/chat_engine.py` | `tests/test_chat_engine.py`, `tests/test_integration_flow.py` | Tested | `SessionChatMessageHistory` extends `BaseChatMessageHistory` and loads stored messages into LangChain message objects. |
| A2 | Stream tokens with LangChain-style `astream`. | `src/core/chat_engine.py`, `src/ui/tui/chat_view.py` | `tests/test_chat_engine.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | `ChatEngine.stream_chat()` yields `ChatStreamEvent` chunks and done events. |
| A3 | Keep LLM calls, file IO, database IO, and user input async. | `src/core/*`, `src/storage/*`, `src/ui/tui/*` | `tests/test_storage_contract.py`, `tests/test_storage.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | Storage contract and TUI prompt wrapper are async; exports use async boundary via `asyncio.to_thread`. |
| A4 | OpenAI-compatible backend configurable by `.env`/config. | `src/core/config_manager.py`, `src/core/chat_engine.py`, `config.yaml`, `.env.example` | `tests/test_config_logging.py`, `tests/test_chat_engine.py`, `tests/test_integration_flow.py` | Tested | `.env` is loaded by `ConfigManager`; default tests stay in mock mode. |
| A5 | Switch model during a session while preserving history and persisting `Session.model_name`. | `src/core/chat_engine.py`, `src/core/session_manager.py`, `src/storage/*`, `src/ui/tui/app.py` | `tests/test_chat_engine.py`, `tests/test_session_manager.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | `ChatEngine.switch_model()` and `SessionManager.switch_session_model()` update runtime and persisted state. |
| B1 | Create first user with unique username. | `src/core/user_manager.py`, `src/storage/*`, `src/ui/tui/app.py` | `tests/test_user_manager.py`, `tests/test_storage.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | Storage enforces uniqueness; manager tracks current user. |
| B2 | Switch users at runtime. | `src/core/user_manager.py`, `src/ui/tui/app.py` | `tests/test_user_manager.py`, `tests/test_tui_logic.py` | Tested | Current user is synchronized into managers. |
| B3 | Delete user with confirmation. | `src/core/user_manager.py`, `src/ui/tui/app.py` | `tests/test_user_manager.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | `confirm=True` is required. |
| B4 | Isolate user data. | `src/storage/*`, `src/core/session_manager.py`, `src/core/preset_manager.py` | `tests/test_storage.py`, `tests/test_session_manager.py`, `tests/test_preset_manager.py`, `tests/test_integration_flow.py` | Tested | Sessions, messages, and private presets are scoped by user. |
| C1 | Create sessions with unique `session_id`. | `src/models/schemas.py`, `src/core/session_manager.py`, `src/storage/*` | `tests/test_schemas.py`, `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | UUID-based IDs are used. |
| C2 | Load historical sessions and continue chatting. | `src/core/session_manager.py`, `src/core/chat_engine.py` | `tests/test_session_manager.py`, `tests/test_chat_engine.py`, `tests/test_integration_flow.py` | Tested | History is loaded from storage into LangChain messages. |
| C3 | Display/list current user's sessions with metadata. | `src/core/session_manager.py`, `src/ui/tui/widgets.py` | `tests/test_session_manager.py`, `tests/test_tui_logic.py` | Tested | Session table includes title, model, and token metadata. |
| C4 | Auto-title and manual rename sessions. | `src/core/session_manager.py`, `src/storage/*` | `tests/test_session_manager.py`, `tests/test_storage.py` | Tested | First user message generates title; rename is supported. |
| C5 | Delete sessions and messages with confirmation. | `src/core/session_manager.py`, `src/storage/*` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | `confirm=True` is required; messages cascade/delete with session. |
| C6 | Persist user message before LLM call; persist AI message after stream. | `src/core/session_manager.py`, `src/ui/tui/app.py` | `tests/test_session_manager.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | Human message survives LLM failure path. |
| C7 | Generate session title from first user message. | `src/core/session_manager.py` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | First 30 characters are used. |
| D1 | Built-in shared presets. | `config/presets.yaml`, `src/core/preset_manager.py` | `tests/test_preset_manager.py`, `tests/test_integration_flow.py` | Tested | Built-ins initialize from YAML. |
| D2 | User custom preset CRUD with isolation. | `src/core/preset_manager.py`, `src/storage/*` | `tests/test_preset_manager.py`, `tests/test_integration_flow.py` | Tested | Private presets are user-scoped. |
| D3 | Select preset or no preset for new sessions. | `src/core/session_manager.py`, `src/ui/tui/app.py` | `tests/test_session_manager.py`, `tests/test_tui_logic.py` | Tested | Session stores optional `preset_id`. |
| D4 | TUI preset management menu. | `src/ui/tui/app.py`, `src/ui/tui/menu_view.py`, `src/ui/tui/widgets.py` | `tests/test_tui_logic.py` | Tested | Route and UI logic are covered; full manual TUI experience still needs human operation. |
| E1 | Search current user's historical messages. | `src/core/session_manager.py`, `src/storage/*`, `src/ui/tui/widgets.py` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | Results include session title, role, time, and content. |
| E2 | Token usage statistics. | `src/core/chat_engine.py`, `src/core/session_manager.py`, `src/ui/tui/widgets.py` | `tests/test_chat_engine.py`, `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | Turn and accumulated session totals are tracked. |
| F1 | Export a session as Markdown. | `src/core/session_manager.py` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | Export includes title, created time, model, preset, token stats, and full messages. |
| F2 | Export under `data/users/{username}/exports/`. | `src/core/session_manager.py`, `.gitignore` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | Export base is configurable but defaults to ignored `data/users`. |
| G1 | LLM timeout/retry configurable. | `src/core/chat_engine.py`, `config.yaml` | `tests/test_chat_engine.py` | Tested | Timeout retry success and failure paths are covered with fake models. |
| G2 | JSON structured logging. | `src/core/logging_manager.py`, `config/logging.yaml` | `tests/test_config_logging.py`, `tests/test_integration_flow.py` | Tested | JSONL logs are parseable and sensitive fields are redacted. |
| G3 | Unified `.env`, `config.yaml`, `config/logging.yaml` configuration management. | `src/core/config_manager.py`, `src/main.py` | `tests/test_config_logging.py`, `tests/test_integration_flow.py` | Tested | `ConfigManager` is the unified config entry; `ChatEngineConfig` no longer calls `load_dotenv()` directly. |
| H1 | Future WebUI interface. | `src/interface/ui_protocol.py`, `src/ui/web/__init__.py`, `docs/future_extensions.md` | `tests/test_tui_logic.py`, `tests/test_future_interfaces.py` | Interface Reserved | Not a complete WebUI. No Web framework is introduced. |
| H2 | Multi-model parallel comparison. | `src/models/schemas.py`, `src/interface/compare_protocol.py`, `src/core/model_compare.py`, `docs/future_extensions.md` | `tests/test_model_compare_stub.py`, `tests/test_integration_flow.py` | Stub Tested | Mock/stub only; uses `asyncio.gather`; default does not call real multi-model APIs. |
| H3 | Multimodal image/file input. | `src/models/schemas.py`, `src/interface/multimodal_protocol.py`, `docs/future_extensions.md` | `tests/test_future_interfaces.py` | Interface Reserved | Not a full upload/OCR/image-recognition implementation. |
| H4 | Speech input/output. | `src/models/schemas.py`, `src/interface/audio_protocol.py`, `docs/future_extensions.md` | `tests/test_future_interfaces.py` | Interface Reserved | Not a full speech implementation. |
| H5 | Tool Calling / Agent extension. | `src/models/schemas.py`, `src/interface/tool_protocol.py`, `docs/future_extensions.md` | `tests/test_future_interfaces.py` | Interface Reserved / Basic Registry Implemented | Registry only stores safe tool metadata; no dangerous default tools or execution path. |

## Debug Round 01: TUI ASCII horizontal layout

| Concern | Implementation evidence | Test evidence | Status |
|---|---|---|---|
| Horizontal ASCII page hierarchy, without vertical or box borders | `src/ui/tui/screens.py`, `src/ui/tui/widgets.py`, `src/ui/tui/chat_view.py` | `tests/test_tui_logic.py::test_ascii_screens_have_no_vertical_or_box_borders` | Tested |
| Centralized menu-page clear semantics with ANSI disabled in tests | `src/ui/tui/router.py`, `src/ui/tui/app.py` | `tests/test_tui_logic.py::test_screen_controller_records_clear_without_ansi` | Tested |
| Two-step model/preset selection and centralized chat-command parsing | `src/ui/tui/app.py`, `src/ui/tui/commands.py` | `tests/test_tui_logic.py` | Tested |
| Continuous chat streaming and user-message-before-LLM persistence | `src/ui/tui/chat_view.py`, `src/ui/tui/app.py` | `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested |
## Debug Round 02: TUI interaction experience

| Requirement | Implementation | Verification | Status |
|---|---|---|---|
| One visible prompt per primary input point | `TUIApplication.prompt_once`, screen-owned footer prompts | `tests/test_tui_logic.py` | Complete |
| Startup status precedes real user lookup | `_run_welcome_flow` renders then calls `UserManager.list_users` | smoke/full regression | Complete |
| Two-stage history operations | `_flow_history_sessions` supports `l/r/d` then index; compound legacy input remains | TUI logic tests | Complete |
| One user/AI/token rendering path | `screens.render_user_bubble`, `chat_view.render_chat_stream`, app-level persisted totals | captured renderer tests | Complete |
| Standalone chat help lifecycle | `_run_help_page` clears and restores chat header | TUI logic/full regression | Complete |
| Main-menu batch export | strict `parse_index_selection`; current-session export remains `/export` only | parser and screen tests | Complete |
# Debug Round 03 traceability

> Audit note: the original Debug 03 tag was incomplete. The v2 corrective candidate adds routed interaction tests for chat input erasure, feedback refresh, history/search pagination, preset CRUD, and export screen ordering.

| Requirement | Implementation | Verification |
|---|---|---|
| Persisted safe model CRUD | `ModelDefinition`, `ModelManager` | `tests/test_model_manager.py` |
| Per-user default model | `ModelManager.set/get_user_default` via `UserConfig` | `tests/test_model_manager.py` |
| Persisted session preset switch | `SessionManager.update_session_preset`; all storage backends | manager/storage regression suite |
| Help/menu propagation | `_run_help_page` returns nested command result | TUI regression suite |
| Startup display minimum | injectable monotonic clock/sleeper | TUI logic regression suite |
| Unified exit screen | `render_exit_screen`, `TUIApplication.start` | renderer/TUI regression suite |
