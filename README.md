# langchain-chatbot

`langchain-chatbot` 是一个基于 LangChain 的异步多轮会话系统，也是一个用于展示 Python
分层架构、异步编程、配置管理、数据持久化、自动化测试与 Git 工程实践的教学项目。

项目以终端交互界面（TUI）为主要运行与教学验收入口，支持多用户、会话管理、流式对话、模型切换、预设 Prompt、历史搜索、Markdown 导出、Token 统计、多模型并行对比，以及 SQLite、MySQL、文件系统三种可插拔存储后端。在此基础上，项目补充提供复用同一业务层和数据层的 WebUI；多模态、语音和工具调用仍仅预留统一接口。

## 交付概览

| 项目项 | 当前状态 |
| --- | --- |
| 项目版本 | `0.1.0` |
| Python 要求 | Python 3.10+ |
| 默认运行方式 | TUI，开发环境使用本地 `mock-chat` |
| 核心需求 | A1-G3 已实现，H2 已实现 |
| 扩展边界 | H1 已在协议预留基础上补充 WebUI；H3/H4/H5 保持接口预留 |
| 存储后端 | SQLite、MySQL、JSON 文件系统 |
| 环境隔离 | `dev`、`test`、`prod` 三环境独立配置与数据源 |
| 自动化验收 | `220 passed, 1 skipped` |
| 静态检查 | Ruff 通过 |
| 启动检查 | Smoke check 通过 |
| Git 过程记录 | 保留完整提交、阶段标签和教学过程记录，数量以 Git 实时结果为准 |

老师可以优先阅读以下内容：

1. 本 README 的“需求覆盖与完成边界”和“教师验收建议”章节。
2. [需求说明文档](docs/需求说明文档.md)与[需求追踪矩阵](docs/requirements_traceability_matrix.md)。
3. [架构设计](docs/architecture.md)与源码中的分层实现。
4. `project_records/` 中的阶段记录、质量输出、审查报告和 Git 历史证据。

> Git 历史通过 Gitee 仓库提交和验收；ZIP 只提供可运行工程，不包含 `.git/` 和重复的 Git 历史快照。真实环境文件、运行数据、日志和虚拟环境也不属于提交内容。

## 项目特点

- 全链路异步：LLM 调用、流式响应、数据库操作和主要业务流程均使用 `asyncio`。
- 多轮上下文：基于 LangChain 消息模型构建历史上下文，同一会话中可连续交流。
- 多用户隔离：用户、会话、消息、个人预设和用户配置按用户隔离。
- 多模型管理：支持 OpenAI 兼容接口、运行时切换模型、连接测试和用户默认模型。
- 三环境配置：通过 `APP_ENV=dev|test|prod` 切换独立的配置、密钥和数据源。
- 可插拔存储：统一存储协议下提供 SQLite、MySQL 和 JSON 文件后端。
- 安全默认值：首次运行默认使用本地 `mock-chat`，无需 API Key，也不会产生外部调用费用。
- 可追溯交付：需求、架构、实现计划、验收报告和阶段记录均保存在项目文档中。

## 功能说明

| 模块 | 已实现能力 |
| --- | --- |
| 对话 | 多轮上下文、逐块流式输出、超时重试、会话内模型切换、会话内预设切换、生成中断 |
| 用户 | 创建、切换、删除、用户名唯一校验、用户数据隔离 |
| 会话 | 新建、加载、列表、重命名、删除、自动保存、首条消息自动生成标题 |
| 预设 Prompt | 内置预设、个人预设新增/查看/编辑/删除、默认预设设置 |
| 模型 | 模型列表、自定义模型元数据、用户默认模型、连接测试、独立密钥变量 |
| 搜索与统计 | 当前用户历史消息搜索、本轮和会话累计 Token 统计 |
| 导出 | 单个、多个或全部会话导出为 Markdown |
| 多模型对比 | 至少选择两个模型并行请求，分别展示回答、耗时、Token 和错误 |
| 基础设施 | 多环境配置、结构化 JSON 日志、敏感字段脱敏、三种存储后端 |

## 需求覆盖与完成边界

项目以 [需求说明文档](docs/需求说明文档.md) 为实现依据。下表给出适合快速验收的需求总览；逐项实现文件、测试文件和验证说明见
[需求追踪矩阵](docs/requirements_traceability_matrix.md)。

| 需求组 | 要求摘要 | 实现状态 | 主要验证位置 |
| --- | --- | --- | --- |
| A1-A5 | 多轮上下文、流式输出、全链路异步、兼容模型配置、会话内模型切换 | 已实现 | `test_chat_engine.py`、`test_integration_flow.py` |
| B1-B4 | 用户创建、切换、删除及数据隔离 | 已实现 | `test_user_manager.py`、`test_storage.py` |
| C1-C7 | 会话创建、加载、列表、重命名、删除、自动保存、自动标题 | 已实现 | `test_session_manager.py`、`test_tui_logic.py` |
| D1-D4 | 内置预设、个人预设 CRUD、选择预设、TUI 管理 | 已实现 | `test_preset_manager.py`、`test_tui_logic.py` |
| E1-E2 | 历史消息搜索与 Token 统计 | 已实现 | `test_session_manager.py`、`test_chat_engine.py` |
| F1-F2 | Markdown 导出及用户隔离的导出目录 | 已实现 | `test_session_manager.py`、`test_integration_flow.py` |
| G1-G3 | 超时重试、结构化日志、分层配置管理 | 已实现 | `test_chat_engine.py`、`test_config_logging.py` |
| H1 | WebUI 统一接口 | 已实现补充 Web 界面，并保留统一协议边界 | `src/ui/web/`、`test_future_interfaces.py` |
| H2 | 多模型并行对比 | 已实现 | `test_model_compare.py`、`test_tui_logic.py` |
| H3-H5 | 多模态、语音、Tool Calling | 按要求预留接口 | `test_future_interfaces.py` |
| REQ-001 | dev/test/prod 配置、密钥和数据源隔离 | 已实现并完成专项验收 | `verify_multi_environment.py`、配置与集成测试 |

这里的“接口预留”不是功能遗漏。原始需求明确规定 H1/H3/H4/H5 当前阶段只需要定义稳定协议和数据结构；本次在 H1 协议边界之上额外补充了 Web 页面，但它不改变项目以 TUI 为主体的原始验收范围。OCR、语音服务和 Agent 执行链仍不属于当前实现；H2 多模型并行对比是本阶段需要完成的扩展功能，已经接入 TUI。

需求扩展状态：

| 编号 | 功能 | 状态 |
| --- | --- | --- |
| H1 | WebUI | 已定义 `UIProtocol`，并补充实现 FastAPI Web 页面 |
| H2 | 多模型并行对比 | 已实现 |
| H3 | 图文上传 | 已定义多模态 DTO 与协议，未实现解析能力 |
| H4 | 语音输入/输出 | 已定义音频协议，未接入语音服务 |
| H5 | Tool Calling | 已提供安全的工具元数据注册边界，未提供默认工具执行链 |

## 技术栈

| 类型 | 技术 |
| --- | --- |
| 语言与运行时 | Python 3.10+、asyncio |
| LLM 框架 | LangChain、langchain-core、langchain-openai |
| 终端界面 | Rich、prompt_toolkit |
| 补充 Web 界面 | FastAPI、Uvicorn、HTML、CSS、JavaScript |
| 数据模型与配置 | Pydantic、pydantic-settings、PyYAML、python-dotenv |
| 数据库 | aiosqlite、aiomysql |
| 工程工具 | uv、pytest、pytest-asyncio、Ruff |

项目的主体仍为 TUI 教学实现；WebUI 是复用现有核心服务的补充入口。项目不包含 OCR、语音识别或大型 Agent 框架，这些能力仅保留扩展边界。

## 架构设计

```text
TUI（主要入口） / WebUI（补充入口）
        |
        v
UI protocol and application routing
        |
        v
Core services
ChatEngine / UserManager / SessionManager / PresetManager / ModelManager
        |
        v
StorageBackend abstraction
SQLiteBackend / MySQLBackend / FileBackend
        |
        v
SQLite / MySQL / JSON files
```

一次普通对话的主要调用流程如下：

```text
用户输入
  -> TUIApplication 接收异步输入
  -> SessionManager 先持久化用户消息
  -> ChatEngine 读取完整历史并构造 LangChain 消息
  -> 模型通过 astream 流式返回内容
  -> TUI 实时渲染回复
  -> SessionManager 保存 AI 消息和 Token 统计
  -> StructuredLogger 记录脱敏后的关键事件
```

“先保存用户消息，再调用模型”是会话可靠性的关键设计。即使模型超时、调用失败或程序在生成过程中退出，用户刚提交的内容仍然保存在当前会话中。

各层职责如下：

- `src/ui/`：终端页面、输入处理、菜单路由和交互状态。
- `src/core/`：对话、用户、会话、预设、模型、配置和日志等业务逻辑。
- `src/models/`：Pydantic 实体、请求对象、统计对象和传输对象。
- `src/storage/`：统一存储接口、工厂和具体后端实现。
- `src/interface/`：WebUI、多模态、语音、工具调用和模型对比等协议边界。

核心数据实体：

| 实体 | 作用 | 主要关系 |
| --- | --- | --- |
| `User` | 用户身份和创建时间 | 一个用户拥有多个会话、个人预设和用户配置 |
| `Session` | 会话标题、模型、预设和累计 Token | 属于一个用户，包含多条消息 |
| `Message` | human/ai/system 消息及 Token 元数据 | 属于一个会话 |
| `Preset` | 系统 Prompt 预设 | 内置预设全局共享，个人预设按用户隔离 |
| `UserConfig` | 默认模型、默认预设等用户偏好 | 按用户和配置键持久化 |
| `ModelDefinition` | 模型地址、模型名和密钥变量名 | 只保存非敏感元数据，不保存密钥明文 |

详细设计见 [架构文档](docs/architecture.md)。

## 目录结构

```text
project1/
├── .github/workflows/quality.yml    # GitHub 镜像持续集成
├── config/                         # 内置预设与日志配置
├── data/                           # 运行数据，Git 忽略
├── docs/                           # 需求、架构、计划和追踪文档
├── logs/                           # JSONL 运行日志，Git 忽略
├── project_records/                # 教学过程与交付审计记录
│   ├── command_outputs/            # Smoke、Ruff、pytest 等质量检查输出
│   ├── finding_problems/           # 各轮人工测试发现的问题原始记录
│   ├── git_history/                # 阶段 commit、tag、状态和差异摘要
│   ├── prompts/                    # 各开发、调试和验收阶段的任务说明
│   ├── review_reports/             # 代码、安全、需求和最终验收报告
│   └── session_logs/               # 各阶段实施过程、决策、问题与复验记录
├── scripts/
│   ├── init_db.py                  # 初始化当前环境的存储后端
│   ├── mysql_quality_gate.py        # Docker MySQL 隔离集成测试
│   ├── quality_gate.py              # 跨平台统一质量门禁
│   └── verify_multi_environment.py # dev/test/prod 隔离验收工具
├── src/
│   ├── core/                       # 核心业务层
│   ├── interface/                  # 扩展协议层
│   ├── models/                     # 数据模型层
│   ├── storage/                    # 存储抽象与后端实现
│   ├── ui/tui/                     # TUI 实现
│   ├── ui/web/                     # 补充 WebUI、API 与静态页面
│   └── main.py                     # 程序入口
├── tests/                          # 单元测试与集成测试
├── .env.example                    # 通用环境变量说明
├── .env.dev.example                # 开发环境模板
├── .env.test.example               # 测试环境模板
├── .env.prod.example               # 生产环境模板
├── config.yaml                     # 安全的公共基础配置
├── config.dev.yaml                 # 开发环境覆盖配置
├── config.test.yaml                # 测试环境覆盖配置
├── config.prod.yaml                # 生产环境覆盖配置
├── compose.mysql.yml               # 一次性 MySQL 8.4 测试环境
├── pyproject.toml                  # 项目与工具配置
├── requirements.txt                # 从 uv.lock 导出的 pip 运行依赖
└── uv.lock                         # uv 锁定依赖
```

## 快速开始

### 1. 环境要求

- Python 3.10 或更高版本
- 推荐使用 uv 管理虚拟环境和依赖
- Windows PowerShell、Linux 或 macOS 终端
- 使用生产环境时需要可访问的 MySQL 数据库

安装 uv 后检查版本：

```bash
uv --version
```

### 2. 安装依赖

在项目根目录执行：

```bash
uv sync --frozen
```

当前 `uv.lock` 使用官方 PyPI。国内网络需要镜像时只覆盖本次安装索引，不重新生成锁文件：

```powershell
$env:UV_INDEX_URL = 'https://pypi.tuna.tsinghua.edu.cn/simple'
uv sync --frozen
```

镜像不可用时将 `UV_INDEX_URL` 改回 `https://pypi.org/simple`。`--frozen` 会阻止安装过程修改锁文件，避免产生只有索引地址不同的无意义差异。

`pyproject.toml` 和 `uv.lock` 是依赖的唯一维护入口。`requirements.txt` 仅用于不支持 uv
的环境，并由锁文件生成，不手工维护：

```bash
uv export --frozen --no-dev --no-hashes --no-header --no-annotate --output-file requirements.txt
```

传统 pip 只安装应用运行依赖，不包含测试和质量工具：

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

### 3. 创建开发环境配置

PowerShell：

```powershell
$env:APP_ENV = 'dev'
Copy-Item .env.dev.example .env.dev
```

Linux/macOS：

```bash
export APP_ENV=dev
cp .env.dev.example .env.dev
```

开发环境默认使用 `mock-chat` 和 `data/dev/sqlite/app.db`，无需填写 API Key。

### 4. 初始化存储

```bash
uv run python scripts/init_db.py
```

SQLite 和文件后端会自动创建所需目录或数据结构；MySQL 模式会初始化业务表。

### 5. 启动应用

```bash
uv run python -m src.main
```

首次启动时输入用户名即可创建用户，随后可以从主菜单新建会话。

只检查项目骨架和必要配置、不进入 TUI：

```bash
uv run python -m src.main --smoke
```

### 6. 可选：启动补充 WebUI

TUI 仍是本项目的默认入口。需要在浏览器中使用相同的用户、会话、模型、预设、搜索、统计、导出和多模型对比功能时，可以启动补充 WebUI：

```bash
uv run python -m src.main --web
```

浏览器访问：<http://127.0.0.1:8000>

如需修改监听地址或端口：

```bash
uv run python -m src.main --web --host 0.0.0.0 --port 8080
```

WebUI 通过 FastAPI 适配层复用现有核心管理器和存储后端，不改变 TUI 的业务流程，也不取代后续章节中的 TUI 使用与验收说明。

## 环境与配置

`APP_ENV` 只允许以下三个值：

| 环境 | 覆盖配置 | 环境变量文件 | 默认存储 | 用途 |
| --- | --- | --- | --- | --- |
| `dev` | `config.dev.yaml` | `.env.dev` | 独立 SQLite | 本地开发和演示 |
| `test` | `config.test.yaml` | `.env.test` | 独立 SQLite | 自动化测试和隔离验收 |
| `prod` | `config.prod.yaml` | `.env.prod` | MySQL | 生产式部署 |

未设置 `APP_ENV` 时默认为 `dev`。配置优先级从低到高为：

```text
代码安全默认值
  < config.yaml
  < config.{APP_ENV}.yaml
  < .env.{APP_ENV}
  < 当前进程环境变量
```

常用环境变量：

| 变量 | 说明 |
| --- | --- |
| `APP_ENV` | 选择 `dev`、`test` 或 `prod` |
| `MOCK_MODE` | `true` 使用本地 Mock；`false` 允许真实模型调用 |
| `API_BASE_URL` | OpenAI 兼容 API 地址 |
| `API_KEY` | 兼容入口使用的 API Key |
| `MODEL_NAME` | 覆盖启动默认模型 |
| `STORAGE_TYPE` | 覆盖存储类型：`sqlite`、`mysql`、`file` |
| `MYSQL_HOST` | MySQL 主机 |
| `MYSQL_PORT` | MySQL 端口 |
| `MYSQL_USER` | MySQL 用户名 |
| `MYSQL_PASSWORD` | MySQL 密码 |
| `MYSQL_DATABASE` | MySQL 数据库名 |

不要把真实密钥或数据库密码写入 YAML，也不要提交 `.env.dev`、`.env.test`、`.env.prod` 等真实配置文件。

## 使用真实模型

项目支持 OpenAI 兼容接口。建议先在开发环境中验证：

1. 将 `.env.dev.example` 复制为 `.env.dev`。
2. 启动应用，进入主菜单的“模型管理”。
3. 新增模型并填写显示名称、OpenAI 兼容 API 地址、API Key 和实际模型名称。
4. 执行连接测试，确认鉴权、模型权限和服务地址有效。
5. 将其设为默认模型，或在新建聊天时选择该模型。

模型管理会为每个自定义模型生成独立的密钥环境变量名，并把密钥安全写入当前环境的
`.env.{APP_ENV}`。模型目录只保存变量名和非敏感元数据，不保存 API Key 明文。

`API_BASE_URL`、`API_KEY` 和 `MODEL_NAME` 是兼容入口变量，不会自动创建模型目录项，
也不会把对应模型标记为“系统内置”。系统内置模型来自 `config.yaml` 中明确声明的
内置配置；用户新增的真实模型会显示在自定义模型列表中。

真实模型调用和多模型对比可能产生费用。

## TUI 使用说明

主菜单提供以下入口：

```text
1  新建聊天
2  历史会话
3  搜索消息
4  模型管理
5  会话预设管理
6  导出会话
7  用户管理
8  多模型对比
q  退出程序
```

聊天界面支持命令：

| 命令 | 功能 |
| --- | --- |
| `/menu` | 返回主菜单 |
| `/new` | 新建聊天 |
| `/history` | 打开历史会话 |
| `/rename` | 重命名当前会话 |
| `/delete` | 二次确认后删除当前会话 |
| `/export` | 导出当前会话 |
| `/stats` | 查看当前会话 Token 统计 |
| `/model` | 切换当前会话模型，保留历史上下文 |
| `/preset` | 切换当前会话预设，保留历史上下文 |
| `/clear` | 清空终端显示，不删除会话数据 |
| `/help` | 显示命令帮助 |
| `/quit` 或 `/q` | 退出应用 |

交互与渲染能力：

- 输入时按 `Enter` 发送，按 `Alt+Enter` 换行；模型生成期间可按 `Ctrl+C` 中断当前回复。
- AI 回复使用 Rich Markdown 渲染，支持标题、列表、引用、表格、行内代码和 fenced code block 代码块显示。
- 流式生成时会先显示等待状态，再逐步刷新回复内容；完成后会保留完整回复和本轮 Token 统计。
- 重新打开历史会话时会回放用户消息和 AI 消息，AI 消息同样按 Markdown 渲染，方便查看代码块和结构化回答。
- `/clear` 只清空当前终端显示，不删除会话、消息、Token 统计或导出数据。

## 存储后端

### SQLite

默认选项，适合开发、教学和单机运行：

```yaml
storage:
  type: sqlite
  sqlite:
    path: data/dev/sqlite/app.db
```

### File

将实体保存为 JSON 文件，适合观察数据结构和简单调试：

```yaml
storage:
  type: file
  file_backend:
    path: data/file_backend
```

### MySQL

适合共享部署。`prod` 环境强制要求 MySQL，并校验全部连接参数：

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=langchain_chat
MYSQL_PASSWORD=replace-with-password
MYSQL_DATABASE=langchain_chat
```

切换存储后端不会自动迁移原有数据。部署前应自行完成备份、迁移、权限最小化和连接可用性检查。

## 数据、导出与日志

- SQLite 数据：`data/{environment}/sqlite/`
- 文件后端数据：`data/file_backend/`
- 会话导出：`data/users/{username}/exports/`
- 应用日志：`logs/app.jsonl`
- 错误日志：`logs/error.jsonl`

会话导出文件包含标题、模型、预设、时间和完整消息内容。结构化日志采用 JSON Lines 格式，并对常见敏感字段进行脱敏。

`data/`、`logs/`、数据库文件和真实 `.env` 文件已由 `.gitignore` 排除，不应加入版本库。

## 教师验收建议

### 最短验收路线

下面的路线不需要真实 API Key，也不会产生外部模型费用：

```powershell
# 1. 在项目根目录安装锁定依赖
uv sync --frozen

# 2. 创建开发环境文件
$env:APP_ENV = 'dev'
Copy-Item .env.dev.example .env.dev

# 3. 检查项目结构并运行自动化验收
uv run python scripts/quality_gate.py

# 4. 初始化默认 SQLite 并启动 TUI
uv run python scripts/init_db.py
uv run python -m src.main
```

如果 `.env.dev` 已存在，不需要重复复制。默认 `MOCK_MODE=true`，因此可直接体验完整业务流程。

### 建议人工演示流程

1. 创建一个用户，验证用户名唯一性和用户切换。
2. 新建会话并选择“代码专家”或其他内置预设。
3. 连续发送两条消息，观察流式输出、上下文连续性和 Token 显示。
4. 使用 `/rename` 修改标题，再使用 `/model` 或 `/preset` 切换当前会话配置。
5. 返回主菜单，加载历史会话并继续对话，证明消息已经持久化。
6. 搜索刚才发送的关键词，确认搜索范围受当前用户限制。
7. 导出会话，检查 `data/users/{username}/exports/` 中的 Markdown 文件。
8. 创建第二个用户，确认看不到第一个用户的会话和个人预设。
9. 在配置至少两个可用模型后进入“多模型对比”，验证并行结果和单模型错误隔离。

### 验收结果说明

| 检查项 | 当前结果 | 证明内容 |
| --- | --- | --- |
| `python -m src.main --smoke` | 通过 | 必要目录和配置文件完整，入口可无阻塞启动 |
| `ruff check .` | 通过 | 代码满足当前项目的静态检查规则 |
| `pytest -q` | `219 passed, 1 skipped` | 核心业务、存储、配置、TUI 逻辑和扩展协议回归通过 |
| Mypy | 通过 | 数据模型、扩展协议、存储契约、日志和质量脚本通过渐进式严格类型检查 |
| 分支覆盖率 | `67.76%` | 全部 `src/` 参与统计，最低门槛为 `65%` |
| pip-audit | 通过 | 当前锁定环境未发现已知依赖漏洞 |
| 跳过项 | 1 项 MySQL 实库测试 | 默认环境不应连接外部数据库，需显式提供隔离 MySQL 后启用 |

自动化测试覆盖以下风险较高的行为：

- 多轮历史是否完整进入 LangChain 消息上下文。
- 用户消息是否在模型调用前落库，失败时是否仍能保留。
- 用户、会话、预设、模型默认值和导出目录是否正确隔离。
- SQLite、MySQL、文件后端是否遵守同一异步存储契约。
- 模型切换是否同时保持运行时状态和持久化状态一致。
- `.env`、YAML、进程环境变量的覆盖优先级和三环境隔离。
- 日志、错误信息和模型配置是否避免泄露密钥。
- TUI 菜单、分页、确认流程、命令解析和流式生命周期是否稳定。
- 多模型并行对比是否聚合结果，并隔离单个模型的失败。

## 测试与质量检查

默认测试使用 Mock 或 Fake 模型，不会请求真实 LLM API：

```powershell
$env:APP_ENV = 'test'
$env:MOCK_MODE = 'true'
uv run pytest -q
```

完整的提交前检查：

```bash
uv run python scripts/quality_gate.py
```

该命令依次执行 Smoke、Ruff、渐进式 Mypy、带覆盖率门槛的 pytest 和 pip-audit，任一项失败都会返回非零状态。

安装 Docker Desktop 或 Docker Engine 后，可以一条命令启动一次性 MySQL 8.4、执行真实存储契约 CRUD 测试并清理容器和卷：

```bash
uv run python scripts/mysql_quality_gate.py
```

`compose.mysql.yml` 中只包含隔离测试凭据，不能用于生产部署。

### 持续集成

GitHub 镜像通过 `.github/workflows/quality.yml` 自动执行统一质量门禁和 MySQL 8.4 集成测试。
Gitee 社区仓库本身没有提交 YAML 后自动启用的通用流水线机制；Gitee 企业版或高校版需要在“流水线”界面创建阶段和任务，构建命令填写：

```bash
uv sync --frozen
uv run python scripts/quality_gate.py
```

如流水线执行器提供 Docker 服务，再增加 `uv run python scripts/mysql_quality_gate.py`。这样本地、GitHub 和 Gitee 使用同一仓库脚本，不维护三套检查逻辑。

三环境验收工具会实际检查 dev/test/prod 的配置和数据源隔离，其中 prod 需要隔离的 MySQL：

```bash
uv run python -m scripts.verify_multi_environment
```

该脚本仅清理本次验收创建的专用标识数据。不要将它直接指向包含真实业务数据的生产库。

截至 2026-07-14，当前默认测试基线为 `219 passed, 1 skipped`，全仓分支覆盖率为 `67.76%`；Smoke、Ruff、渐进式 Mypy 和 pip-audit 均通过。相关历史结果保存在 `project_records/` 中，便于审计。

## 安全说明

- 项目默认启用 Mock 模式，关闭 Mock 前应确认调用地址、密钥、模型权限和费用。
- API Key 与数据库密码只允许放在未提交的环境文件或进程环境变量中。
- 当前跟踪文件和 Git 对象历史扫描未发现真实 API Key 或数据库密码；外部测试凭据必须使用隔离账号并在测试后失效。
- 删除用户、会话和预设均有确认流程；删除后无法从应用内恢复。
- MySQL 应使用最小权限专用账号，不建议使用 `root`。
- 日志和会话导出可能包含用户输入，分享或归档前应检查隐私信息。
- 多模型对比会同时调用所有已选模型，并可能产生多笔请求费用。

## 常见问题

### 启动时报缺少配置文件

确认从项目根目录运行，并保留 `config.yaml`、`config.{env}.yaml`、`config/logging.yaml` 和对应的 `.env.{env}.example`。

### `MOCK_MODE=false` 时启动失败

真实调用模式必须提供 API Key。检查当前选择的 `.env.{APP_ENV}`，以及进程环境变量是否覆盖了文件值。

### prod 环境启动失败

prod 强制使用 MySQL。确认 `.env.prod` 中的 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASSWORD`、`MYSQL_DATABASE` 均有效，并已创建目标数据库。

### 切换环境后看不到原来的用户或会话

这是预期行为。dev、test、prod 使用独立数据源，以防止开发和测试数据污染生产数据。

### 为什么没有 Web 页面、图片或语音功能

当前交付范围只实现 TUI 和 H2 多模型对比。H1、H3、H4、H5 仅提供稳定接口，为后续扩展保留边界。

## 项目文档

- [需求说明文档](docs/需求说明文档.md)
- [需求变更与扩展登记](docs/需求变更与扩展登记.md)
- [架构设计](docs/architecture.md)
- [实现计划](docs/implementation_plan.md)
- [需求追踪矩阵](docs/requirements_traceability_matrix.md)
- [未来扩展说明](docs/future_extensions.md)
- [3W1H 教学记录规范](docs/teaching_3w1h_recording_standard.md)

`project_records/` 保存各开发阶段的提示词、会话日志、命令输出、审查报告和 Git 历史记录，用于教学复盘和交付审计。

## Git 历史与过程追踪

本项目按照“规划、脚手架、数据模型、存储、业务层、对话引擎、TUI、扩展接口、验收整改”的顺序逐步实现。为避免文档中的数字随提交继续增长而失效，实际提交数和标签数以 `git log`、`git tag` 的实时结果为准。主要阶段标签包括：

```text
step00-planning
step01-scaffold
step02-models-storage-contract
step03-storage-backends
step04-core-managers
step05-chat-engine
step06-tui
step07-search-export-logging
step08-future-interfaces
step09-final-review
requirement-change-round01-multi-env-v1
acceptance-round01-v1 ... acceptance-round03-v1
final-requirement-remediation-v1
model-compare-progress-v1
```

老师可以使用以下命令检查开发过程和任意阶段：

```bash
git status --short --branch
git log --oneline --decorate --graph --all
git tag --list
git show step05-chat-engine
git diff step04-core-managers..step05-chat-engine
```

每个阶段的辅助证据位于：

| 目录 | 内容 |
| --- | --- |
| `project_records/prompts/` | 阶段目标和任务约束 |
| `project_records/session_logs/` | 阅读、实现、问题和验证过程 |
| `project_records/command_outputs/` | 测试、Lint 和验收命令输出 |
| `project_records/review_reports/` | 代码、安全和最终验收报告 |
| `project_records/git_history/` | 阶段 commit、tag 和差异摘要 |
| `project_records/finding_problems/` | 人工测试中发现的问题记录 |

## 提交与打包检查

最终交付分为 Gitee 仓库地址和工程 ZIP 两部分。commit、tag 和阶段演进以 Gitee 仓库为准；ZIP 用于离线安装与运行，明确不包含 `.git/` 和 `project_records/git_history/`。

提交前执行：

```bash
git status --short --branch
git status --ignored
git diff --check
git log --oneline --decorate --graph --all
git tag
uv sync --frozen
uv run python scripts/quality_gate.py
```

从已经提交的 `HEAD` 生成 ZIP，避免混入未跟踪文件或旧版本内容：

```bash
git archive --format=zip --prefix=project1_teacher_submission/ -o ../project01.zip HEAD -- . ':(exclude)project_records/git_history'
```

最终压缩包应保留源码、测试、配置模板、文档以及除 `git_history/` 外的过程资料，并排除：

```text
.git/
project_records/git_history/
.env.dev
.env.test
.env.prod
.venv/
data/
logs/
.pytest_cache/
.ruff_cache/
所有 __pycache__/
.agents/
```

其中 `.env.example`、`.env.dev.example`、`.env.test.example`、`.env.prod.example` 是不含真实密钥的配置模板，必须保留。推荐使用上面的 `git archive` 命令，它只打包已提交文件，并按规则排除 Git 历史快照。

建议最终确认：

- Git 工作区干净，最终修改已形成 commit 和 tag。
- Gitee 地址能查看完整 commit 和 tag；压缩包中不存在 `.git/` 和 `project_records/git_history/`。
- 压缩包中不存在真实 API Key、数据库密码、个人对话、数据库和日志。
- 在一个新目录解压后，能够执行 `uv sync --frozen` 和统一质量门禁。
- README 中记录的测试数量与最终执行结果一致。
