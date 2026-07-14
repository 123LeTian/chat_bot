# 第二轮真实 MySQL 集成专项复验 Prompt

现在对 `langchain-chat`
项目执行真实 MySQL 集成专项复验。真实 LLM 已验证通过，人工 TUI 已由用户完成，本轮不重复调用真实 LLM，只验证 MySQL，并判断 v1.1 是否可升级为生产集成通过。

## 验收依据

- `docs/需求说明文档.md`
- `project_records/review_reports/acceptance_round02_report.md`
- `project_records/review_reports/acceptance_round02_external_integration_report.md`
- 第二轮 tag：`acceptance-round02-v1`

## 授权与安全边界

用户授权连接隔离 MySQL 测试实例，并在其中执行建表、CRUD、事务、回滚、级联删除和清理。

1. 检查并配置
   `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASSWORD`、`MYSQL_DATABASE`、`RUN_MYSQL_TESTS=true`。
2. 不得打印或记录 `.env`、密码、连接字符串或其他密钥原文。
3. `.env` 只能更新上述 MySQL 键，不得覆盖 LLM 或其他配置，不得提交。
4. 只有确认数据库为隔离测试库时才允许写入；否则标记“阻塞”并停止。
5. 测试数据统一使用 `acceptance_mysql_` 前缀，不得修改其他数据。
6. 不得连接生产数据库，不得使用来源不明的数据库。
7. 不修改产品源码、测试、配置模板、README、需求文档或需求矩阵。
8. 不还原、覆盖、格式化、暂存或提交用户已有改动。
9. 禁止 `git add .` 和 `git add -A`。
10. 测试失败只记录证据，不在本轮修复代码。

## Git 与环境基线

执行并记录：

```text
git status --short --branch
git branch --show-current
git rev-parse HEAD
git tag --list
git diff -- src/core/model_manager.py
git diff -- tests/test_model_manager.py
git diff --stat -- uv.lock
git check-ignore .env
git ls-files .env
```

预计用户基线改动为
`src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`。只报告 MySQL 配置键是否已配置，不显示值。

## 准备隔离 MySQL

优先使用用户已有的隔离测试库。必须确认配置完整、`RUN_MYSQL_TESTS=true`、数据库名称明确属于测试环境。

如果没有现成环境但 Docker 可用，允许创建专用容器
`langchain-chat-acceptance-mysql`，使用空闲本地端口、专用数据库
`langchain_chat_acceptance`、专用用户和随机测试密码。不得停止、删除或修改其他容器。等待健康检查通过后再测试。

如果无法确认隔离环境，停止并标记“阻塞”。

## 静态检查

检查
`src/storage/mysql_backend.py`、`src/storage/base.py`、`src/storage/factory.py`、`tests/test_storage.py`
和配置加载逻辑，确认 MySQL 后端完整实现
`StorageBackend`，使用参数化 SQL，具备初始化、事务、提交、回滚和关闭逻辑，且不存在硬编码凭据。

## 真实 MySQL 专项验证

先执行：

```text
uv run pytest -q tests/test_storage.py -k mysql
```

如果现有测试覆盖不足，可以执行不写入仓库的一次性验证脚本，但不得修改测试文件。必须逐项验证：

- 连接认证、初始化和建表。
- 用户创建、查询、列表和用户名唯一约束。
- 系统预设及用户预设 CRUD。
- 会话、消息和用户配置 CRUD。
- 消息搜索和用户数据隔离。
- 会话重命名、模型持久化及 Token 累计。
- 删除会话级联删除消息。
- 删除用户级联删除会话、消息、私有预设和用户配置。
- 失败事务能够回滚，不留下部分数据。
- SQL 异常受控传播，不被静默吞掉。
- `close()` 释放连接池，关闭后无活动连接。
- MySQL 与 SQLite/File 的核心存储契约语义一致。

连接成功不能单独判定为通过。

## 数据清理

所有临时数据必须在 `finally` 中清理。清理后查询确认不存在 `acceptance_mysql_`
前缀残留，不得删除其他数据。清理失败必须如实标为 P1/P2。

如果使用专用 Docker，可在验证后停止并删除本轮容器和卷；若保留供复验，必须记录原因和状态。

## 回归验证

执行并记录退出码、通过、失败、跳过和警告：

```text
uv run python -m src.main --smoke
uv run pytest -q tests/test_config_logging.py
uv run ruff check .
uv run pytest -q
git diff --check
git status --ignored
git status --short --branch
```

确认真实 MySQL 测试不再因 `RUN_MYSQL_TESTS`
跳过，全量测试零失败，没有新增非预期跳过，`.env`
和运行数据未进入 Git，用户基线改动保持原样。

## 判定规则

- `通过`：真实连接、CRUD、隔离、级联、事务、关闭和清理全部成功。
- `部分通过`：连接成功，但关键能力或证据不足。
- `失败`：认证、行为、隔离、事务、关闭或清理明确失败。
- `阻塞`：没有可确认的隔离环境，或 Docker、网络等条件不足。

只有真实 LLM、真实 MySQL、本地回归全部通过，测试数据完全清理且无敏感信息泄露，才能将 v1.1 生产集成结论升级为通过。

## 必须保存的中文记录

```text
project_records/prompts/acceptance_round02_mysql_integration_recheck_prompt.md
project_records/session_logs/acceptance_round02_mysql_integration_recheck_log.md
project_records/command_outputs/acceptance_round02_mysql_integration_recheck_quality_output.md
project_records/review_reports/acceptance_round02_mysql_integration_recheck_report.md
project_records/git_history/acceptance_round02_mysql_integration_recheck_git_history.md
```

Prompt 文件必须保存本提示词完整原文。报告必须包含环境来源、MySQL 版本、配置键完整性、专项结果、CRUD/隔离/级联/事务/关闭状态、数据清理、回归结果、最终结论、残余风险和发布建议。

## Git 要求

主提交只逐个暂存前四份记录，执行 `git diff --cached --name-only` 和
`git diff --cached --check`，不得包含 `.env`、源码、测试、配置、运行数据或用户基线改动。

主提交：

```text
docs: record MySQL integration recheck
```

仅当真实 LLM、真实 MySQL 和本地回归全部通过时创建 annotated tag：

```text
acceptance-production-integration-v1
```

Tag message：

```text
Production LLM and MySQL integration verified
```

主提交和 tag 后创建并单独提交 Git history：

```text
docs: record MySQL integration recheck git history
```

不得移动已有 tag。

## 最终输出

输出隔离环境来源、真实 MySQL 结论、CRUD/隔离/级联/事务/关闭结果、数据清理状态、全部测试结果、真实 LLM 既有结论、v1.1 生产集成结论、记录文件、两个提交 hash、tag 及指向、最终 Git 状态和残余风险。

不得泄露数据库凭据，不得把连接成功等同于完整集成通过。
