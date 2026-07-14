# Step 05 Prompt

当前 Step 4 已完成人工确认，现在继续执行 Step 5。

当前 Git 状态：

- 当前分支：master
- 工作区干净
- Step 0 / Step 1 / Step 2 / Step 3 / Step 4 均已完成
- Step 4 主提交：fcc08a141929625a190b2f5ef38e8dcd8d9a4b07
- Step 4 tag：step04-core-managers
- Step 4 Git history 记录补充提交：2ee6a12b1b0b5f00d74e160746550ce89c19332f
- 当前 HEAD：2ee6a12 docs: record step04 git history
- 未跟踪 .env、data/、logs、数据库文件

我已经在本地手动创建了 `.env` 文件，用于真实 API 测试。

安全要求：

1. 不要读取或打印 `.env` 的完整内容。
2. 不要把 API_KEY 写入日志、README、project_records、测试输出或 Git。
3. 不要提交 `.env`。
4. 默认 pytest 必须仍然使用 mock 模式，不允许默认调用真实 API。
5. 如需真实 API 测试，只能提供手动运行说明，不要放入默认自动测试。
6. Step 5 可以支持真实 API 配置，但测试必须在无真实 API Key 时也能通过。

重要执行要求：

1. 请不要重新 git init。
2. 请不要重做 Step 0、Step 1、Step 2、Step 3、Step 4。
3. 请不要进入 Step 6。
4. 当前仓库根目录就是 langchain-chat 项目根目录。
5. Step 5 只实现 ChatEngine、LangChain
   Memory、astream、mock、token、超时重试、模型切换。
6. 不要实现 TUI。
7. 不要提交 .env、data、logs、数据库文件。
8. 继续严格遵守记录流程：保存 Prompt 原文、写 Session log、写 command
   output、更新需求矩阵、执行 smoke/ruff/pytest、git commit、git tag、写 Git history。
9. 完成后必须输出完成摘要、文件列表、测试结果、commit
   hash、tag、已知风险，并提示“请人工确认后再发送 Step 6 Prompt”。

下面开始执行 Step 5：

现在开始 Step 5：对话引擎核心。

本阶段目标：

1. 实现 src/core/chat_engine.py。
2. 使用 langchain-openai 的 ChatOpenAI。
3. 支持 OpenAI 兼容 API。
4. API_BASE_URL、API_KEY、MODEL_NAME 从 .env 或配置读取。
5. 支持 streaming=True。
6. 使用 astream 实现异步流式输出。
7. 支持 LangChain Memory/message history 机制。
8. 支持系统 preset prompt。
9. 支持 timeout 和 max_retries。
10. 支持 token 统计。
11. 支持 mock 模式，保证没有真实 API Key 也能测试通过。
12. 支持会话内切换模型时保留历史上下文。

必须实现：

- ChatEngineConfig
- ChatEngine
- ChatEngineError
- MockChatModel 或等价 mock 机制
- stream_chat 方法，返回 async generator
- build_messages 或等价方法，把 system prompt + 历史消息 + 当前用户输入组装为 LangChain
  message
- switch_model 方法
- token usage 解析方法
- 超时重试方法
- LangChain message history 适配器

A1 LangChain Memory 强制要求：多轮对话必须体现 LangChain
Memory 机制。不得只用普通 list 手动拼接历史消息后宣称完成 Memory。

可以选择以下方式之一：

1. 使用 LangChain 的 BaseChatMessageHistory / InMemoryChatMessageHistory；
2. 或使用 RunnableWithMessageHistory；
3. 或实现一个兼容 LangChain message history 的自定义 SessionChatMessageHistory。

要求：

- 历史消息必须能从存储层加载；
- 当前会话消息必须能转换为 LangChain HumanMessage / AIMessage / SystemMessage；
- 切换模型后仍使用同一份 message history；
- tests/test_chat_engine.py 必须验证 Memory/message history 被调用或被正确构造；
- docs/architecture.md 必须说明本项目的 Memory 设计。

真实模式要求：

1. ChatOpenAI 必须通过 langchain_openai 导入。
2. base_url 使用 API_BASE_URL。
3. api_key 使用 API_KEY。
4. model 使用 MODEL_NAME 或当前会话 model。
5. streaming=True。
6. timeout 来自 config.yaml。
7. max_retries 来自 config.yaml。
8. 支持 OpenAI 兼容 API。

mock 模式要求：

1. MOCK_MODE=true 或没有 API_KEY 时自动启用。
2. mock 必须模拟流式输出。
3. mock 返回内容要包含用户输入摘要，方便测试。
4. mock 不允许调用真实 API。
5. mock 不允许绕过核心消息构造逻辑。

多轮上下文要求：

1. 必须接收历史 messages。
2. 必须保留 human/ai/system 顺序。
3. 必须转换为 LangChain message 对象。
4. 切换模型后历史上下文仍参与下一轮 prompt。
5. 系统 preset prompt 必须位于消息序列前部。

token 统计要求：

1. 优先读取 LangChain response_metadata / usage_metadata。
2. mock 模式用简单估算。
3. 返回 prompt_tokens、completion_tokens。
4. token 数必须非负。
5. 不允许写死固定 token 数。

错误处理要求：

1. LLM 调用失败要结构化抛出 ChatEngineError。
2. 超时要重试。
3. 超过最大重试次数后给出清晰错误。
4. 错误必须可被 SessionManager/TUI 捕获并记录日志。
5. 不允许裸 except。
6. 不允许吞掉异常后假装成功。

存储边界要求：

1. chat_engine.py 不直接写数据库。
2. 用户消息保存由 SessionManager 在调用 LLM 前完成。
3. AI 消息保存由 SessionManager 在流式回复完成后完成。
4. ChatEngine 只负责构造消息、调用模型、返回流式结果和 token usage。

测试文件：

- tests/test_chat_engine.py

测试至少覆盖：

- mock 模式无 API Key 可运行
- stream_chat 是异步流
- mock 流式输出包含多个 chunk
- system preset prompt 被加入消息
- 历史消息被加入 LangChain message history
- LangChain Memory/message history 被构造或调用
- switch_model 后模型名变化
- switch_model 不清空历史
- token 统计非负
- 超时/异常会进入重试逻辑，可用 fake model 测试
- 真实 API 不在 CI/默认测试中调用

更新：

- docs/requirements_traceability_matrix.md 把 A1-A5、E2、G1、G3 相关状态更新。A1 必须注明 “LangChain
  Memory/message history implemented and tested”。

记录要求：

1. 保存本 Prompt 到 project_records/prompts/step05_chat_engine_prompt.md。
2. 写 project_records/session_logs/step05_session_log.md。
3. 写 project_records/command_outputs/step05_quality_output.md。
4. 执行：
   - uv run python -m src.main --smoke
   - uv run ruff check .
   - uv run pytest -q
5. git add .
6. git commit -m "feat: implement async langchain chat engine"
7. git tag step05-chat-engine
8. 写 project_records/git_history/step05_git_history.md。

限制：

- 不要为了测试调用真实 API。
- 不要把 .env 提交。
- 不要把 token 统计写死成固定数字。
- 不要让 mock 模式绕过核心消息构造逻辑。
- 不要只用 list 拼接历史就宣称满足 LangChain Memory。
- 完成前必须逐条自检本 Prompt 中所有 bullet。

完成后输出摘要、测试结果、commit hash、tag、已知风险，并提示：“请人工确认后再发送 Step 6
Prompt”
