# Step 06 Session Log

## 本阶段目标

Step
6 的目标是实现命令行 TUI 菜单与聊天界面，接入 UserManager、PresetManager、SessionManager 和 ChatEngine；使用 rich 渲染表格、Markdown 和流式输出；使用 prompt_toolkit 的异步输入；补充可测试的 UI 逻辑。不进入 Step
7。

## 起点确认

- 当前分支为 `master`。
- 工作区在开始 Step 6 前干净。
- Step 0 / Step 1 / Step 2 / Step 3 / Step 4 / Step 5 均已完成。
- 已存在 tag：`step00-planning`、`step00-git-history-record`、`step01-scaffold`、`step02-models-storage-contract`、`step02-matrix-status-fix`、`step03-storage-backends`、`step04-core-managers`、`step05-chat-engine`。
- 当前仓库根目录就是项目根目录。
- 不存在嵌套 `langchain-chat/` 目录。
- `.env`、`data/`、`logs/`、数据库文件未被 Git 跟踪。
- 本阶段未读取或打印 `.env` 完整内容。

## 完成内容

- 保存本阶段 Prompt 到 `project_records/prompts/step06_tui_prompt.md`。
- 新增 `src/interface/ui_protocol.py`：
  - 定义统一 UI 协议 `UIProtocol`。
  - 包含
    `start`、`show_main_menu`、`show_chat`、`choose_user`、`choose_session`、`choose_preset`、`render_stream`、`show_error`。
- 新增 `src/ui/tui/widgets.py`：
  - 使用 rich 构造标题面板、主菜单表格、用户表格、会话表格、预设表格和消息 Markdown。
  - 提供 token、会话、预设格式化函数。
- 新增 `src/ui/tui/menu_view.py`：
  - 提供主菜单、用户菜单、预设菜单命令路由函数。
- 新增 `src/ui/tui/chat_view.py`：
  - 消费 `ChatStreamEvent` 异步流。
  - 实时渲染 chunk，并在 done 事件后返回完整内容和 token 统计。
- 新增 `src/ui/tui/app.py`：
  - 实现 `TUIApplication`。
  - 主循环为 async。
  - 输入封装 `AsyncPrompt` 使用 `PromptSession.prompt_async`。
  - 首次启动可创建用户。
  - 可切换、创建、删除用户，删除要求二次确认。
  - 可新建会话并选择模型、选择预设或不使用预设。
  - 可浏览历史会话并继续聊天。
  - 聊天时在调用 ChatEngine 前保存用户消息，流式结束后保存 AI 消息并累计 token。
  - ChatEngine 失败时展示错误并保留用户消息。
  - 支持会话内 `/model <name>` 切换模型，并保留同一 session 历史上下文。
  - 支持 `/exit`、`/quit`、`退出` 返回主菜单，Ctrl+C / EOF 优雅退出。
  - 提供预设查看、新增、编辑、删除入口，内置预设保护由 PresetManager 保证。
  - 提供搜索当前用户消息和导出指定会话 Markdown 入口。
  - UI 层只依赖 core、models、interface 和 rich/prompt_toolkit，不直接操作具体 storage
    backend。
- 更新 `src/main.py`：
  - 正常启动 TUI。
  - 保留
    `uv run python -m src.main --smoke`，且 smoke 不进入交互、不调用真实 API、不阻塞。
- 更新 `src/core/chat_engine.py`：
  - 避免 TUI 已预保存 human message 后，ChatEngine 构造 LangChain
    messages 时重复追加同一条当前用户消息。
- 新增 `tests/test_tui_logic.py`：
  - 覆盖菜单命令路由。
  - 覆盖 widgets 格式化函数。
  - 覆盖 `UIProtocol` 可由 TUI 实现。
  - 覆盖 `src.main` 可 import。
  - 覆盖 `--smoke` 在 `MOCK_MODE=false` 环境下不阻塞。
  - 覆盖 mock 模式 app 初始化不需要真实 API Key。
  - 覆盖 prompt_toolkit 异步输入封装和不使用阻塞 `input()`。
  - 覆盖 TUI 消费 `ChatStreamEvent`。
  - 覆盖菜单路由不阻塞事件循环。
  - 覆盖一轮聊天保存 human/ai 消息和 token 累计。
  - 覆盖 TUI 层不 import 具体 storage backend。
- 更新 `docs/requirements_traceability_matrix.md`：
  - 将 Step 6 覆盖的 TUI、异步输入、流式渲染、H1 UI 协议等条目标记为 `TUI Logic Tested`
    / `TUI Async Tested` / `Interface Reserved`。

## 关键设计决策

- TUI 层不直接 import 或操作 SQLite/MySQL/File 后端，真实启动时由 `src/main.py` 用
  `StorageFactory` 创建后端，再把抽象业务 manager 注入 TUI。
- `AsyncPrompt` 延迟创建 `PromptSession`，避免测试环境中没有 Windows
  console 时 TUI 初始化失败；真正读取输入时仍优先使用 `prompt_async`。
- TUI 在调用 ChatEngine 前调用
  `SessionManager.save_user_message_before_llm`，满足用户消息先持久化要求。
- ChatEngine 构造上下文时识别最后一条历史 human
  message 是否就是当前输入，避免 TUI 预保存后重复构造当前消息。
- Step 6 只提供搜索与导出入口，并复用 Step 4 已实现的 SessionManager 能力；不进入 Step
  7 的日志和配置管理扩展。

## 命令输出摘要

| 命令                                | 结果                                          | 说明                               |
| ----------------------------------- | --------------------------------------------- | ---------------------------------- |
| `uv run python -m src.main --smoke` | 首次因默认镜像 TLS 失败，设置官方 PyPI 后通过 | smoke 不进入交互、不调用真实 API。 |
| `uv run ruff check .`               | 首次发现行宽问题，修复后通过                  | 最终输出 `All checks passed!`。    |
| `uv run pytest -q`                  | 通过                                          | `60 passed, 1 skipped`。           |

## 失败与修复

1. `uv run ...` 首次访问默认镜像失败：
   - 原因：`https://pypi.tuna.tsinghua.edu.cn/simple/` TLS handshake eof。
   - 修复：质量命令设置 `$env:UV_DEFAULT_INDEX='https://pypi.org/simple'` 后重跑。
   - 结果：通过。

2. `ruff` 首次发现两处行宽超过 100：
   - 修复：拆分长函数签名和长表达式。
   - 结果：通过。

3. `pytest` 首次发现 `PromptSession()` 在 Windows 非交互测试环境中构造失败：
   - 修复：`AsyncPrompt` 改为延迟创建
     `PromptSession`；TUI 初始化和菜单路由不需要真实控制台。
   - 结果：通过。

## 安全处理

- 未读取或打印 `.env` 完整内容。
- 未把 API Key 写入日志、README、project_records、测试输出或 Git。
- `--smoke` 不进入交互、不构造真实 API 调用。
- 默认 pytest 使用 mock/fake 模式，不调用真实 API。
- `.env`、`data/`、`logs/`、数据库文件未被 Git 跟踪。

## 未实现内容

- 未进入 Step 7。
- 未实现结构化日志管理器。
- 未扩展独立 ConfigManager。
- 未做复杂交互 E2E 测试；当前测试覆盖可测试 UI 逻辑、协议和异步边界。

## 3W1H 说明

| 框架 | 说明                                                                                                                                                                  |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| What | 本阶段实现命令行 TUI、统一 UI 协议、菜单路由、聊天流式渲染、异步输入封装和 TUI 逻辑测试。                                                                             |
| Why  | 在已有业务层和 ChatEngine 之上接入 UI，可以验证用户、会话、预设、聊天、搜索和导出入口是否能通过统一界面协作，同时保持 UI 不越界访问存储。                             |
| Who  | 面向后续人工体验确认者、WebUI 适配者、测试维护者和学习 async TUI 分层设计的读者。                                                                                     |
| How  | 使用 rich 渲染表格与 Markdown，使用 prompt_toolkit 的 `prompt_async` 处理输入，通过 manager 注入串联业务层，并用 pytest 验证路由、协议、流事件、mock 安全和依赖边界。 |

## Step 6 模型切换持久化修复

### 修复背景

Step 6 完成后自检发现 `/model <name>` 只调用 `ChatEngine.switch_model` 并更新内存中的
`Session` 对象，没有把新的 `model_name`
持久化到存储层。该问题会影响 A5 的运行期模型切换语义，也会影响 C3 会话列表展示当前模型。

### 修复内容

- 在 `StorageBackend` 契约中新增
  `update_session_model(session_id, model_name) -> Session`。
- 在 `SQLiteBackend`、`FileBackend`、`MySQLBackend` 中实现该方法，只更新
  `sessions.model_name` 和 `updated_at`，不改 Message schema。
- 在 `SessionManager` 中新增
  `switch_session_model`，先校验当前用户拥有该 session，再调用存储层更新模型。
- 在 TUI `/model <name>` 路径中同时调用 `ChatEngine.switch_model` 和
  `SessionManager.switch_session_model`。
- 补充测试覆盖 SQLite/File 持久化、MySQL 方法存在且默认不连接、SessionManager 重新 get/list
  session 可看到新模型、TUI 模型命令同步更新 ChatEngine 和持久化 session、历史消息不丢失。

### 安全边界

- 未进入 Step 7。
- 未读取或打印 `.env` 完整内容。
- 未调用真实 API。
- 未提交 `.env`、`data/`、`logs/` 或数据库文件。
