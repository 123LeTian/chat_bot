# Step 03 Storage Backends Prompt

当前因为 API 额度切换，我正在用新的 API/上下文继续项目。请你先不要直接写代码，先从本地仓库读取已有记录，恢复上下文并校验状态。

请先执行以下检查：

1. 读取并理解：

   - docs/architecture.md
   - docs/implementation_plan.md
   - docs/requirements_traceability_matrix.md
   - project_records/session_logs/step00_session_log.md
   - project_records/session_logs/step01_session_log.md
   - project_records/session_logs/step02_session_log.md
   - project_records/git_history/step02_matrix_fix_history.md

2. 执行并检查：

   - git status
   - git log --oneline --decorate --graph --all
   - git tag

3. 确认以下状态：

   - 当前分支是 master。
   - 工作区干净。
   - Step 0、Step 1、Step 2 已完成。
   - 已存在 tag：step00-planning、step00-git-history-record、step01-scaffold、step02-models-storage-contract、step02-matrix-status-fix。
   - 当前仓库根目录就是 langchain-chat 项目根目录。
   - 不存在嵌套 langchain-chat/ 目录。
   - 未跟踪 .env、data/、logs/、数据库文件。

4. 如果上述状态确认无误，请不要停留在汇报检查结果，直接继续执行下面的 Step 3。

5. 如果发现状态不一致，请停止，不要写代码，先输出差异和需要人工确认的问题。

6. 不要重新 git init。

7. 不要重做 Step 0、Step 1、Step 2。

8. 不要进入 Step 4。

9. 如果 Step 3 主提交后又出现 step03_git_history.md 需要补充提交的情况，可以像 Step 0 /
   Step 1 / Step 2 一样追加一个纯记录提交，但必须说明原因，并保持工作区干净。

现在开始 Step 3：SQLite、File、MySQL 存储后端与初始化脚本。

本阶段目标：

1. 实现 SQLiteBackend 作为默认可用后端。
2. 实现 FileBackend 作为 JSON 文件后端。
3. 实现 MySQLBackend 的完整方法逻辑与建表 SQL，但真实 MySQL 测试默认跳过。
4. 实现 StorageFactory。
5. 实现 scripts/init_db.py。
6. 补充存储层测试。
7. 更新需求追踪矩阵、Prompt 历史、Session log、Git history。

必须实现文件：

- src/storage/sqlite_backend.py
- src/storage/file_backend.py
- src/storage/mysql_backend.py
- src/storage/factory.py
- scripts/init_db.py
- tests/test_storage.py

SQLite 要求：

1. 使用 aiosqlite。
2. 全部方法 async。
3. 数据库路径从 config.yaml 读取，默认 data/sqlite/app.db。
4. initialize 自动建表。
5. 必须实现 users、sessions、messages、presets、user_configs 五张表。
6. 必须设置外键关系。
7. 删除用户时级联删除该用户所有会话、消息、预设、配置。
8. 删除会话时级联删除消息。
9. username 必须唯一。
10. 搜索消息按当前 user_id 隔离，不能跨用户搜索。
11. list_sessions 只能列出当前用户的会话。
12. list_presets 必须返回系统内置 + 当前用户自定义预设。
13. 所有 SQL 必须参数化，禁止字符串拼接。

FileBackend 要求：

1. 使用 JSON 文件存储。
2. 路径从 config.yaml 读取或使用 data/file_backend/。
3. 必须保持用户隔离。
4. 主要用于教学和测试，不要求高并发。
5. 必须实现 StorageBackend 全部接口。
6. 文件 IO 必须使用 asyncio.to_thread 或异步封装，不能直接在 async 主路径中大量阻塞。
7. 行为必须尽量与 SQLiteBackend 保持一致。

MySQLBackend 强制要求：

1. 使用 aiomysql。
2. 必须实现 StorageBackend 的全部方法，不能只写方法签名或空壳。
3. initialize 必须包含 MySQL 建表 SQL。
4. 必须实现连接池初始化和关闭。
5. 所有 SQL 必须参数化。
6. 与 SQLiteBackend 行为保持一致，包括用户创建、用户唯一性、用户隔离、预设管理、会话管理、消息保存、搜索、token 统计、删除级联。
7. MySQL 密码必须从 .env 或 config 读取，禁止硬编码。
8. 默认测试不连接真实 MySQL。
9. MySQL 集成测试仅在 RUN_MYSQL_TESTS=true 时启用。
10. 默认测试至少验证 MySQLBackend 可 import、可构造、方法完整、不会在 import 阶段连接数据库。

init_db.py 要求：

1. 可通过 uv run python scripts/init_db.py 执行。
2. 根据 config.yaml 初始化当前 storage.type 对应后端。
3. 成功后输出中文提示。
4. 失败时输出清晰错误，不吞异常。
5. MOCK_MODE=true 时不需要 API Key。

测试要求：

tests/test_storage.py 至少覆盖：

- SQLite initialize
- 创建用户
- 用户名唯一校验
- 创建系统预设和用户预设
- 创建会话
- 添加消息
- list_messages
- search_messages 当前用户隔离
- rename_session
- update_session_tokens
- delete_session 级联删除消息
- delete_user 级联删除数据
- FileBackend 基础 create/list/add/search
- StorageFactory 根据 sqlite/file/mysql 返回正确后端
- MySQLBackend 默认可 import 和构造，但不连接真实数据库

质量要求：

- 所有数据库操作必须参数化，禁止 SQL 注入。
- 异步方法必须 await。
- 错误处理要清晰，不要裸 except。
- 代码有必要中文注释。
- ruff 和 pytest 必须通过。

记录要求：

1. 保存本 Prompt 到 project_records/prompts/step03_storage_backends_prompt.md。
2. 写 project_records/session_logs/step03_session_log.md。
3. 写 project_records/command_outputs/step03_quality_output.md。
4. 更新 docs/requirements_traceability_matrix.md。
5. 执行：

   - uv run python scripts/init_db.py
   - uv run python -m src.main --smoke
   - uv run ruff check .
   - uv run pytest -q

6. git add .
7. git commit -m "feat: implement async storage backends"
8. git tag step03-storage-backends
9. 写 project_records/git_history/step03_git_history.md。

限制：

- 不要把 MySQLBackend 做成空壳。
- 不要默认要求本地必须有 MySQL。
- 不要硬编码数据库密码。
- 不要提交 data/ 中的运行数据。
- 不要提交 .env、data、logs、数据库文件。
- 不要新建嵌套 langchain-chat/ 文件夹。
- 不要进入 Step 4。
- 完成前必须逐条自检本 Prompt 中所有 bullet。

完成后输出：

- 状态恢复检查结果
- 完成摘要
- 修改/新增文件列表
- 测试结果
- commit hash
- tag
- 是否有 Git history 记录补充提交
- 当前 git status
- 已知风险
- “请人工确认后再发送 Step 4 Prompt”

## 追加确认

用户确认允许删除空的嵌套目录：

`C:\Users\liuzihao\Desktop\project1\langchain-chat`

要求只删除这个空目录，不删除仓库根目录，不删除任何已跟踪文件，不修改 Step 0 / Step 1 /
Step 2 的内容。删除后重新执行：

```bash
git status --short --branch
git ls-files
git tag
```

确认无误后继续 Step 3，不要再次询问。
