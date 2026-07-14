# langchain-chat 架构设计文档

## 1. 需求边界

本项目是一个教学型 LangChain 多轮会话系统，当前已完成 TUI、核心业务层、数据模型层、可插拔存储层、扩展协议层、多环境配置和 H2 多模型并行对比功能。

本项目最终必须实现：

- 基于 LangChain Memory 的多轮对话，而不是用普通 list 拼接历史后冒充记忆。
- 使用 LangChain `astream` 做逐 token 流式输出。
- 全链路异步：LLM 调用、文件 IO、数据库读写、用户输入全部通过 `async/await` 组织。
- 当前只实现 TUI；WebUI 仅预留统一接口。
- 用户、会话、预设、搜索、导出、统计、配置、结构化日志等核心功能。
- H1/H3/H4/H5 后期能力的数据结构和接口预留；H2 多模型并行对比已接入 TUI，并通过统一模型目录显式调用所选模型。
- mock 模式必须可在没有真实 API Key 的情况下运行测试。

本阶段不做：

- 不创建业务源码。
- 不安装依赖。
- 不创建 `.env` 或任何真实密钥。
- 不实现 TUI、存储后端、LangChain 调用或测试代码。

## 2. 技术栈

项目技术栈必须严格限定为：

| 类别 | 技术 |
|---|---|
| Python 与环境 | Python 3.10+、uv、asyncio |
| LangChain | langchain、langchain-core、langchain-openai |
| 存储 | aiosqlite、aiomysql、异步文件 IO 适配 |
| TUI | rich、prompt_toolkit |
| 配置与模型 | pydantic、pydantic-settings、python-dotenv、pyyaml |
| 测试与质量 | pytest、pytest-asyncio、ruff |

## 3. 分层架构图

```mermaid
flowchart TD
    TUI["UI 实现层：TUI<br/>prompt_toolkit async input + rich render"]
    WEB["未来 UI 实现层：WebUI<br/>仅预留，不实现"]
    UIP["接口定义层：UI Protocol<br/>统一输入、输出、菜单、事件协议"]
    CORE["业务层：ChatEngine / UserManager / SessionManager / PresetManager"]
    MODELS["数据模型层：Pydantic Schemas<br/>User / Session / Message / Preset / Config / H1-H5 DTO"]
    STORAGE["存储层接口：StorageBackend"]
    SQLITE["SQLiteBackend<br/>aiosqlite"]
    MYSQL["MySQLBackend<br/>aiomysql"]
    FILE["FileBackend<br/>异步文件适配"]
    LLM["LLM Provider<br/>LangChain ChatOpenAI / MockChatModel"]
    LOG["结构化日志<br/>JSON logs"]

    TUI --> UIP
    WEB --> UIP
    UIP --> CORE
    CORE --> MODELS
    CORE --> STORAGE
    STORAGE --> SQLITE
    STORAGE --> MYSQL
    STORAGE --> FILE
    CORE --> LLM
    CORE --> LOG
    STORAGE --> LOG
```

## 4. 模块职责

| 分层 | 规划模块 | 职责 |
|---|---|---|
| 业务层 | `src/core/chat_engine.py` | 负责 LangChain 调用、Memory 绑定、`astream` 流式输出、mock 模式、超时重试、模型切换、token 统计汇总。 |
| 业务层 | `src/core/user_manager.py` | 负责用户创建、切换、删除、唯一性校验和用户隔离规则。 |
| 业务层 | `src/core/session_manager.py` | 负责会话创建、加载、列表、重命名、删除、搜索、导出和异常退出保护策略。 |
| 业务层 | `src/core/preset_manager.py` | 负责系统内置预设和用户自定义预设管理。 |
| 业务层 | `src/core/config_manager.py` | 负责 `.env`、`config.yaml`、`config/logging.yaml` 的组合加载和校验。 |
| 数据模型层 | `src/models/schemas.py` | 定义 User、Session、Message、Preset、UserConfig、LLM 配置、导出任务、H1-H5 预留 DTO。 |
| 存储层 | `src/storage/base.py` | 定义异步存储接口。 |
| 存储层 | `src/storage/sqlite_backend.py` | 默认 SQLite 异步存储实现。 |
| 存储层 | `src/storage/mysql_backend.py` | MySQL 异步存储实现，密码来自 `.env`。 |
| 存储层 | `src/storage/file_backend.py` | 文件存储后端，用于教学、调试或轻量场景。 |
| 存储层 | `src/storage/factory.py` | 根据配置创建具体存储后端。 |
| 接口定义层 | `src/interface/ui_protocol.py` | 定义 TUI/WebUI 共同遵守的 UI 协议，避免业务层依赖具体界面。 |
| UI 实现层 | `src/ui/tui/*` | 使用 `prompt_toolkit` 和 `rich` 实现菜单、聊天、预设管理、搜索、导出等命令行交互。 |
| UI 预留 | `src/ui/web/__init__.py` | 只保留模块边界，不实现 WebUI。 |
| 扩展能力 | `src/interface/*_protocol.py`、`src/core/model_compare.py` | H1/H3/H4/H5 预留接口；H2 提供真实并行服务和 fake/mock 测试。 |

## 5. A1-H5 需求拆解

| ID | 需求拆解 | 必须实现 | 接口预留 | 测试覆盖 | 文档覆盖 |
|---|---|---:|---:|---:|---:|
| A1 | 基于 LangChain Memory 的多轮上下文，支持连续对话。 | 是 | 否 | 是 | 是 |
| A2 | 使用 LangChain `astream` 逐 token 流式输出，TUI 实时渲染。 | 是 | 否 | 是 | 是 |
| A3 | LLM、文件 IO、数据库读写、用户输入全链路异步。 | 是 | 否 | 是 | 是 |
| A4 | OpenAI 兼容后端可配置，`.env` 提供 base URL、key、model。 | 是 | 否 | 是 | 是 |
| A5 | 会话内模型切换，并保留历史上下文。 | 是 | 否 | 是 | 是 |
| B1 | 首次使用创建用户，用户名唯一。 | 是 | 否 | 是 | 是 |
| B2 | 运行时切换用户并加载用户数据。 | 是 | 否 | 是 | 是 |
| B3 | 删除用户及关联数据，二次确认。 | 是 | 否 | 是 | 是 |
| B4 | 用户数据隔离。 | 是 | 否 | 是 | 是 |
| C1 | 新建会话并生成唯一 session_id。 | 是 | 否 | 是 | 是 |
| C2 | 加载历史会话继续对话。 | 是 | 否 | 是 | 是 |
| C3 | 展示当前用户会话列表和元信息。 | 是 | 否 | 是 | 是 |
| C4 | 自动标题和手动重命名。 | 是 | 否 | 是 | 是 |
| C5 | 删除会话及消息，二次确认。 | 是 | 否 | 是 | 是 |
| C6 | 自动保存；异常退出不丢失用户消息。 | 是 | 否 | 是 | 是 |
| C7 | 首轮用户消息前 30 字符生成标题。 | 是 | 否 | 是 | 是 |
| D1 | 系统内置共享预设。 | 是 | 否 | 是 | 是 |
| D2 | 用户自定义预设增删改。 | 是 | 否 | 是 | 是 |
| D3 | 新会话选择预设或不使用预设。 | 是 | 否 | 是 | 是 |
| D4 | TUI 预设管理菜单。 | 是 | 否 | 是 | 是 |
| E1 | 当前用户历史消息关键词搜索。 | 是 | 否 | 是 | 是 |
| E2 | 本轮和累计 token 用量统计。 | 是 | 否 | 是 | 是 |
| F1 | 指定会话导出 Markdown。 | 是 | 否 | 是 | 是 |
| F2 | 导出到 `data/users/{username}/exports/`。 | 是 | 否 | 是 | 是 |
| G1 | LLM 超时和重试，配置化。 | 是 | 否 | 是 | 是 |
| G2 | JSON 结构化日志，独立 logging 配置。 | 是 | 否 | 是 | 是 |
| G3 | `.env`、`config.yaml`、`config/logging.yaml` 配置管理。 | 是 | 否 | 是 | 是 |
| H1 | 统一 UI 协议，WebUI 后期实现。 | 否 | 是 | 是 | 是 |
| H2 | 多模型并行对比接口、数据结构、真实并行服务、TUI 入口和测试。 | 已实现 | 是 | 是 | 是 |
| H3 | 多模态图片和文件上传接口。 | 否 | 是 | 是 | 是 |
| H4 | 语音输入/输出接口。 | 否 | 是 | 是 | 是 |
| H5 | Agent/Tool Calling 扩展接口。 | 否 | 是 | 是 | 是 |

## 6. 文档内部冲突与处理策略

| 冲突或容易误解点 | 处理策略 |
|---|---|
| C6 写着“每轮对话完成后自动持久化”，但用户特别强调“异常退出不丢失用户消息”。如果只在 LLM 完整回复后保存，会在用户输入后、LLM 返回前崩溃时丢失用户消息。 | 采用“用户消息先落库、AI 消息完成后落库”的事务策略。用户提交后立即保存 human message 和会话更新时间；AI 流式回复先在内存缓冲，结束后保存 ai message 和 token 统计。这样即使异常退出，也不会丢失用户消息。 |
| H 表格说扩展能力当前阶段以接口预留为主，但用户要求 H2 基础功能完成后必须实现。 | H1/H3/H4/H5 只做接口与数据结构预留；H2 已提供真实并行对比服务、TUI 入口和 pytest-asyncio/fake-client 测试，只有用户显式发起时才调用真实 API。 |
| 需求文档给出固定依赖版本，但用户要求“严格使用”技术栈，未要求本阶段安装依赖。 | Step 1 在 `pyproject.toml` 中声明依赖；是否完全钉死版本会按文档版本优先。当前 Step 00 只记录规划，不安装。 |
| 最终目录结构包含 WebUI 目录，但当前只允许实现 TUI。 | 创建 WebUI 预留模块和 UI 协议，不实现 Web 路由、服务器或页面。 |

## 7. 数据流

```mermaid
sequenceDiagram
    participant User as 用户
    participant TUI as TUI
    participant UIProtocol as UI 协议
    participant Core as ChatEngine / Managers
    participant Storage as StorageBackend
    participant Memory as LangChain Memory
    participant LLM as LLM 或 Mock

    User->>TUI: 输入消息
    TUI->>UIProtocol: async 事件
    UIProtocol->>Core: submit_message()
    Core->>Storage: 立即保存 human message
    Core->>Memory: 从存储加载/追加会话历史
    Core->>LLM: astream()
    LLM-->>Core: token chunks
    Core-->>TUI: async token stream
    Core->>Storage: 保存完整 ai message 与 token 统计
    Core->>Storage: 更新会话标题/更新时间
```

## 8. 异步调用链

核心调用链必须保持异步：

1. `prompt_toolkit` 使用异步输入能力读取用户输入。
2. TUI 将输入封装为异步 UI 事件。
3. 业务层通过异步 manager 完成用户、会话和预设操作。
4. 存储层所有接口定义为 `async def`，SQLite 使用 `aiosqlite`，MySQL 使用 `aiomysql`。
5. 文件导出、配置读取、日志写入采用异步适配，避免在聊天主路径中阻塞。
6. LLM 通过 LangChain `astream` 返回异步 token 流。
7. TUI 对 token 流进行实时渲染，同时业务层在结束后统一保存 AI 消息和 token 统计。

## 9. LangChain Memory 设计策略

A1 的验收重点是“必须体现 LangChain Memory 机制”。设计策略如下：

- 不允许用普通 Python list 拼接历史消息后直接传给模型来冒充 memory。
- 使用 LangChain 的消息历史抽象作为核心边界，例如基于 `BaseChatMessageHistory` 的存储适配器，或与当前 LangChain 版本兼容的 `RunnableWithMessageHistory` 组合方式。
- `StorageChatMessageHistory` 从 `StorageBackend` 异步读取当前 session 的消息，并在用户消息/AI 消息保存后同步更新历史。
- Memory 与业务会话绑定：`session_id`、`user_id`、`model_name`、`preset_id` 一起决定当前上下文。
- 模型切换时只更换 LLM provider，不重置 Memory；这样 A5 可以保留上下文。
- mock 模式也走同一 Memory 入口，测试可以验证历史消息确实参与第二轮回答。

Step 5 已落地的实现为 `src/core/chat_engine.py` 中的 `SessionChatMessageHistory`：

- `SessionChatMessageHistory` 继承 LangChain 的 `BaseChatMessageHistory`，通过 `StorageBackend.list_messages(session_id)` 异步加载当前会话历史。
- 存储层 `human`、`ai`、`system` 消息分别转换为 LangChain `HumanMessage`、`AIMessage`、`SystemMessage`。
- `ChatEngine.build_messages()` 会把系统预设 prompt 放在消息序列前部，再追加 `SessionChatMessageHistory` 加载出的历史消息和当前用户输入。
- `MockChatModel` 与真实 `ChatOpenAI` 都消费同一套 LangChain message 序列，mock 模式不会绕过核心消息构造逻辑。
- `ChatEngine.switch_model()` 只更新当前模型名，不清空或重建存储历史；下一轮仍通过同一 `session_id` 加载历史消息。
- 测试 `tests/test_chat_engine.py` 覆盖 message history 构造、历史消息加载、系统 prompt 顺序、模型切换保留历史和 mock 流式输出。

## 10. 存储层设计

存储层采用可插拔后端：

- `StorageBackend`：异步抽象接口，覆盖用户、会话、消息、预设、配置、搜索、导出元数据。
- `SQLiteBackend`：默认后端，使用 `aiosqlite`，数据库路径来自 `config.yaml`，数据库文件位于 `data/sqlite/` 并被 gitignore。
- `MySQLBackend`：企业部署后端，使用 `aiomysql`，密码必须来自 `.env`，不得硬编码。
- `FileBackend`：教学和轻量调试后端，所有文件 IO 通过异步适配执行。
- `StorageFactory`：读取配置后创建后端实例，业务层只依赖接口。

关键实体：

| 实体 | 说明 |
|---|---|
| User | 用户唯一身份、默认模型和默认预设。 |
| Session | 会话标题、模型、预设、token 累计和时间戳。 |
| Message | 单条 human/ai/system 消息及 token 元数据。 |
| Preset | 系统内置和用户私有预设。 |
| UserConfig | 用户级偏好键值。 |
| ModelCompareRequest / ModelCompareResult | H2 多模型并行对比的数据结构，供真实服务与 TUI 共用。 |

## 11. TUI 与未来 WebUI 解耦方式

- 业务层不直接调用 `rich`、`prompt_toolkit` 或任何 Web 框架。
- `src/interface/ui_protocol.py` 定义统一 UI 协议，例如菜单动作、聊天输入、流式输出事件、确认弹窗、错误展示等。
- TUI 是该协议的第一个实现。
- WebUI 后期只需要实现同一协议或通过适配器把 HTTP/WebSocket 事件转换为业务层命令。
- H1 在 Step 8 仅保留接口、DTO 和空实现边界，不引入 Web 服务器。

## 12. H1-H5 预留策略

| ID | 预留策略 |
|---|---|
| H1 | 在 UI 协议层定义统一接口，TUI 先实现，WebUI 目录只保留模块边界。 |
| H2 | 定义 `ModelCompareRequest`、`ModelCompareResult`、`ModelCompareCandidateResult`；实现并行对比服务、TUI 入口和异步 fake-client 测试。 |
| H3 | 定义 `AttachmentInput`、`ParsedAttachment`、`MultimodalInput` 等 DTO，不实现真实上传解析。 |
| H4 | 定义 `AudioInput`、`SpeechToTextResult`、`TextToSpeechRequest` 等 DTO，不实现音频处理。 |
| H5 | 定义 `ToolDefinition`、`ToolCallRequest`、`ToolCallResult` 和 Agent 扩展协议，不接入真实外部工具。 |

## 13. 安全策略

- 不硬编码 API Key、数据库密码、真实 token。
- `.env` 必须加入 gitignore；提交 `.env.example`。
- `data/`、`logs/`、SQLite 数据库文件必须加入 gitignore。
- mock 模式是默认测试路径，测试不得依赖真实 API Key。
- MySQL 密码只从环境变量读取。
- 结构化日志不得记录完整 API Key、数据库密码或用户敏感 token。
- 导出文件路径必须限制在当前用户的 `data/users/{username}/exports/` 下，避免路径穿越。

## 14. 测试策略

- 使用 `pytest` 和 `pytest-asyncio`。
- 测试默认启用 mock LLM，不调用真实 API。
- A1 测试必须证明 LangChain Memory 参与多轮上下文。
- A2 测试验证 `astream` 异步 token 流。
- A3 测试覆盖异步用户输入适配、异步存储和异步 LLM 调用边界。
- C6 测试模拟 LLM 异常，确认 human message 已保存。
- B4 测试用户隔离。
- G1 测试超时和重试策略。
- H2 测试使用 fake/mock 客户端验证多个候选模型并发聚合、usage 统计与单模型失败隔离，不触发真实 API。
- 使用 ruff 做 lint 和格式检查。

## 15. Git 与记录策略

- 每个阶段独立 commit 和 tag。
- Step 00 commit message：`docs: analyze requirements and define architecture plan`。
- Step 00 tag：`step00-planning`。
- 每个阶段写入：
  - `project_records/prompts/`：阶段 Prompt 原文。
  - `project_records/session_logs/`：阶段 Session log。
  - `project_records/git_history/`：Git 状态、commit hash、tag 和 log。
  - `project_records/review_reports/`：审查报告。
  - `project_records/command_outputs/`：关键命令输出。
- 每个阶段完成后停止，等待人工确认，不自动进入下一阶段。

## 16. 3W1H 教学说明

| 框架 | 说明 |
|---|---|
| What | 本阶段定义 langchain-chat 的需求边界、分层架构、模块职责、数据流、异步链路、Memory 策略和后期接口预留。 |
| Why | 先做架构和追踪矩阵，可以避免后续实现时遗漏 A1-H5、异步边界、安全边界和教学记录要求。 |
| Who | 面向学习 LangChain、异步 Python、分层架构和 TUI 应用开发的学习者，也服务于后续工程实现者。 |
| How | 通过文档、矩阵、阶段计划、Session log、Git commit/tag 形成可回退、可审计、可教学的实施路径。 |

## 17. Step 9 Current Implementation Review

This section records the current implementation state after Step 9 review. The
earlier sections preserve the original architecture plan; this addendum is the
acceptance-oriented view.

- The implemented UI is TUI only. WebUI remains H1 Interface Reserved through
  `src/interface/ui_protocol.py` and `src/ui/web/__init__.py`; no Web framework
  is introduced.
- The core layer contains business logic and does not depend on TUI modules.
- The storage layer depends on Pydantic models and storage abstractions, not on
  TUI.
- The TUI layer receives managers and `ChatEngine` by injection and does not
  directly operate SQLite, MySQL, or file backend classes.
- LangChain memory is represented by `SessionChatMessageHistory`, which extends
  `BaseChatMessageHistory` and converts stored messages into LangChain message
  objects.
- User messages are persisted before LLM calls; AI messages are persisted after
  streaming finishes. This supports the C6 no-lost-user-message requirement.
- `ConfigManager` is the unified config entry for `.env`, `config.yaml`, and
  `config/logging.yaml`. `ChatEngineConfig` consumes already-loaded config and
  environment variables, but no longer calls `load_dotenv()` directly.
- `StructuredLogger` writes JSON Lines and redacts sensitive fields such as API
  keys and database passwords.
- H2 multi-model comparison uses `asyncio.gather`, `ModelManager` and the shared
  `ModelClientFactory`. Real calls require an explicit TUI action; automated
  tests inject fake/mock clients.
- H3 multimodal, H4 audio, and H5 tool-calling are reserved boundaries. H5 has a
  basic safe metadata registry only and does not execute tools.

### Step 9 Review Outcome

- Smoke, ruff, and pytest are required before Step 9 completion.
- Security review checks focus on secrets, ignored runtime artifacts, SQL
  parameterization, deletion confirmation, user isolation, logging redaction,
  default mock behavior, and safe ToolRegistry boundaries.
- Anti-hallucination review checks that README and traceability statuses do not
  claim full WebUI, multimodal, speech, or real tool-calling implementations;
  H2 is documented as an explicit real comparison flow with fake/mock tests.
# Debug Round 03 model and session state contracts

`ModelManager` owns the safe model catalog. Built-in definitions come from application configuration and are read-only; custom definitions are stored atomically as UTF-8 JSON. Only an API-key environment-variable name is stored. Per-user model defaults use `UserConfig` storage.

Session model and preset switches are business operations on `SessionManager`. `StorageBackend.update_session_preset()` is implemented consistently by SQLite, MySQL, and File backends, so reloading a session preserves the selected preset (including an explicit no-preset value).

## 18. REQ-001 多环境配置边界

`APP_ENV` 只能由进程环境选择，严格接受 `dev`、`test`、`prod`，缺失时为
`dev`。加载优先级为：代码安全默认值 < `config.yaml` <
`config.{APP_ENV}.yaml` < `.env.{APP_ENV}` < 进程环境变量。YAML 使用结构化深度
合并，最终完整配置树仍由 Pydantic 校验。

通用 `.env` 不参与默认加载。`ConfigManager` 只向 `ModelManager` 传递当前环境的
dotenv 路径和模板路径，避免 TUI 模型配置写入其他环境。异常只报告字段或环境，
不输出秘密值。dev 与 test 使用不同 SQLite 路径；prod 强制使用 MySQL，并在主流程
连接前校验 host、port、user、password、database 均已配置。

### 第二次验收运行边界

`scripts.verify_multi_environment` 作为模块运行，使用
`requirement_change_round02_` 专用标识。每个环境执行预设、两轮 Memory 对话、
模型切换、搜索、重命名和导出；prod 通过独立 aiomysql 连接逐表确认五类实体写入，
验证显式事务回滚，并在 finally 中按本次精确用户 ID 级联清理。未完成的环境也按
本次 run_id 定位用户清理，防止验收断言失败留下运行数据。
