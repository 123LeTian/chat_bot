# Step 01 Project Scaffold Prompt 原文

```text
当前 Step 0 已完成人工确认，现在继续执行 Step 1。



当前 Git 状态：



* 当前分支：master

* 工作区干净

* 已有 tag：step00-planning、step00-git-history-record

* 最近提交：



  * 5606c9e docs: record step00 git history metadata

  * c9e4520 docs: record step00 git history

  * b0aefac docs: analyze requirements and define architecture plan



重要执行要求：



1. 请不要重新 git init。

2. 请不要修改 Step 0 已完成的 docs 和 project_records，除非 Step 1 明确要求更新 requirements_traceability_matrix。

3. 请不要进入 Step 2。

4. 请不要新建嵌套的 langchain-chat/ 文件夹。

5. 当前仓库根目录就是 langchain-chat 项目根目录，请直接在当前目录下创建 config/、src/、tests/、scripts/ 等目录。

6. 请继续严格遵守 Step 0 中定义的流程：保存 Prompt 原文、写 Session log、写 command output、更新需求矩阵、执行 smoke/ruff/pytest、git commit、git tag、写 Git history。

7. 完成后必须输出完成摘要、文件列表、测试结果、commit hash、tag、已知风险，并提示“请人工确认后再发送 Step 2 Prompt”。



下面开始执行 Step 1：Step 1：项目骨架、uv 环境、配置文件、gitignore

现在开始 Step 1：项目骨架、uv 环境、配置文件、gitignore。



请严格执行 Step 0 中定义的架构和自动化流程。



本阶段目标：

1. 创建完整项目目录结构。

2. 使用 uv 管理 Python 项目。

3. 创建 pyproject.toml、requirements.txt、.env.example、config.yaml、config/presets.yaml、config/logging.yaml、.gitignore。

4. 确保 project_records/ 继续记录本阶段 Prompt、Session log、Git history。

5. 不实现业务逻辑，只放占位 __init__.py 和必要配置。

6. src/main.py 必须支持 --smoke 参数，用于无阻塞启动检查。



必须创建或检查以下目录：



langchain-chat/

├── config/

├── data/sqlite/

├── src/core/

├── src/models/

├── src/storage/

├── src/interface/

├── src/ui/tui/

├── src/ui/web/

├── tests/

├── scripts/

├── docs/

└── project_records/



必须创建或更新以下文件：

- pyproject.toml

- requirements.txt

- .env.example

- config.yaml

- config/presets.yaml

- config/logging.yaml

- .gitignore

- src/__init__.py

- src/main.py

- 各模块 __init__.py

- README.md 初版

- tests/test_project_scaffold.py

- docs/requirements_traceability_matrix.md

- project_records/prompts/step01_project_scaffold_prompt.md

- project_records/session_logs/step01_session_log.md

- project_records/git_history/step01_git_history.md



依赖要求：

必须在 pyproject.toml 中声明：

- python >=3.10

- langchain==1.3.11

- langchain-core==1.4.8

- langchain-openai==1.3.2

- aiosqlite

- aiomysql

- rich

- prompt_toolkit

- pydantic

- pydantic-settings

- python-dotenv

- pyyaml

- pytest

- pytest-asyncio

- ruff



配置要求：

1. .env.example 必须包含：

   - API_BASE_URL=

   - API_KEY=

   - MODEL_NAME=

   - STORAGE_TYPE=sqlite

   - MYSQL_HOST=

   - MYSQL_PORT=3306

   - MYSQL_USER=

   - MYSQL_PASSWORD=

   - MYSQL_DATABASE=langchain_chat

   - MOCK_MODE=true



2. .gitignore 必须忽略：

   - .env

   - data/

   - logs/

   - *.db

   - .venv/

   - __pycache__/

   - .pytest_cache/

   - .ruff_cache/

   - dist/

   - build/

   但不能忽略：

   - .env.example

   - config/

   - docs/

   - project_records/



3. config.yaml 必须包含：

   - storage.type

   - sqlite.path

   - file_backend.path

   - mysql 配置占位

   - llm.default_model

   - llm.models 列表

   - llm.timeout_seconds

   - llm.max_retries

   - llm.mock_mode

   - tui 配置

   - export 配置



4. config/presets.yaml 必须包含系统内置预设：

   - 翻译助手

   - 代码专家

   - 创意写手

   - 英语老师

   - 通用助手



5. config/logging.yaml 必须定义 JSON 日志结构：

   - level

   - log_dir

   - app_log

   - error_log

   - format=json



src/main.py 要求：

1. 必须支持：

   - uv run python -m src.main --smoke

2. --smoke 只检查：

   - 配置文件存在；

   - 关键目录存在；

   - 不进入交互；

   - 不连接真实 API；

   - 不创建真实业务数据。

3. 后续 TUI 主入口可以继续扩展在该文件中。



质量要求：

- 所有配置文件必须有中文注释或说明。

- 不得提交真实 .env。

- README.md 必须说明 uv 安装、初始化、运行、测试方式。

- docs/requirements_traceability_matrix.md 中把 Step 1 覆盖项状态更新为 Implemented 或 Planned。



验证命令：

请执行：

- uv --version

- uv sync

- uv run python -m src.main --smoke

- uv run ruff check .

- uv run pytest -q



测试要求：

创建 tests/test_project_scaffold.py，至少验证：

- 核心目录存在

- 核心配置文件存在

- .env.example 存在

- .gitignore 包含 .env、data/、logs/

- src/main.py 可 import

- --smoke 不阻塞



记录要求：

1. 把本 Prompt 原文完整保存到 project_records/prompts/step01_project_scaffold_prompt.md。

2. 把本阶段过程、文件、命令输出摘要、失败与修复写入 project_records/session_logs/step01_session_log.md。

3. 把 ruff/pytest/smoke 输出摘要保存到 project_records/command_outputs/step01_quality_output.md。

4. git add .

5. git commit -m "chore: scaffold project structure and configuration"

6. git tag step01-scaffold

7. 把 commit hash、tag、git log 写入 project_records/git_history/step01_git_history.md。



限制：

- 不要实现业务逻辑。

- 不要安装无关依赖。

- 不要提交真实 .env。

- 不要让 --smoke 进入无限交互。

- 完成前必须逐条自检本 Prompt 中所有 bullet。



完成后输出：

- 完成摘要

- 文件列表

- 测试结果

- commit hash

- tag

- 已知风险

- “请人工确认后再发送 Step 2 Prompt”
```
