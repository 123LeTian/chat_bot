# LangChain Chat

一个基于 Python、LangChain 和异步数据存储构建的多用户聊天应用，同时提供现代化 Web 界面与终端 TUI。

项目支持多轮上下文、流式响应、会话管理、模型切换、Prompt 预设、历史搜索、Token 统计、Markdown 导出和多模型并行对比。开发环境默认使用本地 `mock-chat`，无需 API Key 即可运行。

## 功能概览

- 多用户创建、切换、删除与数据隔离
- 会话新建、加载、重命名、删除和自动保存
- 多轮对话与逐块流式输出
- 会话级模型和 Prompt 预设切换
- 自定义 OpenAI 兼容模型配置与连接测试
- 内置预设与个人预设 CRUD
- 历史消息搜索
- 单轮及会话累计 Token 统计
- 会话 Markdown 导出
- 多模型并行回答对比
- SQLite、MySQL 和 JSON 文件三种存储后端
- `dev`、`test`、`prod` 多环境隔离
- Web 与 TUI 双交互入口

## Web 界面

Web 端采用类似现代 AI Chat 产品的布局：左侧为会话和功能导航，右侧为聊天区域。模型与预设可直接在输入框内切换。

Web 端覆盖现有 TUI 的主要业务能力：

- 用户与会话管理
- 流式聊天
- 模型选择和配置
- Prompt 预设管理
- 历史消息搜索
- 使用统计
- Markdown 导出
- 多模型对比

## 环境要求

- Python 3.10 或更高版本
- 推荐使用 [uv](https://docs.astral.sh/uv/) 管理依赖
- 使用生产环境 MySQL 时，需要可访问的 MySQL 8.x 服务

## 快速开始

### 1. 安装依赖

```powershell
uv sync --frozen
```

如果本地配置的镜像不可用，可以临时指定官方 PyPI：

```powershell
$env:UV_INDEX_URL = "https://pypi.org/simple"
uv sync --frozen
```

### 2. 准备开发环境

```powershell
$env:APP_ENV = "dev"
Copy-Item .env.dev.example .env.dev
```

开发环境默认使用：

- 本地 SQLite：`data/dev/sqlite/app.db`
- 本地模型：`mock-chat`
- 无外部 API 调用

### 3. 初始化存储

```powershell
uv run python scripts/init_db.py
```

### 4. 启动 Web 界面

```powershell
uv run python -m src.main --web
```

访问：<http://127.0.0.1:8000>

自定义监听地址和端口：

```powershell
uv run python -m src.main --web --host 0.0.0.0 --port 8080
```

### 5. 启动 TUI

```powershell
uv run python -m src.main
```

首次运行时创建或选择用户，然后即可新建会话。

## 使用真实模型

应用支持 OpenAI 兼容接口。可以在 Web 端的“模型配置”页面添加模型，也可以通过环境配置管理。

模型配置需要：

- 显示名称
- 实际模型 ID
- OpenAI 兼容 API Base URL
- API Key
- 可选描述

API Key 会写入当前环境对应的 `.env` 文件，模型元数据不会保存密钥明文。

建议先执行“测试连接”，确认接口地址、鉴权和模型权限有效，再切换到该模型进行对话。

## 多环境配置

通过 `APP_ENV` 选择运行环境：

| 环境 | 覆盖配置 | 环境变量文件 | 默认用途 |
| --- | --- | --- | --- |
| `dev` | `config.dev.yaml` | `.env.dev` | 本地开发与演示 |
| `test` | `config.test.yaml` | `.env.test` | 自动化测试 |
| `prod` | `config.prod.yaml` | `.env.prod` | 生产部署 |

配置优先级由低到高：

```text
代码默认值
  < config.yaml
  < config.{APP_ENV}.yaml
  < .env.{APP_ENV}
  < 当前进程环境变量
```

常用环境变量：

| 变量 | 说明 |
| --- | --- |
| `APP_ENV` | 运行环境：`dev`、`test` 或 `prod` |
| `MOCK_MODE` | 是否使用本地 Mock 模型 |
| `API_BASE_URL` | OpenAI 兼容 API 地址 |
| `API_KEY` | API 密钥 |
| `MODEL_NAME` | 默认模型名称 |
| `STORAGE_TYPE` | `sqlite`、`mysql` 或 `file` |
| `MYSQL_HOST` | MySQL 主机 |
| `MYSQL_PORT` | MySQL 端口 |
| `MYSQL_USER` | MySQL 用户名 |
| `MYSQL_PASSWORD` | MySQL 密码 |
| `MYSQL_DATABASE` | MySQL 数据库名 |

不要把真实密钥提交到 Git。

## 测试与质量检查

运行完整测试：

```powershell
uv run pytest -q
```

运行项目质量门禁：

```powershell
uv run python scripts/quality_gate.py
```

仅检查项目结构与必要配置：

```powershell
uv run python -m src.main --smoke
```

当前测试基线：

```text
220 passed, 1 skipped
```

## 项目结构

```text
project1/
├─ config/                 # 内置预设与日志配置
├─ docs/                   # 需求、架构和追踪文档
├─ scripts/                # 初始化与质量检查脚本
├─ src/
│  ├─ core/                # 聊天、用户、会话、模型和预设业务逻辑
│  ├─ interface/           # UI、模型对比及扩展协议
│  ├─ models/              # Pydantic 数据模型
│  ├─ storage/             # SQLite、MySQL 和文件存储实现
│  └─ ui/
│     ├─ tui/              # 终端交互界面
│     └─ web/              # FastAPI Web API 与浏览器界面
├─ tests/                  # 单元测试与集成测试
├─ config.yaml             # 公共基础配置
├─ config.dev.yaml         # 开发环境配置
├─ config.test.yaml        # 测试环境配置
├─ config.prod.yaml        # 生产环境配置
└─ pyproject.toml          # 依赖与工具配置
```

## 架构

```text
Web UI / TUI
      │
      ▼
异步 UI 与 API 适配层
      │
      ▼
ChatEngine / UserManager / SessionManager
PresetManager / ModelManager / ModelCompareService
      │
      ▼
StorageBackend
      │
      ├─ SQLite
      ├─ MySQL
      └─ JSON 文件
```

Web 与 TUI 复用同一套核心管理器和存储抽象，因此两种界面的会话、用户、模型和预设数据保持一致。

## 安全说明

- 开发环境默认使用 `mock-chat`，避免意外产生外部调用费用。
- API Key 通过环境变量或未纳入版本控制的 `.env.{APP_ENV}` 文件管理。
- 日志会对常见敏感字段进行脱敏。
- 用户只能访问属于自己的会话、消息和个人预设。
- 删除用户、会话和预设等危险操作需要显式确认。

## 进一步文档

- [架构设计](docs/architecture.md)
- [实现计划](docs/implementation_plan.md)
- [需求追踪矩阵](docs/requirements_traceability_matrix.md)
- [未来扩展](docs/future_extensions.md)
