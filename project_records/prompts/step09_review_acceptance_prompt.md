当前 Step 8 已完成人工确认，现在继续执行 Step 9。

当前 Git 状态：

- 当前分支：master
- 工作区干净
- Step 0 / Step 1 / Step 2 / Step 3 / Step 4 / Step 5 / Step 6 / Step 7 / Step
  8 均已完成
- Step 8 主提交：15743bcbc526b6eb7cac6ca6651cacfc4a44507c
- Step 8 tag：step08-future-interfaces
- Step 8 Git history 补充提交：312e11f7691f5511318730e6284f0b56bc9e44d7
- 当前 status：## master
- .env、data/、logs、数据库文件未被 Git 跟踪

安全要求：

1. 不要读取或打印 .env 的完整内容。
2. 不要把 API_KEY 写入日志、README、project_records、测试输出或 Git。
3. 不要提交 .env。
4. 不要提交 data/、logs/、数据库文件、导出文件。
5. 默认 pytest 必须使用 mock/fake 模式，不允许默认调用真实 API。
6. 不要为了通过验收把未实现功能写成已完整实现。
7. H1/H3/H4/H5 必须明确是接口预留。
8. H2 必须明确是 mock/stub 多模型对比，不默认调用真实多模型 API。
9. 不要引入新的大型依赖或无关依赖。

重要执行要求：

1. 请不要重新 git init。
2. 请不要重做 Step 0-Step 8。
3. 请不要进入 Step 10。
4. 当前仓库根目录就是 langchain-chat 项目根目录。
5. Step 9 只做集成测试、代码审查、安全审查、反幻觉检查、文档完善和必要缺陷修复。
6. 如果发现 Critical / High 问题，必须修复。
7. 如果发现 Medium / Low 问题，可以记录风险，不要大规模重构。
8. 不要删除测试来让测试通过。
9. 不要调用真实 API。
10. 如果 Step
    9 主提交后又出现 step09_git_history.md 需要补充提交的情况，可以像前几步一样追加一个纯记录提交，但必须说明原因，并保持工作区干净。

现在开始 Step 9：集成测试、代码审查、安全审查、文档完善。

本阶段目标：

1. 从需求说明文档角度做完整验收。
2. 增加集成测试。
3. 做安全审查。
4. 做反幻觉检查。
5. 完善 README、architecture、requirements traceability matrix。
6. 输出最终 review reports。
7. 修复发现的问题。
8. 每次修复都要有明确记录。

必须创建或更新：

- tests/test_integration_flow.py
- docs/requirements_traceability_matrix.md
- README.md
- docs/architecture.md
- docs/future_extensions.md
- project_records/review_reports/security_review.md
- project_records/review_reports/code_review.md
- project_records/review_reports/final_acceptance_report.md
- project_records/review_reports/anti_hallucination_check.md
- project_records/prompts/step09_review_acceptance_prompt.md
- project_records/session_logs/step09_session_log.md
- project_records/command_outputs/step09_quality_output.md
- project_records/git_history/step09_git_history.md

集成测试必须覆盖：

1. mock 模式完整流程：
   - 创建用户
   - 初始化预设
   - 创建会话
   - 发送第一轮消息
   - 用户消息在 LLM 调用前保存
   - AI 消息在流式结束后保存
   - 自动标题
   - token 累计
   - 切换模型
   - 切换模型后历史上下文仍保留
   - 切换模型后 Session.model_name 持久化
   - 发送第二轮消息
   - 加载历史会话
   - 搜索消息
   - 导出 Markdown

2. 用户隔离：
   - userA 看不到 userB 的会话、消息、预设

3. 删除确认：
   - 不传 confirm=True 时不能删除用户或会话

4. 配置：
   - MOCK_MODE=true 无 API Key 可测试
   - ConfigManager 能加载 config.yaml / logging.yaml / .env 覆盖项
   - ConfigManager 不打印或记录 API_KEY
   - 默认 pytest 不调用真实 API

5. LangChain Memory：
   - 验证历史消息转换为 LangChain message history 或 BaseChatMessageHistory 机制
   - 不允许只用普通 list 拼接后宣称完成 Memory

6. TUI：
   - --smoke 不阻塞
   - --smoke 不调用真实 API
   - TUI 不直接操作具体 storage backend
   - TUI 使用 prompt_toolkit 异步输入结构或合理封装
   - TUI 消费 ChatStreamEvent 协议

7. H2 多模型对比：
   - 多模型 compare mock 返回多个结果
   - 单模型失败不影响其他模型
   - 默认不调用真实 API

8. 日志：
   - JSON log 可解析
   - user_created / session_created / message_saved / llm_call_started / llm_call_failed
     / export_created 等事件至少有测试覆盖或审查说明
   - 日志不包含 API_KEY / MYSQL_PASSWORD

安全审查必须检查并修复：

- 是否硬编码 API Key
- 是否提交 .env
- 是否提交 data/sqlite/*.db
- 是否提交 logs/
- 是否提交导出文件
- SQL 是否参数化
- 删除用户/会话是否二次确认
- 用户数据是否隔离
- 异常是否被裸 except 吞掉
- 是否存在死循环或无限阻塞
- 是否存在多余依赖
- 是否测试会调用真实 API
- 是否泄露敏感路径或 token
- 日志是否泄露 API_KEY 或数据库密码
- ToolRegistry 是否没有危险默认工具
- .gitignore 是否正确保护运行期数据和敏感文件

代码审查必须检查：

- 分层是否清晰
- core 是否不依赖 UI
- storage 是否不依赖 TUI
- TUI 是否不直接操作数据库
- async/await 是否一致
- prompt_toolkit 是否使用异步输入或合理封装
- mock 与真实模式是否解耦
- LangChain Memory/message history 是否真实体现
- MySQLBackend 是否不是空壳
- ConfigManager 是否是统一配置入口
- StructuredLogger 是否是 JSON 格式且敏感字段脱敏
- 模型切换是否同时更新 ChatEngine 和 Session.model_name
- 命名是否清晰
- 中文注释是否必要且不过度
- ruff 是否通过
- pytest 是否通过

反幻觉检查必须检查：

- 需求矩阵中标记 Implemented 的条目是否真的有代码文件支撑
- 标记 Tested 的条目是否真的有测试文件支撑
- README 中的运行命令是否真实可执行
- 没有把未实现功能描述成已完整实现
- H1 必须明确写 Interface Reserved
- H2 必须明确写 Stub Tested，不默认调用真实多模型 API
- H3 必须明确写 Interface Reserved
- H4 必须明确写 Interface Reserved
- H5 必须明确写 Interface Reserved / Basic Registry Implemented
- MySQL 若默认未集成测试，必须明确说明 RUN_MYSQL_TESTS=true 才启用真实连接测试
- 不能把 WebUI、多模态、语音、真实 Tool Calling 写成已完整实现

README 必须包含：

- 项目简介
- 功能清单
- 技术栈
- 目录结构
- 安装 uv
- uv sync
- 配置 .env
- 初始化数据库
- 启动 TUI
- mock 模式运行
- 测试命令
- ruff 命令
- 导出说明
- Gitee 提交说明
- project_records 说明
- 常见问题
- 教学 3W1H 说明
- H1-H5 当前状态说明
- 默认测试不会调用真实 API 的说明
- .env/data/logs 不提交的说明
- MySQL 真实连接测试需要 RUN_MYSQL_TESTS=true 的说明

需求矩阵要求：

- 所有 A-H 条目必须有状态。
- 已完成的必须写对应文件和测试。
- 预留接口必须写清楚是 Interface Reserved / Stub Tested。
- 不得把预留接口写成完整实现。
- A1 必须明确 LangChain Memory/message history。
- A5 必须明确模型切换支持运行时切换 + session.model_name 持久化。
- C6 必须明确用户消息 LLM 前保存，AI 消息 LLM 后保存。
- G2 必须明确结构化 JSON 日志。
- G3 必须明确 ConfigManager 统一配置管理。
- H1/H3/H4/H5 必须明确不是完整实现。

执行命令：

- uv run python -m src.main --smoke
- uv run ruff check .
- uv run pytest -q
- git status --ignored
- git status --short --branch

记录要求：

1. 保存本 Prompt 到 project_records/prompts/step09_review_acceptance_prompt.md。
2. 写 project_records/session_logs/step09_session_log.md。
3. 写 project_records/command_outputs/step09_quality_output.md。
4. 写全部 review reports：
   - project_records/review_reports/security_review.md
   - project_records/review_reports/code_review.md
   - project_records/review_reports/final_acceptance_report.md
   - project_records/review_reports/anti_hallucination_check.md
5. 更新 README、architecture、future_extensions、requirements_traceability_matrix。
6. 执行：
   - uv run python -m src.main --smoke
   - uv run ruff check .
   - uv run pytest -q
   - git status --ignored
7. git add .
8. git commit -m "test: add integration coverage and final reviews"
9. git tag step09-final-review
10. 写 project_records/git_history/step09_git_history.md。
11. 如果 step09_git_history.md 因需要记录主提交 hash 和 tag 而只能在主提交后生成，请追加纯记录提交：
    - git add project_records/git_history/step09_git_history.md
    - git commit -m "docs: record step09 git history"
    - 保持工作区干净
    - 在最终输出中说明补充原因。

如果发现问题：

- 先记录问题。
- 再修复。
- 再重新运行 smoke/ruff/pytest。
- 不要隐藏失败过程。
- 不要删除测试来让测试通过。
- 同一问题最多尝试两次，仍失败则停止并输出人工介入建议。

限制：

- 不要进入 Step 10。
- 不要引入新功能替代修复。
- 不要把未实现功能说成已实现。
- 不要提交 .env、data/、logs/、数据库文件。
- 不要提交导出文件。
- 不要调用真实 API。
- 不要大规模重构无关代码。
- 完成前必须逐条自检本 Prompt 中所有 bullet。

完成后输出：

- 最终验收摘要
- 修改/新增文件列表
- review reports 列表
- 测试结果
- commit hash
- tag
- 是否有 Git history 记录补充提交
- 当前 git status
- 剩余风险
- 是否可以进入 Step 10 Gitee 提交
- “请人工确认后再发送 Step 10 Prompt”
