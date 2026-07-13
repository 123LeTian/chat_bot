# 分阶段实施计划

每一步都必须独立完成、运行检查、写中文 3W1H 教学说明、保存项目记录、执行 git commit 和 git tag，然后等待人工确认，不自动进入下一步。

## Step 1：项目骨架、uv 环境、配置文件、gitignore

- 创建 Python 项目骨架和目录结构。
- 使用 uv 管理 Python 3.10+ 环境和依赖声明。
- 创建 `pyproject.toml`、`.env.example`、`config.yaml`、`config/logging.yaml`、`config/presets.yaml`。
- 创建 `.gitignore`，必须忽略 `.env`、`data/`、`logs/`、SQLite 数据库文件。
- 不写业务逻辑。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step01-skeleton`。

## Step 2：Pydantic 数据模型与存储接口

- 定义 User、Session、Message、Preset、UserConfig、TokenUsage、LLM 配置等 Pydantic 模型。
- 定义 H1-H5 预留数据结构的基础形态。
- 定义 `StorageBackend` 异步抽象接口。
- 编写模型和接口层测试。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step02-models-storage-interface`。

## Step 3：SQLite/File/MySQL 存储后端与 init_db

- 实现 `SQLiteBackend`、`FileBackend`、`MySQLBackend`。
- 实现 `StorageFactory`。
- 编写 `scripts/init_db.py`。
- 使用 `aiosqlite` 和 `aiomysql`，所有读写接口保持异步。
- 测试 SQLite 和 File 后端；MySQL 使用 mock 或可跳过的集成测试策略。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step03-storage-backends`。

## Step 4：用户管理、预设管理、会话管理

- 实现用户创建、切换、删除、隔离。
- 实现系统内置预设加载和用户自定义预设管理。
- 实现会话创建、加载、列表、重命名、删除、标题生成。
- C6 先实现用户消息立即保存策略。
- 编写 manager 层测试。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step04-managers`。

## Step 5：ChatEngine、LangChain Memory、astream、mock、token、超时重试、模型切换

- 实现 `ChatEngine`。
- 集成 LangChain Memory/MessageHistory 机制。
- 使用 LangChain `astream` 输出异步 token 流。
- 实现 mock LLM，保证无 API Key 可运行测试。
- 实现 token 用量统计。
- 实现超时、重试和会话内模型切换。
- 测试 A1/A2/A3/A5/C6/G1/E2。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step05-chat-engine`。

## Step 6：TUI 菜单与聊天界面，prompt_toolkit 异步输入

- 使用 `prompt_toolkit` 实现异步用户输入。
- 使用 `rich` 实现菜单、表格、Markdown 和流式 token 渲染。
- 实现用户、会话、预设、聊天主界面。
- WebUI 不实现，只保持接口边界。
- 编写 TUI 关键交互测试或可测试适配层。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step06-tui`。

## Step 7：搜索、导出、统计、结构化日志、配置管理

- 实现对话搜索。
- 实现 Markdown 导出到 `data/users/{username}/exports/`。
- 完善 token 统计展示。
- 实现 JSON 结构化日志。
- 完善 `.env`、`config.yaml`、`config/logging.yaml` 配置加载。
- 编写搜索、导出、日志、配置测试。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step07-ops-features`。

## Step 8：H1-H5 预留接口，多模型对比 stub

- H1：预留统一 UI 协议和 WebUI 适配边界。
- H2：实现多模型并行对比接口、数据结构、mock/stub 服务和测试；默认不调用真实多模型 API。
- H3：预留图文上传 DTO 和接口。
- H4：预留语音输入/输出 DTO 和接口。
- H5：预留 Tool Calling / Agent 扩展 DTO 和接口。
- 更新需求追踪矩阵状态：H1/H3/H4/H5 为 Interface Reserved；H2 至少为 Stub Tested。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step08-future-interfaces`。

## Step 9：集成测试、代码审查、安全审查、文档完善

- 运行 pytest、pytest-asyncio、ruff。
- 做代码审查和安全审查，重点检查密钥、日志敏感信息、路径穿越、用户隔离、异常持久化。
- 补充 README、架构文档、使用说明和教学说明。
- 更新 review_reports。
- 输出 3W1H 教学说明。
- commit/tag 建议：`step09-review-docs`。

## Step 10：Gitee 提交准备

- 检查 git status、git log、tag 列表。
- 准备 Gitee 远程仓库提交说明。
- 确认 `.env`、`data/`、`logs/`、SQLite 数据库文件未进入 Git。
- 确认 project_records 完整。
- 输出最终交付说明和 3W1H 总结。
- commit/tag 建议：`step10-gitee-ready`。

## 第一次需求变更与扩展：REQ-001 多环境配置隔离

- [x] 严格实现 `APP_ENV=dev|test|prod`，缺失时默认 dev，非法值立即失败。
- [x] 实现基础 YAML 与环境 YAML 深度合并，以及环境 dotenv 和进程变量优先级。
- [x] 提供三套无秘密 YAML 与 dotenv 模板，隔离 dev/test SQLite 数据路径。
- [x] 自动化验证配置、秘密选择、优先级、非法环境及 dev/test 数据写入隔离。
- [x] 使用隔离非生产 MySQL 完成 prod 核心流程、三环境交叉隔离和清理验收。

REQ-001 已通过三环境业务流程、MySQL 事务、交叉隔离和零残留验收。
