当前因为原 Codex 对话上下文不够，我正在新建聊天继续项目。请你先不要直接写代码，先从本地仓库读取已有记录，恢复上下文并校验状态。

项目路径：

```text
C:/Users/liuzihao/Desktop/project1
```

当前项目根目录就是 `langchain-chat` 项目根目录，不要再新建嵌套的 `langchain-chat/`
文件夹。

请先执行以下检查：

1. 读取并理解以下文件：

   - docs/architecture.md
   - docs/implementation_plan.md
   - docs/requirements_traceability_matrix.md
   - project_records/session_logs/step00_session_log.md
   - project_records/session_logs/step01_session_log.md
   - project_records/session_logs/step02_session_log.md
   - project_records/session_logs/step03_session_log.md
   - project_records/session_logs/step04_session_log.md
   - project_records/session_logs/step05_session_log.md
   - project_records/git_history/step05_git_history.md

2. 执行并检查：

   - git status --short --branch
   - git log --oneline --decorate --graph --all
   - git tag

3. 确认以下状态：

   - 当前分支是 master。
   - 工作区干净。
   - Step 0 / Step 1 / Step 2 / Step 3 / Step 4 / Step 5 均已完成。
   - 已存在 tag：

     - step00-planning
     - step00-git-history-record
     - step01-scaffold
     - step02-models-storage-contract
     - step02-matrix-status-fix
     - step03-storage-backends
     - step04-core-managers
     - step05-chat-engine

   - 当前仓库根目录就是项目根目录。
   - 不存在嵌套 `langchain-chat/` 目录。
   - `.env`、`data/`、`logs/`、数据库文件未被 Git 跟踪。

4. 安全要求：

   - 不要读取或打印 `.env` 的完整内容。
   - 不要把 API_KEY 写入日志、README、project_records、测试输出或 Git。
   - 不要提交 `.env`。
   - 默认 pytest 必须使用 mock/fake 模式，不允许默认调用真实 API。
   - 即使本地 `.env` 中 `MOCK_MODE=false`，测试也必须通过 monkeypatch
     / 临时配置强制 mock，避免消耗真实 API 额度。

5. 如果上述状态确认无误，请不要停留在汇报检查结果，直接继续执行下面的 Step 6。

6. 如果发现状态不一致，请停止，不要写代码，先输出差异和需要人工确认的问题。

7. 不要重新 git init。

8. 不要重做 Step 0、Step 1、Step 2、Step 3、Step 4、Step 5。

9. 不要进入 Step 7。

现在开始执行 Step 6：TUI 菜单与聊天界面。

本阶段目标：

1. 实现命令行 TUI。
2. 使用 rich 渲染表格、Markdown、流式输出。
3. 使用 prompt_toolkit 处理高级输入。
4. 用户输入必须采用异步输入。
5. 串联 UserManager、PresetManager、SessionManager、ChatEngine。
6. 实现用户、会话、预设、聊天、设置、导出菜单。
7. 保持 UI 层只依赖业务层，不直接操作数据库。
8. 补充可测试的 UI 逻辑。

必须实现文件：

- src/ui/tui/app.py
- src/ui/tui/chat_view.py
- src/ui/tui/menu_view.py
- src/ui/tui/widgets.py
- src/interface/ui_protocol.py
- src/main.py
- tests/test_tui_logic.py

TUI 异步输入强制要求：

1. prompt_toolkit 必须优先使用 PromptSession.prompt_async。
2. TUI 主循环必须是 async。
3. 不允许在核心交互路径中使用阻塞式 input()。
4. 如果必须包装同步函数，必须用 asyncio.to_thread，并在注释说明原因。
5. 测试必须验证 TUI 初始化和菜单路由不会阻塞事件循环。

TUI 功能要求：

用户管理：

- 首次启动可创建用户。
- 可切换用户。
- 可删除用户，必须二次确认。

会话管理：

- 新建会话。
- 新建会话时选择模型。
- 新建会话时选择预设或不使用预设。
- 浏览历史会话。
- 加载历史会话继续对话。
- 重命名会话。
- 删除会话，必须二次确认。

聊天功能：

- 用户输入后实时流式显示 AI 回复。
- 用户消息必须在调用 LLM 前保存。
- AI 回复完整流式结束后保存。
- 如果 AI 调用失败，保留用户消息并展示错误。
- 每轮结束后显示本轮 token 和累计 token。
- 支持会话内切换模型，切换后保留历史上下文。
- 支持退出当前会话返回菜单。
- Ctrl+C / EOF 要优雅退出。

预设管理：

- 查看内置预设。
- 新增自定义预设。
- 编辑自定义预设。
- 删除自定义预设。
- 禁止编辑/删除内置预设。

搜索与导出入口：

- 搜索当前用户历史消息。
- 导出指定会话 Markdown。

UI 协议：src/interface/ui_protocol.py 必须定义统一 UI 协议，方便未来 WebUI 实现。至少包含：

- start
- show_main_menu
- show_chat
- choose_user
- choose_session
- choose_preset
- render_stream
- show_error

src/main.py 要求：

1. 支持正常启动 TUI。
2. 继续支持：

   - uv run python -m src.main --smoke

3. --smoke 不进入交互，不调用真实 API，不阻塞。
4. --smoke 在本地 `.env` 存在且 `MOCK_MODE=false` 时也不能调用真实 API。

测试要求：创建 tests/test_tui_logic.py。不要做复杂交互 E2E 测试，但必须测试：

- 菜单命令路由函数。
- widgets 格式化函数。
- ui_protocol 可被 TUI 实现。
- main.py 可 import。
- --smoke 不阻塞。
- mock 模式下 app 初始化不需要真实 API Key。
- TUI 使用异步输入相关结构或封装。
- TUI 消费 ChatStreamEvent 协议。
- TUI 层不直接 import 或操作具体 storage backend。
- 测试不会读取、打印或提交 `.env` 内容。
- 测试不会调用真实 API。

质量要求：

- TUI 代码必须和 core 解耦。
- TUI 不允许直接操作数据库。
- 输入异常不能导致程序崩溃。
- Ctrl+C / EOF 要优雅退出。
- 所有展示文本尽量中文。
- 保留教学项目风格。
- 不要写无限死循环，主循环必须有退出路径。
- 不要把 API_KEY、真实 base_url、真实模型响应写入日志或 project_records。
- 不要在默认 pytest 中依赖真实网络。

运行检查：执行：

- uv run python -m src.main --smoke
- uv run ruff check .
- uv run pytest -q

记录要求：

1. 保存本 Prompt 到 project_records/prompts/step06_tui_prompt.md。
2. 写 project_records/session_logs/step06_session_log.md。
3. 写 project_records/command_outputs/step06_quality_output.md。
4. 更新 docs/requirements_traceability_matrix.md。
5. 执行：

   - uv run python -m src.main --smoke
   - uv run ruff check .
   - uv run pytest -q

6. git add .
7. git commit -m "feat: build tui application flow"
8. git tag step06-tui
9. 写 project_records/git_history/step06_git_history.md。
10. 如果 step06_git_history.md 因需要记录主提交 hash 和 tag 而只能在主提交后生成，请追加纯记录提交：

    - git add project_records/git_history/step06_git_history.md
    - git commit -m "docs: record step06 git history"
    - 保持工作区干净
    - 在最终输出中说明补充原因。

限制：

- 不要使用阻塞 input() 作为主交互方案。
- 不要让 TUI 直接操作 storage。
- 不要让 --smoke 阻塞。
- 不要让异常导致程序崩溃。
- 不要提交 `.env`、`data`、`logs`、数据库文件。
- 不要进入 Step 7。
- 不要重做之前步骤。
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
- “请人工确认后再发送 Step 7 Prompt”
