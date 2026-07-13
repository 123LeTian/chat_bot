# Requirements Traceability Matrix

Review basis: original requirements document `docs/需求说明文档.md` plus this traceability matrix. Core A-G requirements are implemented and covered by unit or integration tests unless noted. H1/H3/H4/H5 are reserved interfaces, not complete feature implementations. H2 is an explicit multi-model TUI workflow and concurrent service; automated tests use fake/mock clients. The current Python 3.10.20 suite passes with `219 passed, 1 skipped`.

| Requirement ID | Requirement Description | Implementation File(s) | Test File(s) | Status | Notes |
|---|---|---|---|---|---|
| A1 | Multi-turn context must use LangChain memory/message history and preserve complete persisted history. | `src/core/chat_engine.py` | `tests/test_chat_engine.py`, `tests/test_integration_flow.py` | Tested | `SessionChatMessageHistory` extends `BaseChatMessageHistory`; every persisted message is converted to a LangChain message and included without a fixed recent-message cutoff. |
| A2 | Stream tokens with LangChain-style `astream`. | `src/core/chat_engine.py`, `src/ui/tui/chat_view.py` | `tests/test_chat_engine.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | `ChatEngine.stream_chat()` yields `ChatStreamEvent` chunks and done events. |
| A3 | Keep LLM calls, file IO, database IO, and user input async. | `src/main.py`, `src/core/logging_manager.py`, `src/core/*`, `src/storage/*`, `src/ui/tui/*` | `tests/test_config_logging.py`, `tests/test_model_manager.py`, `tests/test_storage_contract.py`, `tests/test_storage.py`, `tests/test_tui_logic.py`, `tests/test_integration_flow.py` | Tested | 配置加载、模型 dotenv/JSON、结构化日志和文件后端 IO 通过 `asyncio.to_thread` 离开事件循环；数据库、LLM 流和 `prompt_toolkit` 输入使用异步 API。线程身份测试覆盖启动配置与模型密钥读取。 |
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
| E2 | Token usage statistics. | `src/core/chat_engine.py`, `src/core/session_manager.py`, `src/ui/tui/widgets.py` | `tests/test_chat_engine.py`, `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | `ChatOpenAI` enables `stream_usage`; raw stream chunks retain provider `usage_metadata`, which is preferred for turn and accumulated totals. Character estimation is used only when a compatible provider omits usage metadata. |
| F1 | Export a session as Markdown. | `src/core/session_manager.py` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | Export includes title, created time, model, preset, token stats, and full messages. |
| F2 | Export under `data/users/{username}/exports/`. | `src/core/session_manager.py`, `.gitignore` | `tests/test_session_manager.py`, `tests/test_integration_flow.py` | Tested | Export base is configurable but defaults to ignored `data/users`. |
| G1 | LLM timeout/retry configurable. | `src/core/chat_engine.py`, `config.yaml` | `tests/test_chat_engine.py` | Tested | Timeout retry success and failure paths are covered with fake models. |
| G2 | JSON structured logging. | `src/core/logging_manager.py`, `config/logging.yaml` | `tests/test_config_logging.py`, `tests/test_integration_flow.py` | Tested | JSONL logs are parseable and sensitive fields are redacted. |
| G3 | Unified `.env`, `config.yaml`, `config/logging.yaml` configuration management. | `src/core/config_manager.py`, `src/main.py` | `tests/test_config_logging.py`, `tests/test_integration_flow.py` | Tested | `EnvironmentSettings(BaseSettings)` types `.env` and process overrides. The merged YAML/logging/environment tree is then validated by nested `ApplicationSettings(BaseSettings)` models covering storage, LLM, TUI, export, and logging sections while preserving extension keys and the existing mapping contract. |
| H1 | Future WebUI interface. | `src/interface/ui_protocol.py`, `src/ui/web/__init__.py`, `docs/future_extensions.md` | `tests/test_tui_logic.py`, `tests/test_future_interfaces.py` | Interface Reserved | Not a complete WebUI. No Web framework is introduced. |
| H2 | Multi-model parallel comparison. | `src/models/schemas.py`, `src/interface/compare_protocol.py`, `src/core/model_compare.py`, `src/ui/tui/app.py`, `src/ui/tui/screens.py`, `docs/future_extensions.md` | `tests/test_model_compare.py`, `tests/test_tui_logic.py` | Implemented | TUI requires at least two selected configured models; the service uses `asyncio.gather`, provider usage metadata when available, and per-model error isolation. Default tests use fake/mock clients and incur no API cost. |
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

> 审计说明：原 Debug 03 tag 实现不完整。v2 纠正候选版本补充了聊天输入行擦除、反馈刷新、历史/搜索分页、预设 CRUD 和导出页面顺序的真实路由测试。

| Requirement | Implementation | Verification |
|---|---|---|
| Persisted safe model CRUD | `ModelDefinition`, `ModelManager` | `tests/test_model_manager.py` |
| Per-user default model | `ModelManager.set/get_user_default` via `UserConfig` | `tests/test_model_manager.py` |
| Persisted session preset switch | `SessionManager.update_session_preset`; all storage backends | manager/storage regression suite |
| Help/menu propagation | `_run_help_page` returns nested command result | TUI regression suite |
| Startup display minimum | injectable monotonic clock/sleeper | TUI logic regression suite |
| Unified exit screen | `render_exit_screen`, `TUIApplication.start` | renderer/TUI regression suite |

## Debug Round 04：第三次人工测试交互修复

| 分组 | 实现证据 | 测试证据 | 状态 |
|---|---|---|---|
| A1-A4 聊天等待、上下文标题、重命名独立页 | `src/ui/tui/chat_view.py`, `src/ui/tui/app.py`, `src/ui/tui/screens.py` | `tests/test_tui_logic.py` 的流生命周期、显式标题和页面清屏测试 | Tested |
| B 历史分页边界 | `render_history_sessions`, `_flow_history_sessions` | 首/中/末页命令与越界反馈测试 | Tested |
| C1-C2 搜索分页与两阶段加载 | `render_search_results`, `_flow_search_messages` | 搜索同行 prompt、动态页脚和 `l` 二阶段测试 | Tested |
| D1-D3 用户子页面、创建不切换、任意删除 | `_switch_user_flow`, `_create_user_without_switch_flow`, `_delete_user_selection_flow` | TUI 用户上下文测试、`tests/test_user_manager.py` | Tested |
| E1-E6 模型布局、目录、详情、反馈、全字段编辑 | `src/core/model_manager.py`, `_flow_model_config`, `render_model_config` | `tests/test_model_manager.py`, `tests/test_tui_logic.py` | Tested |
| F1-F3 预设分界线、表单提示、CRUD 反馈 | `manage_presets`, preset flows, `render_preset_management` | 预设持久化和输出顺序测试 | Tested |
| G 跨页面一致性 | `ScreenController.begin_screen`, 一次性 feedback、`prompt_once`、动态分页 helper 语义 | 清屏计数、输出顺序、同行 prompt 与状态变化断言 | Tested |

## Debug Round 05：第四次人工测试修复

| 分组 | 运行时实现 | 回归证据 | 状态 |
|---|---|---|---|
| A/B 一次性反馈与重绘 | `TUIApplication._flash/_begin_page`；主菜单、模型/预设选择、聊天与模型管理均按“反馈→完整页”渲染 | `test_new_chat_flash_precedes_header_once_and_existing_chat_has_none`、`test_main_menu_invalid_feedback_redraws_before_complete_page` 及既有页面顺序测试 | Tested |
| C 本地固定 mock 与零 token | `MockChatModel.astream` 固定文案；`ChatEngine.parse_token_usage` 对内置 mock 明确返回 0/0 | `test_mock_reply_is_fixed_across_inputs_and_history`、ChatEngine/TUI/集成持久化测试 | Tested |
| D1-D3 完整模型配置与密钥安全 | `ModelManager` 校验 URL/环境变量名；原子更新 dotenv、覆盖确认、失败回滚；JSON 只保存环境变量名 | `test_custom_model_validation_and_atomic_dotenv_update`、CRUD 测试 | Tested |
| D4-D5 真实客户端与连接测试 | `ModelClientFactory` 为内置 mock 或逐模型 `ChatOpenAI` 构造；新建/切换/恢复和测试连接复用此链路 | `test_model_client_factory_builds_custom_client_and_never_falls_back`、模型切换与恢复测试 | Tested |

## 调试第 06 轮：第五次人工测试交互修复

| 问题 | 运行时实现 | 回归证据 | 状态 |
|---|---|---|---|
| 1 默认模型/预设 | 选择流程与 `PresetManager.set/get_user_default` | 默认标识、回车选择、重载/删除回退测试 | 已测试 |
| 2 Rich 反馈颜色 | `screens.render_flash` | Rich 终端界面回归 | 已测试 |
| 3 聊天空输入 | `_run_chat_loop` 早期校验/整页重绘 | `test_real_chat_loop_rejects_two_blank_turns_then_sends_once` | 已测试 |
| 4 敏感表单 | 密钥输入提示前验证 URL/变量名 | 模型校验与无同步输入测试 | 已测试 |
| 5 环境文件初始化 | `_ensure_dotenv_structure` 原子补缺 | `test_dotenv_is_created_from_template_and_custom_key_is_added` | 已测试 |
| 6 连接失败 | `test_connection` 受控返回 | `test_connection_probe_exceptions_are_controlled` | 已测试 |

## Debug Round 07：第六次人工测试交互与可靠性修复

| 分组 | 运行时实现 | 回归证据 | 状态 |
|---|---|---|---|
| A thinking 生命周期 | `src/ui/tui/chat_view.py` 动画 task、非空首 chunk 判定、finally 清理 | `tests/test_tui_logic.py` 流生命周期测试 | 已测试 |
| B 原子模型切换 | `ChatEngine.prepare_model/commit_prepared_model`、`TUIApplication.switch_chat_model` | 成功切换及 `test_model_switch_persistence_failure_keeps_engine_and_storage` | 已测试 |
| C 连接探测 | 统一 `ModelClientFactory`，兼容 `astream/ainvoke` 和有效空文本 | `tests/test_model_manager.py`、连接反馈 TUI 测试 | 已测试 |
| D 完整预设与同步注入 | `config/presets.yaml`、`PresetManager.initialize_builtin_presets`、`ChatEngine.build_messages` | `tests/test_preset_manager.py`、`tests/test_chat_engine.py` | 已测试 |
| E AI 模型/预设标签 | `render_chat_stream` 的轮次快照标签、`format_preset_name` | TUI 流渲染和预设格式测试 | 已测试 |
| F 一次性反馈 | `_flash/_begin_page` 覆盖模型、预设、导出重绘路径 | flash 顺序、单次消费和连接错误测试 | 已测试 |
| G 中英文批量序号 | `parse_index_selection` 局部 Unicode 规范化和严格校验 | Unicode/非法输入参数化测试 | 已测试 |
| H 用户上下文和长列表顺序 | 搜索/导出 renderer 传 User；导出标题先于条目 | 页面渲染及导出顺序测试 | 已测试 |

## 第一次需求变更与扩展

| 编号 | 需求 | 实现 | 测试证据 | 状态 |
|---|---|---|---|---|
| REQ-001 | dev/test/prod 配置、秘密和数据源隔离 | `src/core/config_manager.py`, `config.yaml`, `config.dev.yaml`, `config.test.yaml`, `config.prod.yaml`, `.env.*.example`, `scripts/verify_multi_environment.py` | 配置/集成专项测试；三环境业务流程；MySQL 事务回滚、交叉隔离及零残留验证 | 已完成 |

### 第二次验收增量证据

| 要求 | 实现 | 验证 | 状态 |
|---|---|---|---|
| 本轮标识与失败清理 | `requirement_change_round02_`；完整环境和中途失败环境均按本次用户精确清理 | `test_round02_live_acceptance_script_covers_all_entity_cleanup_markers`；真实脚本运行 | 通过 |
| 三环境完整业务流 | 预设、两轮对话、标题、Memory、模型切换、搜索、重命名、导出 | `python -m scripts.verify_multi_environment` | 通过 |
| prod 五实体与事务 | 独立 MySQL 查询 users/sessions/messages/presets/user_configs，显式 rollback | 专用 `mysql:8.4` 容器真实运行 | 通过 |
| 交叉隔离与零残留 | 三数据源互不可见；prod 五表专用前缀均归零 | 真实脚本运行 | 通过 |
