# Step 00 Session Log

## 本阶段目标

本阶段目标是基于 `C:/Users/liuzihao/Desktop/需求说明文档.md`
完成需求分析和架构设计，不编写业务代码，不安装依赖。产出包括：

- 项目记录目录。
- Prompt 原文记录。
- 架构设计文档。
- 需求追踪矩阵。
- 分阶段实施计划。
- Git commit、tag 和 Git history 记录。

## 阅读到的关键需求

- 项目名称为 `langchain-chat`，定位为教学型 LangChain 多轮会话系统。
- 必须使用 Python
  3.10+、uv、asyncio、langchain、langchain-core、langchain-openai、aiosqlite、aiomysql、rich、prompt_toolkit、pydantic、pydantic-settings、python-dotenv、pyyaml、pytest、pytest-asyncio、ruff。
- 必须采用分层架构：业务层、数据模型层、存储层、接口定义层、UI 实现层。
- 必须全链路异步，用户输入也属于异步链路。
- A1 必须基于 LangChain Memory 机制，不能只拼接 list。
- C6 要求异常退出不丢失用户消息，因此用户消息需要在 LLM 调用前先持久化。
- 当前只实现 TUI，WebUI 只预留接口。
- H1-H5 必须预留接口和数据结构。
- H2 在基础功能完成后必须实现接口、数据结构、mock/stub 对比服务和测试，默认不调用真实多模型 API。
- 不允许硬编码 API Key、数据库密码、真实 token。
- `.env`、`data/`、`logs/`、SQLite 数据库文件后续必须 gitignore。
- 必须有 mock 模式，保证无真实 API Key 也能运行测试。
- 每一步必须 commit +
  tag，每一步必须有中文 3W1H 教学说明，并等待人工确认后再进入下一步。

## 架构决策

- 业务层只依赖抽象接口和数据模型，不依赖 TUI 或未来 WebUI。
- UI 通过 `src/interface/ui_protocol.py` 与业务层通信，未来 WebUI 复用同一协议。
- 存储层采用 `StorageBackend` 抽象接口和 `StorageFactory`
  工厂模式，支持 SQLite、MySQL、File 三类后端。
- LangChain
  Memory 使用 LangChain 消息历史/Memory 抽象绑定到存储层，不使用普通 list 作为最终方案。
- C6 采用“human message 先落库，ai message 完成后落库”的策略，避免异常退出丢失用户消息。
- mock LLM 与真实 LLM 走同一 ChatEngine 入口，确保测试覆盖真实调用链形状。
- H2 单独规划 mock/stub 对比服务和测试，避免默认触发真实多模型 API。

## 未实现内容

本阶段未实现任何业务代码，包括：

- uv 环境和依赖安装。
- `.gitignore`、`.env.example`、`config.yaml` 等项目骨架文件。
- Pydantic 模型。
- 存储后端。
- 用户、会话、预设管理器。
- ChatEngine、LangChain Memory、astream。
- TUI。
- 搜索、导出、统计、日志。
- H1-H5 的具体接口文件和 H2 stub。
- pytest 测试代码。

这些内容将从 Step 1 开始分阶段实现。

## 下一阶段计划

下一阶段是 Step 1：项目骨架、uv 环境、配置文件、gitignore。

Step 1 应完成：

- 创建源码、测试、配置、脚本、文档目录骨架。
- 创建 `pyproject.toml` 并声明严格技术栈依赖。
- 创建 `.env.example`，不创建真实 `.env`。
- 创建 `config.yaml`、`config/logging.yaml`、`config/presets.yaml`。
- 创建 `.gitignore`，忽略 `.env`、`data/`、`logs/`、SQLite 数据库文件。
- 写 Step 1 的 3W1H 教学说明、Session log、Git history。
- commit + tag，然后等待人工确认。

## 3W1H 说明

| 框架 | 说明                                                                                           |
| ---- | ---------------------------------------------------------------------------------------------- |
| What | 本阶段完成需求分析、架构设计、需求追踪和实施计划。                                             |
| Why  | 先明确架构边界和验收矩阵，可以避免后续编码时遗漏异步、Memory、安全、mock、H2 stub 等关键要求。 |
| Who  | 面向项目学习者、实现者和后续审查者。                                                           |
| How  | 通过文档、矩阵、Session log、Prompt 记录和 Git 标记建立可回退、可审计的教学流程。              |
