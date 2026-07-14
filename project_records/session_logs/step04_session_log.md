# Step 04 Session Log

## 本阶段目标

Step 4 的目标是实现用户管理、预设管理和会话管理三类业务 manager，不进入 Step
5，不实现 ChatEngine，不调用真实 API。

## 起点确认

- 当前分支为 `master`。
- 工作区在开始 Step 4 前干净。
- Step 0 / Step 1 / Step 2 / Step 3 均已完成。
- Step 3 主提交为 `c5f758da127fa4985bfe838b475727eb21faeb94`。
- Step 3 tag 为 `step03-storage-backends`。
- Step 3 Git history 补充提交为 `60df844da562749c54e5c8e0b2d3e18efb9ff7e2`。
- `.env`、`data/`、`logs/`、数据库文件未被 Git 跟踪。
- 不存在嵌套 `langchain-chat/` 目录。

## 完成内容

- 保存本阶段 Prompt 到 `project_records/prompts/step04_managers_prompt.md`。
- 新增 `src/core/user_manager.py`：
  - 创建用户。
  - 重复用户名校验。
  - 当前用户状态管理。
  - 切换用户。
  - 列出用户。
  - 删除用户要求 `confirm=True`。
  - 删除当前用户时清空当前用户状态。
- 新增 `src/core/preset_manager.py`：
  - 异步读取 `config/presets.yaml`。
  - 初始化系统内置预设到存储层，按名称避免重复插入。
  - 当前用户创建、编辑、删除自定义预设。
  - 禁止普通用户编辑或删除系统内置预设。
  - 列出系统内置预设和当前用户自定义预设。
  - 通过 `include_none=True` 支持“不使用预设”。
- 新增 `src/core/session_manager.py`：
  - 当前用户创建会话。
  - 加载历史会话与消息。
  - 列出当前用户会话。
  - 重命名会话。
  - 删除会话要求 `confirm=True`。
  - 搜索当前用户历史消息。
  - 导出 Markdown 到 `data/users/{username}/exports/` 或测试传入的导出根目录。
  - 文件名包含会话标题、日期和会话短 ID。
  - 累计 token 统计。
  - 首轮用户消息后自动标题，取用户首条消息前 30 字符。
  - 提供 `save_user_message_before_llm`，确保用户消息在 LLM 前先持久化。
  - 提供 `save_ai_message_after_stream`，在 AI 流完整结束后保存 AI 消息。
  - AI 流失败时记录错误日志并保留已保存的用户消息，不回滚用户消息。
- 更新 `src/core/__init__.py` 导出三个 manager。
- 新增 manager 测试：
  - `tests/test_user_manager.py`
  - `tests/test_preset_manager.py`
  - `tests/test_session_manager.py`
- 更新 `docs/requirements_traceability_matrix.md`，将 Step 4 覆盖的 manager 层能力标记为
  `Manager Tested`，ChatEngine、TUI 和未来能力保持后续状态。
- 写入 `project_records/command_outputs/step04_quality_output.md`。

## 关键设计决策

- manager 层只依赖 `storage`、`models`、`config` 和 `logging`，不依赖 TUI。
- 删除用户、删除预设、删除会话均要求调用方显式传入 `confirm=True`。
- 当前用户状态在 manager 内存中维护，真实数据始终由 `StorageBackend` 持久化。
- 资源访问前先检查当前用户和资源归属，防止跨用户读取或修改。
- Markdown 导出使用 `asyncio.to_thread` 包装文件写入，避免在 async 路径中直接做阻塞 IO。
- C6 在 manager 层提供可被 Step 5
  ChatEngine 调用的保存顺序：用户消息先保存，AI 流结束后保存；AI 失败不回滚用户消息。

## 命令输出摘要

| 命令                                | 结果 | 说明                      |
| ----------------------------------- | ---- | ------------------------- |
| `uv run python -m src.main --smoke` | 通过 | 项目骨架 smoke 检查通过。 |
| `uv run ruff check .`               | 通过 | `All checks passed!`      |
| `uv run pytest -q`                  | 通过 | `40 passed, 1 skipped`。  |

## 失败与修复

1. `ruff` 首次发现 `src/core/__init__.py` 存在旧占位 docstring 后继续 import，触发
   `E402`。
   - 修复：整理为单一模块 docstring。
   - 结果：通过。

2. `ruff` 首次发现 `src/core/preset_manager.py` 一处行宽超过限制。
   - 修复：拆分长行。
   - 结果：通过。

3. `pytest` 首次发现 Markdown 导出测试预期与自动标题规则冲突。
   - 原因：保存首条用户消息后会话标题自动更新，导出文件名应使用自动标题。
   - 修复：测试改为断言自动标题文件名和正文。
   - 结果：通过。

## 未实现内容

- 未实现 ChatEngine。
- 未实现 LangChain Memory。
- 未调用真实 LLM API。
- 未实现 TUI。
- 未进入 Step 5。

## 3W1H 说明

| 框架 | 说明                                                                                                                             |
| ---- | -------------------------------------------------------------------------------------------------------------------------------- |
| What | 本阶段实现用户、预设、会话三个 manager，覆盖业务层对存储层的主要调用路径。                                                       |
| Why  | 在 ChatEngine 和 TUI 之前先固定 manager 行为，可以让后续聊天调用、界面交互和导出搜索都复用同一套用户隔离、删除确认和持久化策略。 |
| Who  | 面向后续 ChatEngine/TUI 实现者、测试编写者和学习分层架构的读者。                                                                 |
| How  | 通过异步 StorageBackend、Pydantic 模型、显式确认参数、所有权检查、异步文件写入和 pytest 覆盖来实现可验证的业务管理层。           |
