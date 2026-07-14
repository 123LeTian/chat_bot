# Step 05 Session Log

## 本阶段目标

Step 5 的目标是实现对话引擎核心：ChatEngine、LangChain message
history、astream、mock 模式、真实 OpenAI 兼容模型配置边界、token 统计、超时重试和模型切换。不进入 Step
6，不实现 TUI，不调用真实 API。

## 起点确认

- 当前分支为 `master`。
- 工作区在开始 Step 5 前干净。
- Step 0 / Step 1 / Step 2 / Step 3 / Step 4 均已完成。
- Step 4 主提交为 `fcc08a141929625a190b2f5ef38e8dcd8d9a4b07`。
- Step 4 tag 为 `step04-core-managers`。
- Step 4 Git history 补充提交为 `2ee6a12b1b0b5f00d74e160746550ce89c19332f`。
- `.env` 已由用户本地手动创建，但本阶段未读取或打印完整 `.env` 内容。
- `.env`、`data/`、`logs/`、数据库文件未被 Git 跟踪。

## 完成内容

- 保存本阶段 Prompt 到 `project_records/prompts/step05_chat_engine_prompt.md`。
- 新增 `src/core/chat_engine.py`：
  - `ChatEngineConfig`
  - `ChatEngine`
  - `ChatEngineError`
  - `ChatStreamEvent`
  - `MockChatModel`
  - `SessionChatMessageHistory`
  - `stored_message_to_langchain`
  - `estimate_tokens`
- 更新 `src/core/__init__.py` 导出 ChatEngine 相关对象。
- 新增 `tests/test_chat_engine.py`。
- 更新 `docs/architecture.md`，说明 Step 5 已落地的 LangChain Memory/message
  history 设计。
- 更新
  `docs/requirements_traceability_matrix.md`，将 A1-A5、E2、G1、G3 相关能力推进到 ChatEngine 层状态。
- 写入 `project_records/command_outputs/step05_quality_output.md`。

## 关键设计决策

- ChatEngine 不直接写数据库；用户消息和 AI 消息持久化继续由 Step
  4 的 SessionManager 负责。
- `SessionChatMessageHistory` 继承 LangChain `BaseChatMessageHistory`，通过
  `StorageBackend.list_messages(session_id)` 异步加载历史。
- 存储层消息转换为 LangChain `HumanMessage`、`AIMessage`、`SystemMessage`。
- `build_messages()` 将系统 preset prompt 放在消息序列前部，再追加 message
  history 和当前用户输入。
- mock 模型和真实 `ChatOpenAI` 使用同一套 LangChain
  message 构造结果，mock 不绕过核心逻辑。
- `stream_chat()` 返回 async generator，先产出多个 `chunk` 事件，最后产出 `done`
  事件并携带 token 统计。
- `switch_model()` 只更新模型名，不清空存储中的历史消息；下一轮仍按同一 `session_id`
  加载上下文。
- token 统计优先读取 LangChain response metadata / usage
  metadata；无 usage 时使用文本长度进行非固定估算。
- 超时错误会按 `max_retries` 重试，超过次数后抛出 `ChatEngineError`。

## 安全处理

- 未读取或打印 `.env` 的完整内容。
- 未写入 API Key 到日志、README、project_records、测试输出或 Git。
- 默认 pytest 使用 mock/fake model，不调用真实 API。
- 真实 API 配置支持通过 `API_BASE_URL`、`API_KEY`、`MODEL_NAME`，但不纳入默认自动测试。

## 命令输出摘要

| 命令                                | 结果 | 说明                      |
| ----------------------------------- | ---- | ------------------------- |
| `uv run python -m src.main --smoke` | 通过 | 项目骨架 smoke 检查通过。 |
| `uv run ruff check .`               | 通过 | `All checks passed!`      |
| `uv run pytest -q`                  | 通过 | `48 passed, 1 skipped`。  |

## 失败与修复

1. `ruff` 首次发现 `src/core/chat_engine.py` 和 `tests/test_chat_engine.py`
   多处行宽超过 100 字符。
   - 修复：拆分长表达式和测试断言。
   - 结果：通过。

2. `pytest` 在实现完成后通过。
   - 结果：`48 passed, 1 skipped`。

## 未实现内容

- 未实现 TUI。
- 未进入 Step 6。
- 未做默认真实 API 测试。
- 未实现独立 ConfigManager。

## 3W1H 说明

| 框架 | 说明                                                                                                                                              |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| What | 本阶段实现 ChatEngine、LangChain message history、mock/真实模型边界、流式输出、token 统计、重试和模型切换。                                       |
| Why  | 在 TUI 前先固定对话核心，可以保证后续界面只消费稳定的异步流和结构化错误，而不直接接触 LLM 细节。                                                  |
| Who  | 面向后续 TUI 实现者、真实 API 配置者、测试编写者和学习 LangChain Memory 的读者。                                                                  |
| How  | 通过 `BaseChatMessageHistory` 适配存储历史，用 `ChatOpenAI.astream`/mock `astream` 统一流式接口，用 pytest 验证默认 mock 可运行且不调用真实 API。 |
