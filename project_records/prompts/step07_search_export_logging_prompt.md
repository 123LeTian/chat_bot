# Step 07 Prompt - Search, Export, Stats, Config, Structured Logging

## User Request

继续已开始的 Step 7，不重新开始项目，不重新 git init，不重做 Step 0-Step 6。

先从当前本地仓库恢复上下文，读取架构、实施计划、需求追踪矩阵、Step 6 session log 和 Step
6 model switch fix git history，并执行：

- `git status --short --branch`
- `git diff --stat`
- `git log --oneline --decorate --graph --all`
- `git tag`

确认：

- Step 0-Step 6 已完成。
- 当前正在执行 Step 7。
- 不存在嵌套 `langchain-chat` 目录。
- 不提交 `.env`。
- 不读取或打印 `.env` 完整内容。
- 不提交 `data/`、`logs/`、数据库文件。

Step 7 目标：

- 完成 `ConfigManager` 独立配置管理。
- 完成 JSON Structured Logger。
- `ChatEngineConfig` 改为支持 `ConfigManager` 配置来源。
- `main.py` 使用统一配置入口。
- 搜索结果增强：session title、role、time、content。
- Markdown 导出增强：会话标题、创建时间、使用模型、预设信息、token 统计、完整消息。
- 统计功能：token 总量、消息数量、会话数量。
- 日志记录：`user_created`、`user_switched`、`session_created`、`message_saved`、`llm_call_started`、`llm_call_failed`、`export_created`。

安全要求：

- `API_KEY` 不允许进入日志。
- `MYSQL_PASSWORD` 不允许进入日志。
- `.env` 不允许提交。
- pytest 默认不能调用真实 API。
- `MOCK_MODE` 测试必须稳定。

完成后执行：

- `uv run python -m src.main --smoke`
- `uv run ruff check .`
- `uv run pytest -q`

然后：

- `git add .`
- `git commit -m "feat: add search export stats and structured logging"`
- `git tag step07-search-export-logging`

并生成 Step 7 prompt、session log、quality output、git
history 记录，最后输出完成摘要、文件列表、测试结果、commit hash、tag、当前 git
status、已知风险，停止等待 Step 8。
