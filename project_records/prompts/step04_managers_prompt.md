# Step 04 Managers Prompt

当前 Step 3 已完成人工确认，现在继续执行 Step 4。

当前 Git 状态：

- 当前分支：master
- 工作区干净
- Step 0 / Step 1 / Step 2 / Step 3 均已完成
- Step 3 主提交：c5f758da127fa4985bfe838b475727eb21faeb94
- Step 3 tag：step03-storage-backends
- Step 3 Git history 记录补充提交：60df844da562749c54e5c8e0b2d3e18efb9ff7e2
- 当前 HEAD：60df844 docs: record step03 git history
- 未跟踪 .env、data/、logs、数据库文件
- 不存在嵌套 langchain-chat/ 目录

重要执行要求：

1. 请不要重新 git init。
2. 请不要重做 Step 0、Step 1、Step 2、Step 3。
3. 请不要进入 Step 5。
4. 当前仓库根目录就是 langchain-chat 项目根目录。
5. Step 4 只实现 UserManager、PresetManager、SessionManager。
6. 不要实现 ChatEngine，不要调用真实 API。
7. 不要提交 .env、data、logs、数据库文件。
8. 继续严格遵守记录流程：保存 Prompt 原文、写 Session log、写 command
   output、更新需求矩阵、执行 smoke/ruff/pytest、git commit、git tag、写 Git history。
9. 完成后必须输出完成摘要、文件列表、测试结果、commit
   hash、tag、已知风险，并提示“请人工确认后再发送 Step 5 Prompt”。

下面开始执行 Step 4：

现在开始 Step 4：用户管理、预设管理、会话管理。

本阶段目标：

1. 实现 src/core/user_manager.py。
2. 实现 src/core/preset_manager.py。
3. 实现 src/core/session_manager.py。
4. 实现用户隔离、会话生命周期、预设管理、搜索、Markdown 导出。
5. 强化 C6：异常退出不丢用户消息。
6. 补充测试。
7. 更新需求追踪矩阵和记录文件。

UserManager 必须支持：

- 创建用户，用户名唯一校验。
- 切换用户。
- 列出用户。
- 删除用户，需要调用方传入 confirm=True 才允许删除。
- 删除用户时删除所有关联数据。
- 当前用户状态管理。
- 用户隔离，不得泄露其他用户数据。

PresetManager 必须支持：

- 加载 config/presets.yaml 的系统内置预设。
- 初始化内置预设到存储层，避免重复插入。
- 当前用户创建自定义预设。
- 当前用户编辑自定义预设。
- 当前用户删除自定义预设。
- 禁止普通用户删除或编辑系统内置预设。
- 列出系统内置 + 当前用户自定义预设。
- 支持“不使用预设”。

SessionManager 必须支持：

- 新建会话，生成唯一 session_id。
- 首轮消息后自动标题：取用户首条消息前 30 个字符。
- 加载历史会话。
- 列出当前用户所有会话。
- 重命名会话。
- 删除会话，必须 confirm=True。
- 按关键词搜索当前用户历史消息。
- 导出指定会话为 Markdown。
- 导出路径：data/users/{username}/exports/。
- 文件名包含会话标题和日期。
- 累计 token 统计。

C6 会话自动保存强制要求：

1. 用户消息必须在调用 LLM 前先持久化，避免 LLM 调用失败或程序异常导致用户输入丢失。
2. AI 回复采用流式收集，完整回复结束后再保存 AI 消息。
3. 如果 LLM 调用失败，必须记录错误日志，并保留已保存的用户消息。
4. 不允许因为 AI 回复失败而回滚用户消息。
5. 必须提供 save_user_message_before_llm 或等价方法。
6. 必须提供 save_ai_message_after_stream 或等价方法。
7. 测试必须覆盖：LLM 抛异常时，用户消息仍然存在。

测试文件：

- tests/test_user_manager.py
- tests/test_preset_manager.py
- tests/test_session_manager.py

测试至少覆盖：用户：

- 创建用户成功
- 重复用户名失败
- 切换用户成功
- 删除用户需要确认
- 删除用户后数据级联删除
- 用户隔离

预设：

- 内置预设初始化
- 自定义预设创建/编辑/删除
- 禁止删除内置预设
- 不同用户自定义预设互不可见

会话：

- 创建会话
- 自动标题
- 列表展示字段完整
- 加载历史消息
- 重命名
- 删除需要确认
- 用户消息在 LLM 前保存
- AI 消息在流式完成后保存
- LLM 失败时用户消息仍保留
- 搜索只搜当前用户
- Markdown 导出路径正确
- token 累计正确

质量要求：

- manager 层不得直接依赖 UI。
- manager 层只依赖 storage、models、config、logging。
- 删除操作必须二次确认。
- 所有文件 IO 使用 async 或 asyncio.to_thread 包装。
- 所有异常要有明确错误信息。
- 代码添加必要中文注释。

记录要求：

1. 保存本 Prompt 到 project_records/prompts/step04_managers_prompt.md。
2. 写 project_records/session_logs/step04_session_log.md。
3. 写 project_records/command_outputs/step04_quality_output.md。
4. 更新 docs/requirements_traceability_matrix.md。
5. 执行：
   - uv run python -m src.main --smoke
   - uv run ruff check .
   - uv run pytest -q
6. git add .
7. git commit -m "feat: implement user preset and session managers"
8. git tag step04-core-managers
9. 写 project_records/git_history/step04_git_history.md。

限制：

- 不要让 core 依赖 TUI。
- 不要让删除操作绕过 confirm=True。
- 不要把导出文件提交到 git。
- 不要吞掉 LLM 失败导致的数据一致性问题。
- 完成前必须逐条自检本 Prompt 中所有 bullet。

完成后输出摘要、测试结果、commit hash、tag、已知风险，并提示：“请人工确认后再发送 Step 5
Prompt”
