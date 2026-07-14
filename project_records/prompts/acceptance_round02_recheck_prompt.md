# 第二轮需求验收复验 Prompt

现在对当前 `langchain-chat`
项目执行第二轮独立验收复验，确认第一轮整改后是否满足需求说明文档，并形成可复验、可追踪的最终结论。

## 验收依据

- 需求基准：`docs/需求说明文档.md`（v1.1）
- 第一轮报告：`project_records/review_reports/acceptance_round01_report.md`
- 第一轮验收主提交：`593167e4af0adf4e515b12e6c7863ccc29a1068c`
- 第一轮整改报告：`project_records/review_reports/acceptance_round01_remediation_report.md`
- 整改主提交：`507878831a4ada79a94be45125918fce5ef2c242`
- 整改 tag：`acceptance-round01-remediation-v1`

第一轮整改后的参考结果为：日志专项测试 7 项通过，Smoke 通过，Ruff 通过，全量 Pytest
`171 passed, 1 skipped`。这些只是参考数据，本轮必须重新执行验证，不得直接沿用结论。

## 本轮目标

1. 从需求说明文档重新提取验收条款，独立核验 A1-H5 及所有架构、存储、数据模型、目录、依赖、安全、教学和文档要求。
2. 重点复验 A3 日志异步整改是否真实有效，并确认没有引入并发、关闭、异常传播或调用方回归。
3. 重新执行 Smoke、Ruff、专项测试和全量测试。
4. 检查第一轮整改提交的实际代码、测试和文档是否一致。
5. 分别给出“本地/Mock 验收”和“真实外部集成验收”结论。
6. 不把未执行的真实 LLM 或真实 MySQL 验证描述成通过。
7. 保存 Prompt、session log、quality output、第二轮报告和 Git history。

## 执行边界

1. 本轮只做检查、测试和记录，不修改产品源码、测试、配置、README、架构文档或需求矩阵。
2. 发现任何问题只记录，不要在本轮修复；需要修复时给出下一轮整改建议。
3. 不要重新 `git init`，不要修改、删除或移动现有 commit 和 tag。
4. 不要删除测试、放宽断言、改变配置或创建假实现来获得通过结果。
5. 不要调用真实 LLM API。
6. 没有用户明确提供隔离 MySQL 测试环境和授权时，不要连接真实 MySQL。
7. 不要读取或打印 `.env` 完整内容，不要输出任何密钥或密码原文。
8. 不要提交 `.env`、`data/`、`logs/`、数据库、导出文件、缓存或临时文件。
9. 本轮只能新增或更新第二轮验收记录。
10. 禁止使用 `git add .`、`git add -A`；必须逐个暂存允许提交的记录文件。

## 用户基线改动保护

开始前执行并记录：

```text
git status --short --branch
git diff -- src/core/model_manager.py
git diff -- tests/test_model_manager.py
git diff -- uv.lock
```

预计存在以下用户未提交改动：

```text
M src/core/model_manager.py
M tests/test_model_manager.py
M uv.lock
```

这些改动属于本轮开始前的用户基线：

- 不得还原、覆盖、格式化、暂存或提交。
- 必须在报告中说明它们参与了当前工作树上的测试运行。
- 如果实际基线与上述列表不同，以开始时真实 Git 状态为准并如实记录。
- 如果无法将第二轮记录与用户改动安全隔离，则不要提交或打 tag，报告阻塞原因。

## 必须创建或更新

- `project_records/prompts/acceptance_round02_recheck_prompt.md`
- `project_records/session_logs/acceptance_round02_recheck_log.md`
- `project_records/command_outputs/acceptance_round02_recheck_quality_output.md`
- `project_records/review_reports/acceptance_round02_report.md`
- `project_records/git_history/acceptance_round02_git_history.md`

Prompt 文件必须保存本提示词完整内容，不能只保存摘要。

## 验收范围

必须逐项核验且不得合并、省略：

- A1-A5：多轮对话、流式输出、全链路异步、可配置 LLM、会话内模型切换。
- B1-B4：用户创建、切换、删除、数据隔离。
- C1-C7：会话创建、加载、列表、重命名、删除、自动保存、自动标题。
- D1-D4：内置预设、自定义预设、预设选择、TUI 预设管理。
- E1-E2：历史搜索、单轮及累计 Token 统计。
- F1-F2：Markdown 导出内容、路径和文件名。
- G1-G3：超时重试、JSON 结构化日志、统一配置管理。
- H1-H5：后期扩展接口及 H2 mock/stub。
- 项目概述、Python 版本、uv、依赖及版本、分层架构、全链路异步和 TUI。
- 三种存储后端、抽象接口、工厂、配置切换和后端契约一致性。
- User、Session、Message、Preset、UserConfig 的字段和实体关系。
- 目录结构、模块职责、代码质量、安全、文档和教学要求。

H 类判定：

- H1/H3/H4/H5 当前只要求接口预留，不要求完整业务实现。
- H2 必须具备接口、数据结构、mock/stub 并行比较、单模型失败隔离和测试；不得描述为默认真实 API 多模型并发。
- 记录 H2“基础功能完成后必须实现”与 H 类“当前只定义接口”之间的需求歧义，并说明当前 mock/stub 是否满足本阶段约定。

## 独立验收原则

1. 不得因为第一轮标记为通过，就直接在第二轮标记通过。
2. 不得仅凭文件、类、函数、注释、README 或需求矩阵判断功能已完成。
3. 必须分别判断：代码实现存在、测试覆盖存在、实际验证通过。
4. 每项“通过”必须提供具体文件和准确行号，并至少包含测试或运行证据。
5. 明确区分未实现、实现错误、测试缺失、未实测和环境阻塞。
6. 检查文档是否夸大功能状态；本轮发现不一致只记录，不修改。

状态只能使用：

- `通过`：实现完整且有本轮测试或运行证据。
- `部分通过`：有实现但存在缺口，或证据不足。
- `失败`：缺少实现、行为不符或本轮验证失败。
- `阻塞`：受密钥、网络、外部数据库或环境限制，无法验证。
- `不适用`：当前版本明确不要求完整实现，且理由充分。

严重程度：

- `P0`：核心流程不可运行、数据丢失或严重安全问题。
- `P1`：关键需求缺失、用户隔离失效或主要功能不可用。
- `P2`：部分行为错误、可靠性问题或关键验证不足。
- `P3`：低风险偏差、文档、结构或教学证据问题。

## 复验步骤

### 1. Git、环境和安全基线

记录：

- 当前日期、分支、HEAD、最近提交和相关 tag。
- 第一轮整改 tag 是否为 annotated tag，是否准确指向
  `507878831a4ada79a94be45125918fce5ef2c242`。
- 当前工作区和开始前已有改动。
- Python、uv 和需求指定依赖版本。
- `.env`、运行数据、日志、数据库和导出文件是否被正确忽略且未被 Git 跟踪。

只检查敏感文件的跟踪状态和配置键，不显示敏感值。

### 2. 第一轮整改专项复验

审查第一轮验收提交与整改提交之间的差异，并验证：

1. `StructuredLogger.log_event()` 是可等待的异步 API。
2. `mkdir/open/write/flush` 等同步文件 IO 不在事件循环线程直接执行。
3. `asyncio.to_thread` 的边界真实覆盖完整写入操作。
4. `asyncio.Lock` 能保证并发 JSONL 每行完整、可解析且不丢失事件。
5. 所有异步调用方显式 `await`，不存在遗漏调用。
6. 不存在未管理的 `create_task` 或 fire-and-forget 日志任务。
7. `close()` 会等待在途日志、阻止关闭后的新写入，并且可安全结束。
8. 写入异常不会被静默吞掉、不会无限重试或死锁。
9. JSON 格式、事件字段和递归敏感信息脱敏保持兼容。
10. 应用关闭顺序会先完成日志生命周期，再释放相关资源。

重点检查：

- `src/core/logging_manager.py`
- `src/main.py`
- ChatEngine、UserManager、SessionManager、PresetManager、TUI 等全部日志调用方
- `tests/test_config_logging.py` 及其他日志测试

### 3. 全需求静态复核

检查：

- LangChain Memory/message history 是否真实使用。
- 流式输出是否通过 `astream` 或等价的真实 LangChain 流式 API。
- 模型切换是否保留历史并持久化 `Session.model_name`。
- 用户隔离和删除级联是否贯穿所有存储后端。
- 用户消息是否在 LLM 调用前保存，AI 消息是否在完整回复后保存。
- 配置、重试、日志、搜索、导出、Token 统计和预设功能是否与需求一致。
- core、storage、interface、TUI 的依赖边界是否正确。
- SQLite/MySQL/File 是否是真实后端实现而非空壳。
- 是否存在硬编码密钥、危险默认工具、裸异常吞噬、阻塞调用或文档夸大。

### 4. 自动化验证

至少重新执行：

```text
uv run python -m src.main --smoke
uv run pytest -q tests/test_config_logging.py
uv run ruff check .
uv run pytest -q
git diff --check
git status --ignored
git status --short --branch
```

记录每条命令、退出码、通过、失败、跳过、警告及关键输出。不得只引用上一轮结果。

如果测试失败，本轮不得修复：保存失败证据，将相关需求标为部分通过或失败，并给出下一轮整改建议。

### 5. 外部集成边界

真实 LLM 和真实 MySQL 分开判定：

- 代码、mock 和本地契约测试通过，只能证明本地实现符合预期。
- 未真实调用 LLM 时，认证、网络、限流、真实流式分块和 Token 元数据标记为“外部集成未验证”。
- 未设置 `RUN_MYSQL_TESTS=true`
  且未提供隔离环境时，真实 MySQL 建表、CRUD、隔离、级联、事务和资源关闭标记为“外部集成未验证”。
- 外部未验证不应伪造成失败，也不能写成完全通过。
- 报告必须明确它是否影响“本地 v1.1 验收”与“生产部署验收”。

## 报告要求

`acceptance_round02_report.md` 必须包含：

1. 最终结论，分别列出：
   - 本地/Mock 功能验收：`通过 / 有条件通过 / 不通过`
   - 真实 LLM 集成验收：`通过 / 未验证 / 失败`
   - 真实 MySQL 集成验收：`通过 / 未验证 / 失败`
   - v1.1 综合结论：`完全通过 / 有条件通过 / 不通过`
2. 是否满足需求说明文档、是否建议发布 v1.1、是否建议进入下一阶段。
3. 需求总数及通过、部分通过、失败、阻塞、不适用数量。
4. P0/P1/P2/P3 数量。
5. 第一轮四个问题的复验状态和证据。
6. A1-A5、B1-B4、C1-C7、D1-D4、E1-E2、F1-F2、G1-G3、H1-H5 的逐项追踪矩阵。
7. 架构、存储、模型、目录、依赖、安全、TUI、文档和教学要求独立核验表。
8. 所有命令和测试结果。
9. 外部环境未验证项、需求歧义、残余风险和发布限制。
10. 如果未完全通过，给出下一轮最小整改或外部集成验证清单。

追踪矩阵格式：

| 编号 | 需求摘要 | 实现证据 | 本轮测试/验证 | 状态 | 缺口或限制 |
| ---- | -------- | -------- | ------------- | ---- | ---------- |

结论规则：

- 只有 A1-H5 及当前阶段适用的非功能要求均有充分证据、自动化测试零失败，才能判定本地/Mock 验收通过。
- 真实 LLM/MySQL 未执行时，v1.1 可判定为“本地验收通过、综合有条件通过”，不能判定“生产环境完全通过”。
- 如果需求明确把真实 MySQL 运行验证作为发布硬门槛，则综合结论必须保持有条件通过，并说明依据。

## 过程记录

Session log 记录：基线、检查文件、判断依据、命令、结果、失败、阻塞、结论和 Git 操作。

Quality
output 保存：Smoke、日志专项、Ruff、全量 Pytest、`git diff --check`、Git 状态的完整关键输出和退出码。任何敏感内容必须脱敏。

不得编造时间、测试结果、人工确认或外部验证结果。

## Git 要求

复验记录完成后：

1. 对比最终状态与开始基线，确认本轮没有修改产品文件或用户基线改动。
2. 只逐个暂存以下四个文件：
   - `project_records/prompts/acceptance_round02_recheck_prompt.md`
   - `project_records/session_logs/acceptance_round02_recheck_log.md`
   - `project_records/command_outputs/acceptance_round02_recheck_quality_output.md`
   - `project_records/review_reports/acceptance_round02_report.md`
3. 执行 `git diff --cached --name-only`，若出现其他文件，停止提交并报告。
4. 主提交信息：`docs: record second-round acceptance review`。
5. 创建 annotated tag：`acceptance-round02-v1`。
6. Tag message：`Second-round acceptance review`。
7. Tag 必须指向第二轮验收主提交。
8. 主提交后创建 `project_records/git_history/acceptance_round02_git_history.md`。
9. 只暂存 Git
   history 文件，补充提交：`docs: record second-round acceptance git history`。
10. 不要移动 tag；记录主提交、补充提交、tag 指向、文件列表、测试结果和最终状态。
11. 最终工作区允许保留基线用户改动，但不能描述为工作区干净。

测试失败时仍可提交如实的验收记录，但不得创建代表“通过”的结论。Tag 仅表示第二轮报告已形成，不表示结果必然通过。

## 最终输出

完成后输出：

- 本地/Mock 验收结论。
- 真实 LLM 和真实 MySQL 结论。
- v1.1 综合结论。
- 是否满足需求说明文档及适用边界。
- 需求和严重程度统计。
- 第一轮整改复验结果。
- Smoke、日志专项、Ruff、全量 Pytest 和跳过项。
- 创建的第二轮记录文件。
- 主验收提交 hash、Git history 补充提交 hash。
- annotated tag 及其指向。
- 最终 Git 状态，区分基线改动和本轮改动。
- 残余风险、发布限制和下一步建议。

完成前逐条自检本 Prompt。不得隐藏失败，不得把 mock、stub、接口预留或未执行的外部测试描述成完整生产验证。
