# 需求追踪矩阵

> 当前已完成 Step 01 项目骨架与配置文件。除已明确标记为 `Implemented` 的配置骨架外，其余业务能力仍保持 `Planned`。H1/H3/H4/H5 后续应标记为 `Interface Reserved`；H2 后续至少应标记为 `Stub Tested`。

| Requirement ID | Requirement Description | Implementation File(s) | Test File(s) | Status | Notes |
|---|---|---|---|---|---|
| A1 | 基于 LangChain Memory 的多轮对话，保持上下文连贯。 | `src/core/chat_engine.py`, `src/storage/message_history.py` | `tests/test_chat_engine.py` | Planned | 必须使用 LangChain Memory/MessageHistory 机制，不允许普通 list 拼接冒充。 |
| A2 | 使用 LangChain `astream` 做逐 token 流式输出，TUI 实时渲染。 | `src/core/chat_engine.py`, `src/ui/tui/chat_view.py` | `tests/test_chat_engine.py`, `tests/test_tui_chat_view.py` | Planned | 需验证异步 token 流。 |
| A3 | 全链路 async/await：LLM、文件 IO、数据库、用户输入均异步。 | `src/core/*`, `src/storage/*`, `src/ui/tui/*` | `tests/test_async_boundaries.py` | Planned | 用户输入也必须异步。 |
| A4 | OpenAI 兼容 LLM 后端可配置，支持运行时切换提供商。 | `src/core/config_manager.py`, `src/core/chat_engine.py` | `tests/test_config_manager.py`, `tests/test_chat_engine.py` | Planned | API Key 从 `.env` 读取，不硬编码。 |
| A5 | 同一会话内可切换模型并保留上下文。 | `src/core/chat_engine.py`, `src/core/session_manager.py` | `tests/test_chat_engine.py` | Planned | 切换 LLM provider，不重置 Memory。 |
| B1 | 首次使用创建用户，用户名唯一校验。 | `src/core/user_manager.py`, `src/storage/base.py` | `tests/test_user_manager.py` | Planned | 覆盖重复用户名。 |
| B2 | 运行时切换到其他用户并加载其数据。 | `src/core/user_manager.py`, `src/ui/tui/menu_view.py` | `tests/test_user_manager.py`, `tests/test_tui_menu.py` | Planned | 切换后重新绑定会话范围。 |
| B3 | 删除用户及关联数据，需二次确认。 | `src/core/user_manager.py`, `src/storage/base.py`, `src/ui/tui/menu_view.py` | `tests/test_user_manager.py` | Planned | 删除会话、消息、预设、配置。 |
| B4 | 不同用户数据完全隔离。 | `src/core/user_manager.py`, `src/storage/*` | `tests/test_user_isolation.py` | Planned | 搜索、列表、导出都必须按 user_id 限定。 |
| C1 | 新建会话，清空上下文并生成唯一 session_id。 | `src/core/session_manager.py`, `src/core/chat_engine.py` | `tests/test_session_manager.py` | Planned | 新会话绑定用户、模型、预设。 |
| C2 | 加载历史会话继续对话。 | `src/core/session_manager.py`, `src/storage/message_history.py` | `tests/test_session_manager.py` | Planned | 加载后 Memory 从存储恢复。 |
| C3 | 展示当前用户会话列表和元信息。 | `src/core/session_manager.py`, `src/ui/tui/menu_view.py` | `tests/test_session_manager.py`, `tests/test_tui_menu.py` | Planned | 标题、模型、预设、创建/更新时间。 |
| C4 | 会话自动标题和手动重命名。 | `src/core/session_manager.py`, `src/ui/tui/menu_view.py` | `tests/test_session_manager.py` | Planned | 自动标题来自 C7。 |
| C5 | 删除指定会话及全部消息，需二次确认。 | `src/core/session_manager.py`, `src/storage/base.py` | `tests/test_session_manager.py` | Planned | 仅可删除当前用户会话。 |
| C6 | 会话自动保存，异常退出不丢失用户消息。 | `src/core/chat_engine.py`, `src/core/session_manager.py`, `src/storage/base.py` | `tests/test_session_manager.py`, `tests/test_chat_engine.py` | Planned | 用户消息提交后立即落库；AI 完成后落库。 |
| C7 | 首轮用户消息前 30 字符生成会话标题。 | `src/core/session_manager.py` | `tests/test_session_manager.py` | Planned | 中文字符按 Python 字符切片处理。 |
| D1 | 内置多种系统预设，所有用户共享。 | `config/presets.yaml`, `src/core/preset_manager.py` | `tests/test_preset_manager.py` | Planned | Step 1 已创建内置预设配置文件；加载与管理逻辑后续实现。 |
| D2 | 用户自定义预设增删改，按用户隔离。 | `src/core/preset_manager.py`, `src/storage/base.py` | `tests/test_preset_manager.py` | Planned | 不允许修改他人预设。 |
| D3 | 新建会话时选择预设或不使用预设。 | `src/core/session_manager.py`, `src/core/preset_manager.py`, `src/ui/tui/menu_view.py` | `tests/test_session_manager.py` | Planned | 预设写入 session 元数据。 |
| D4 | TUI 提供预设管理菜单。 | `src/ui/tui/menu_view.py`, `src/ui/tui/widgets.py` | `tests/test_tui_menu.py` | Planned | 包含列表、新增、编辑、删除。 |
| E1 | 当前用户历史会话关键词搜索。 | `src/core/session_manager.py`, `src/storage/base.py` | `tests/test_search.py` | Planned | 仅搜索当前用户。 |
| E2 | 每轮和累计 token 用量统计。 | `src/core/chat_engine.py`, `src/core/session_manager.py` | `tests/test_token_usage.py` | Planned | mock 模式提供可预测 token 统计。 |
| F1 | 指定会话导出为 Markdown。 | `src/core/session_manager.py`, `src/core/exporter.py` | `tests/test_export.py` | Planned | 导出完整会话。 |
| F2 | 导出到 `data/users/{username}/exports/`，文件名包含标题和日期。 | `src/core/exporter.py` | `tests/test_export.py` | Planned | 路径必须限制在用户目录。 |
| G1 | LLM 调用超时自动重试，配置化。 | `src/core/chat_engine.py`, `config.yaml` | `tests/test_retry_timeout.py` | Planned | Step 1 已创建 timeout 和 max_retries 配置；重试逻辑后续实现。 |
| G2 | JSON 结构化日志，记录关键操作和错误。 | `src/core/logging_manager.py`, `config/logging.yaml` | `tests/test_logging.py` | Planned | Step 1 已创建 JSON 日志配置；日志管理器后续实现。 |
| G3 | `.env`、`config.yaml`、`config/logging.yaml` 配置管理。 | `src/core/config_manager.py`, `.env.example`, `config.yaml`, `config/logging.yaml` | `tests/test_config_manager.py`, `tests/test_project_scaffold.py` | Implemented | Step 1 已提交 `.env.example`、配置文件和 `.gitignore` 保护规则；配置加载器后续实现。 |
| H1 | WebUI 统一接口预留。 | `src/interface/ui_protocol.py`, `src/ui/web/__init__.py` | `tests/test_ui_protocol.py` | Planned | Step 1 已创建 WebUI 预留包；后续状态应为 Interface Reserved。 |
| H2 | 多模型并行对比接口、数据结构、mock/stub 服务和测试。 | `src/interface/future_protocols.py`, `src/core/model_comparison.py` | `tests/test_model_comparison_stub.py` | Planned | 后续至少 Stub Tested；默认不调用真实多模型 API。 |
| H3 | 图文上传多模态输入接口预留。 | `src/interface/future_protocols.py` | `tests/test_future_protocols.py` | Planned | 后续状态应为 Interface Reserved。 |
| H4 | 语音输入/输出接口预留。 | `src/interface/future_protocols.py` | `tests/test_future_protocols.py` | Planned | 后续状态应为 Interface Reserved。 |
| H5 | Agent/Tool Calling 扩展接口预留。 | `src/interface/future_protocols.py` | `tests/test_future_protocols.py` | Planned | 后续状态应为 Interface Reserved。 |
