# Step 03 Session Log

## 本阶段目标

Step
3 目标是实现 SQLite、File、MySQL 三类存储后端与初始化脚本，并补充存储层测试。不进入 Step
4，不实现用户管理器、会话管理器、预设管理器、ChatEngine 或 TUI。

## 状态恢复检查

- 已读取并理解：
  - `docs/architecture.md`
  - `docs/implementation_plan.md`
  - `docs/requirements_traceability_matrix.md`
  - `project_records/session_logs/step00_session_log.md`
  - `project_records/session_logs/step01_session_log.md`
  - `project_records/session_logs/step02_session_log.md`
  - `project_records/git_history/step02_matrix_fix_history.md`
- 初次检查发现根目录下存在空的嵌套目录
  `langchain-chat/`，与“不存在嵌套 langchain-chat/ 目录”的要求冲突。
- 按人工确认，仅删除空目录 `C:\Users\liuzihao\Desktop\project1\langchain-chat`。
- 删除后重新检查：
  - 当前分支为 `master`。
  - 工作区干净。
  - Step 0、Step 1、Step 2 已完成。
  - 已存在 tag：`step00-planning`、`step00-git-history-record`、`step01-scaffold`、`step02-models-storage-contract`、`step02-matrix-status-fix`。
  - 当前仓库根目录为项目根目录。
  - 不存在嵌套 `langchain-chat/` 目录。
  - `.env`、`data/`、`logs/`、数据库文件未被 Git 跟踪。

## 完成内容

- 保存本阶段 Prompt 到 `project_records/prompts/step03_storage_backends_prompt.md`。
- 新增 `src/storage/sqlite_backend.py`：
  - 使用 `aiosqlite`。
  - 实现 `StorageBackend` 全部异步接口。
  - 自动创建 `users`、`sessions`、`messages`、`presets`、`user_configs` 五张表。
  - 启用外键，删除用户级联删除会话、消息、预设、配置，删除会话级联删除消息。
  - `username` 唯一。
  - `list_sessions`、`search_messages`、`list_presets` 按用户隔离。
  - SQL 全部使用参数化占位符。
- 新增 `src/storage/file_backend.py`：
  - 使用 JSON 文件存储。
  - 路径从 `config.yaml` 的 `storage.file_backend.path` 读取，默认
    `data/file_backend/store.json`。
  - 文件读写通过 `asyncio.to_thread` 包裹。
  - 实现用户隔离、预设列表、消息搜索、token 累计、级联删除。
- 新增 `src/storage/mysql_backend.py`：
  - 使用 `aiomysql`。
  - 构造和 import 阶段不连接真实数据库。
  - `initialize()` 创建连接池并执行 MySQL 建表 SQL。
  - 实现 `StorageBackend` 全部方法。
  - 所有 SQL 使用 `%s` 参数化。
  - 密码从 `.env` 或 config 解析，未提供时初始化阶段清晰报错。
  - 真实集成测试默认跳过，仅 `RUN_MYSQL_TESTS=true` 时连接真实 MySQL。
- 更新 `src/storage/factory.py`：
  - 根据 `storage.type` 返回 `SQLiteBackend`、`FileBackend` 或 `MySQLBackend`。
- 更新 `src/storage/__init__.py`：
  - 导出三个后端实现。
- 新增 `scripts/init_db.py`：
  - 读取 `.env` 和 `config.yaml`。
  - 根据当前 `storage.type` 初始化对应后端。
  - 成功输出中文提示。
  - 失败时输出清晰错误并重新抛出异常。
  - 不检查真实 LLM API Key，`MOCK_MODE=true` 不会被 API Key 阻塞。
- 新增 `tests/test_storage.py`：
  - 覆盖 SQLite
    initialize、创建用户、用户名唯一校验、系统预设和用户预设、创建会话、添加消息、`list_messages`、用户隔离搜索、重命名、token 累计、删除会话级联、删除用户级联。
  - 覆盖 FileBackend 基础 create/list/add/search。
  - 覆盖 StorageFactory 创建三种后端。
  - 覆盖 MySQLBackend 可 import、可构造、方法完整、构造阶段不连接数据库。
- 更新 `tests/test_storage_contract.py`：
  - 将 Step 2 的工厂占位测试更新为 Step 3 的实际创建测试。
- 更新 `docs/requirements_traceability_matrix.md`：
  - 标注 Step 3 已完成的存储层能力为 `Storage Tested` 或 `Storage Init Tested`。
  - 保持业务层、ChatEngine、TUI 等后续能力不标记为完整验证。
- 保存质量命令输出到 `project_records/command_outputs/step03_quality_output.md`。

## 命令输出摘要

| 命令                                | 结果                         | 说明                                                                         |
| ----------------------------------- | ---------------------------- | ---------------------------------------------------------------------------- |
| `uv run python scripts/init_db.py`  | 首次失败，修复后通过         | 首次因脚本路径执行时找不到 `src` 包；加入项目根路径并设置 UTF-8 输出后通过。 |
| `uv run python -m src.main --smoke` | 通过                         | 输出 `Smoke check passed: project scaffold is ready.`                        |
| `uv run ruff check .`               | 首次发现格式问题，修复后通过 | 最终输出 `All checks passed!`                                                |
| `uv run pytest -q`                  | 通过                         | `23 passed, 1 skipped`；跳过项为默认禁用的真实 MySQL 集成测试。              |

## 失败与修复

1. 默认 uv 镜像 TLS 失败：
   - 原因：uv 访问 `https://pypi.tuna.tsinghua.edu.cn/simple/` 时 TLS 握手失败。
   - 修复：执行质量命令时设置 `$env:UV_DEFAULT_INDEX='https://pypi.org/simple'`。

2. `scripts/init_db.py` 首次失败：
   - 原因：按要求使用 `uv run python scripts/init_db.py` 运行时，Python 将 `scripts/`
     作为脚本目录，未自动把项目根加入 import path。
   - 修复：脚本启动时将项目根目录加入 `sys.path`。
   - 结果：初始化 SQLite 成功。

3. 中文输出首次捕获乱码：
   - 原因：Windows PowerShell 捕获编码与 Python 输出编码不一致。
   - 修复：在 `scripts/init_db.py` 中显式设置 stdout/stderr UTF-8。
   - 结果：中文提示正常输出。

4. ruff 格式问题：
   - 原因：新增文件存在 import 排序、行宽和测试未用变量问题。
   - 修复：调整 import 顺序、拆分长行、重命名未用变量。
   - 结果：ruff 通过。

## 未实现内容

- 未进入 Step 4。
- 未实现 UserManager、SessionManager、PresetManager。
- 未实现 ChatEngine、LangChain Memory、astream 或真实 LLM 调用。
- 未实现 TUI。
- 未连接真实 MySQL；默认测试只验证 MySQLBackend
  import、构造、接口完整性和不在 import/构造阶段连接。
- 未提交 `.env`、`data/`、`logs/` 或数据库文件。

## 3W1H 说明

| 框架 | 说明                                                                                                                                                      |
| ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| What | 本阶段实现 SQLite、File、MySQL 三类异步存储后端、StorageFactory 和初始化脚本。                                                                            |
| Why  | 存储层是后续用户、会话、预设、搜索和 ChatEngine 的持久化基础，必须先保证异步、隔离、级联和初始化可靠。                                                    |
| Who  | 面向后续业务层实现者、测试编写者和学习异步存储抽象的读者。                                                                                                |
| How  | 使用 `aiosqlite`、`aiomysql` 和 `asyncio.to_thread` 分别实现数据库与文件后端，通过 pytest 覆盖默认 SQLite、教学 FileBackend 和默认跳过的 MySQL 集成边界。 |
