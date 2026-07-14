# 第一轮验收问题整改 Prompt

第一轮需求验收已经完成，结论为“有条件通过”。现在进入第一轮验收整改阶段。

需求基准：

- `docs/需求说明文档.md`

验收报告：

- `project_records/review_reports/acceptance_round01_report.md`

验收基线：

- 主验收提交：`593167e4af0adf4e515b12e6c7863ccc29a1068c`
- Git history 提交：`85c6de041c25dd1220fdcb790189e46caa2c6ef8`
- Tag：`acceptance-round01-v1`
- 第一轮测试：Smoke 通过、Ruff 通过、Pytest `168 passed, 1 skipped`
- 未调用真实 LLM
- 未连接真实 MySQL

## 当前目标

修复第一轮验收报告中能够在本地完成的缺陷，使 A3“全链路异步”从“部分通过”达到“通过”，同步更新需求追踪文档，并完成专项复验。

本轮重点：

1. 修复结构化日志在异步业务流程中执行同步文件 I/O 的问题。
2. 增加日志异步边界、并发写入和安全关闭相关测试。
3. 更新需求追踪矩阵中的 A3 状态和证据。
4. 建立后续教学步骤统一使用的 3W1H 可审计记录规范。
5. 保留真实 MySQL 验证为独立外部环境事项，不伪造验证结果。
6. 保存本轮 Prompt、session log、quality output 和 Git history。

## 重要执行边界

1. 不要重新 `git init`。
2. 不要修改、删除或移动第一轮验收 tag。
3. 不要调用真实 LLM API。
4. 没有明确提供隔离 MySQL 测试环境时，不要连接真实 MySQL。
5. 不要读取或打印 `.env` 完整内容。
6. 不要输出、记录或提交 API Key、密码等敏感信息。
7. 不要提交 `.env`、`data/`、`logs/`、数据库、导出、缓存或临时文件。
8. 不要删除测试、放宽断言或隐藏失败过程。
9. 不要借整改进行无关重构或增加新业务功能。
10. 同一问题最多尝试两轮修复；仍然失败时停止并给出人工介入建议。

## 当前未提交改动保护

开始前执行并记录：

```text
git status --short --branch
git diff -- src/core/model_manager.py
git diff -- tests/test_model_manager.py
git diff -- uv.lock
```

当前预计存在以下验收前用户改动：

```text
M src/core/model_manager.py
M tests/test_model_manager.py
M uv.lock
```

要求：

1. 先确认这三项改动是否仍然存在。
2. 将它们视为用户已有改动，不得还原、覆盖、格式化或擅自提交。
3. 本轮日志整改不得修改这三个文件，除非整改确实无法完成；如发生冲突，停止并说明。
4. 测试结果可能包含这些用户改动的影响，必须在记录中披露。
5. Git 暂存时必须逐个指定本轮文件，禁止使用 `git add .` 或 `git add -A`。

## 整改任务一：异步结构化日志

检查：

- `src/core/logging_manager.py`
- `src/core/chat_engine.py`
- `src/core/session_manager.py`
- `src/core/user_manager.py`
- `src/core/preset_manager.py`
- 其他调用 `StructuredLogger` 的位置
- 现有日志相关测试

目标：

1. 异步核心业务路径不得直接执行 `mkdir`、`Path.open`、`write`、`flush` 等同步文件操作。
2. 日志写入必须离开事件循环线程。
3. 保持现有 JSON/JSONL 日志格式和字段兼容。
4. 保持敏感字段递归脱敏。
5. 不丢失关键日志事件。
6. 并发调用时不得产生内容交错或损坏的 JSON 行。
7. 应用退出或日志组件关闭时，已接收的日志必须安全刷新。
8. 写入失败不能导致无限循环或静默吞掉严重错误。
9. 不得引入不必要的大型依赖。

实现选择：

- 优先采用与当前架构最匹配、生命周期清晰的异步队列和单独写入任务。
- 如果当前项目规模不适合常驻写入任务，可以使用
  `asyncio.to_thread`，但必须确保并发写入安全，并通过测试证明业务协程没有直接执行文件 I/O。
- 不要为了形式上的异步增加无法正确关闭的后台任务。

如果修改日志 API 为异步方法，应完整更新所有调用位置，并确保调用者正确
`await`。不要通过创建无人管理的 fire-and-forget task 隐藏问题。

## 整改任务二：测试

新增或更新测试，至少覆盖：

1. 异步业务协程不会在事件循环线程直接调用文件写入。
2. 多个协程并发记录日志时，每行仍是有效 JSON。
3. 所有预期事件均被写入，没有明显丢失。
4. 敏感字段继续被脱敏。
5. 日志目录不存在时可安全创建。
6. 日志关闭或应用退出前会刷新待写事件。
7. 写入异常得到受控处理。
8. 原有日志调用方行为保持兼容。
9. 默认测试不调用真实 API。
10. 全量测试没有新增非预期跳过项。

不要只测试辅助函数；至少有一项测试应从真实异步业务调用路径证明日志写入跨越了异步边界。

## 整改任务三：文档

更新：

- `docs/requirements_traceability_matrix.md`

要求：

1. 修复 A3 状态和证据。
2. 分别描述实现、测试和实际验证结果。
3. 只有日志异步问题修复且专项测试通过后，才可把 A3 标为已完成或已测试。
4. 不要把真实 LLM 或真实 MySQL 描述成已验证。
5. H1/H3/H4/H5 继续明确为 Interface Reserved。
6. H2 继续明确为 mock/stub tested，不代表默认真实多模型 API 调用。

新增：

- `docs/teaching_3w1h_recording_standard.md`

该文档至少定义：

- What：本步骤修改了什么。
- Why：为什么需要修改。
- Where/Who：涉及哪些模块和责任边界。
- How：如何实现和验证。
- 人工确认点。
- 每一步需要保留的 Prompt、session log、quality output、Git history 和测试证据。
- 禁止伪造时间、测试结果或人工确认。

本轮只建立规范，不要回溯重写所有历史步骤。

## 真实 MySQL 验证

检查现有 MySQL 可选集成测试是否仍然由 `RUN_MYSQL_TESTS=true` 控制。

没有隔离测试数据库和明确凭据时：

1. 不要执行真实 MySQL 测试。
2. 保留该测试为跳过。
3. 在报告中明确写为“外部环境未验证”。
4. 不得因此把真实 MySQL 标记为通过或失败。
5. 不要把数据库凭据写入任何记录。

可以检查测试设计是否覆盖建表、CRUD、用户隔离、级联删除、事务和资源关闭，但不要在本轮为了扩大范围而重构 MySQL 后端。

## 必须创建或更新

- `project_records/prompts/acceptance_round01_remediation_prompt.md`
- `project_records/session_logs/acceptance_round01_remediation_log.md`
- `project_records/command_outputs/acceptance_round01_remediation_quality_output.md`
- `project_records/review_reports/acceptance_round01_remediation_report.md`
- `project_records/git_history/acceptance_round01_remediation_git_history.md`
- `src/core/logging_manager.py`
- 必要的日志调用方文件
- 必要的日志测试文件
- `docs/requirements_traceability_matrix.md`
- `docs/teaching_3w1h_recording_standard.md`

Prompt 文件必须保存本提示词完整内容，不得只保存摘要。

## 验证命令

完成整改后至少执行：

```text
uv run python -m src.main --smoke
uv run ruff check .
uv run pytest -q
git diff --check
git status --ignored
git status --short --branch
```

另外执行日志专项测试，并在 quality
output 中记录具体命令、退出码、通过、失败、跳过和警告数量。

如果任何测试失败：

1. 如实记录首次失败。
2. 分析并修复属于本轮范围的问题。
3. 重新执行专项测试和全量测试。
4. 不得覆盖首次失败记录。
5. 第二轮仍失败则停止提交，输出人工介入建议。

## 本轮记录要求

Session log 必须记录：

- 开始时的分支、HEAD 和工作区状态。
- 验收前已有的三个用户改动。
- 阅读和修改的文件。
- 采用的日志异步方案及选择理由。
- 测试失败、修复和复验过程。
- 未执行真实 LLM/MySQL 的原因。
- Git 暂存、提交和 tag 结果。

Quality output 必须记录：

- 日志专项测试结果。
- Smoke、Ruff、全量 Pytest 结果。
- `git diff --check` 结果。
- 所有跳过项及原因。
- Git 状态摘要。
- 敏感内容必须脱敏。

整改报告必须包含：

- A3 修复前后的行为对比。
- 实现方案及异步边界说明。
- 新增测试及其证明范围。
- 自动化检查结果。
- 未验证的真实 LLM/MySQL 风险。
- P2/P3 问题的处理状态。
- 是否具备进入第二轮复验的条件。
- 未解决问题和下一步建议。

## Git 要求

提交前：

1. 执行 `git status --short`。
2. 对比开始时基线，确认没有覆盖用户原有改动。
3. 逐个暂存本轮实际修改的文件。
4. 执行 `git diff --cached --name-only`。
5. 如果暂存区出现 `src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`
   或其他不属于本轮的文件，停止提交并报告。
6. 检查 `git diff --cached`，确认不包含密钥、密码、运行数据或无关改动。

主提交信息：

```text
fix: address first-round acceptance findings
```

创建 annotated tag：

```text
acceptance-round01-remediation-v1
```

Tag message：

```text
First-round acceptance remediation
```

Tag 必须指向整改主提交。

主提交和 tag 完成后：

1. 创建 `project_records/git_history/acceptance_round01_remediation_git_history.md`。
2. 记录整改前基线、主提交 hash、提交文件、tag 类型和指向、测试结果及最终状态。
3. 只暂存 Git history 文件。
4. 创建补充提交：

```text
docs: record first-round remediation git history
```

5. 不要移动 tag，tag 继续指向整改主提交。
6. 最终工作区可以保留开始前已有的三个用户改动，但不得把它描述为“工作区干净”。

如果无法把本轮文件与用户原有改动安全隔离，不要提交或打 tag，记录阻塞原因并停止。

## 完成条件

只有满足以下条件，才可以声明“整改完成，可以进入第二轮复验”：

1. A3 同步日志文件 I/O 问题已经修复。
2. 日志专项测试通过。
3. Smoke 通过。
4. Ruff 通过。
5. 全量 Pytest 零失败。
6. 没有新增非预期跳过项。
7. 需求追踪矩阵与实际实现一致。
8. 3W1H 记录规范已经建立。
9. 用户原有改动未被覆盖或纳入本轮提交。
10. Prompt、session log、quality output、整改报告和 Git history 均已保存。
11. Git 提交和 tag 指向正确。
12. 未把真实 LLM 或真实 MySQL描述成已验证。

## 最终输出

完成后输出：

- 整改结论。
- A3 修复方案摘要。
- 修改和新增文件列表。
- 日志专项测试结果。
- Smoke、Ruff、全量 Pytest 结果。
- 跳过项及原因。
- 主整改提交 hash。
- Git history 补充提交 hash。
- Tag 名称、类型和指向。
- 最终 Git 状态。
- 明确区分基线用户改动和本轮改动。
- 真实 LLM/MySQL 的剩余风险。
- 是否可以开始第二轮复验。
- 提示：“请人工确认后再执行第二轮复验 Prompt。”
