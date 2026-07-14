# 第一轮需求验收检查 Prompt

现在对当前 `langchain-chat`
项目执行第一轮需求验收检查。本轮目标是核验第一版需求是否真实满足，形成可复验、可追踪的验收记录。

需求基准：

- `docs/需求说明文档.md`（v1.1）

## 执行边界

1. 本轮只允许检查、运行测试和新增或更新本轮验收记录，不修改产品源码、测试、配置、README、架构文档或需求矩阵。
2. 不要为了通过验收修复缺陷、删除测试、放宽断言或改写需求。
3. 不要重新 `git init`，不要改写或清理现有 Git 历史。
4. 开始前执行并记录 `git status --short --branch`、当前分支、当前 HEAD 和现有 tag。
5. 开始前存在的未提交文件属于用户，必须记录为“基线改动”；不得暂存、提交、还原、覆盖或格式化这些文件。
6. 本轮提交只能包含本 Prompt 和本轮新生成的验收记录。禁止使用 `git add .` 或
   `git add -A`，必须逐个指定允许提交的文件路径。
7. 不要读取或打印 `.env` 完整内容，不要输出任何 API Key、密码或其他密钥原文。
8. 不要提交 `.env`、`data/`、`logs/`、数据库文件、导出文件、缓存或临时文件。
9. 默认测试必须使用 mock/fake 模式，不调用真实 API，不连接真实 MySQL；外部条件不足时标记“阻塞”，不得伪造成功。
10. 不引入依赖，不进入修复轮次。发现问题只记录证据、影响和建议。

## 必须创建或更新的本轮记录

- `project_records/prompts/acceptance_round01_prompt.md`
- `project_records/session_logs/acceptance_round01_session_log.md`
- `project_records/command_outputs/acceptance_round01_quality_output.md`
- `project_records/review_reports/acceptance_round01_report.md`
- `project_records/git_history/acceptance_round01_git_history.md`

Prompt 文件必须保留本提示词的完整内容，不得只保存摘要。

## 验收范围

逐条核验：

1. 项目概述、Python 版本、分层架构、全链路异步、TUI、uv 和教学要求。
2. 技术栈及需求文档指定的依赖版本。
3. A1-A5 核心对话功能。
4. B1-B4 用户管理功能。
5. C1-C7 会话管理功能。
6. D1-D4 预设 Prompt 功能。
7. E1-E2 搜索与 Token 统计。
8. F1-F2 Markdown 导出。
9. G1-G3 超时重试、结构化日志和配置管理。
10. H1-H5 后期扩展功能。
11. 可插拔存储架构、StorageBackend、StorageFactory、SQLite/MySQL/File 三种后端。
12. User、Session、Message、Preset、UserConfig 的字段和实体关系。
13. 目录结构、模块职责、测试、文档、安全和运行可用性。

H 类判定规则：

- H1/H3/H4/H5 当前只验收接口预留，不要求完整业务实现。
- H2 同时检查接口、数据结构、mock/stub 并行对比、失败隔离和测试；不得描述成默认真实多模型 API 对比。
- 如果需求文档对 H2 当前阶段存在歧义，必须单列“需求歧义”，说明其是否影响本轮结论。

## 验收原则

1. 不得仅凭文件名、类名、函数名、注释或需求矩阵中的状态判断通过。
2. “代码存在”“测试覆盖”“实际验证可用”必须分别判断。
3. 测试通过不能自动推出全部需求通过。
4. 每项通过结论必须至少提供具体实现位置，并尽量提供测试或运行证据。
5. 明确区分未实现、实现错误、测试缺失、未实测和环境阻塞。
6. 检查 README 和需求矩阵是否夸大实现状态，但本轮不要修改它们。

状态只能使用：

- `通过`：实现完整，并有测试或实际运行证据。
- `部分通过`：存在实现，但有缺口或证据不足。
- `失败`：缺失实现、行为不符或验证明确失败。
- `阻塞`：受密钥、网络、外部数据库或环境限制，无法完成验证。
- `不适用`：当前版本明确不要求实现，且理由已说明。

严重程度：

- `P0`：核心流程无法运行、数据丢失或严重安全问题。
- `P1`：关键需求缺失、用户隔离失效或主要功能不可用。
- `P2`：部分行为错误、可靠性或测试覆盖明显不足。
- `P3`：低风险偏差、文档、结构或体验问题。

## 检查步骤

### 1. 建立 Git 和环境基线

记录以下信息，不得隐藏脏工作区：

- 当前日期、分支、HEAD、最近提交和相关 tag。
- `git status --short --branch`。
- `git status --ignored` 的必要摘要。
- 本轮开始前已经存在的未提交或未跟踪文件。
- Python、uv 和关键依赖版本。

检查敏感文件是否被 Git 跟踪时，只报告路径和风险，不显示内容。

### 2. 静态审查

检查：

- 分层依赖是否正确，core 是否独立于 UI，TUI 是否避免直接依赖具体存储后端。
- LLM、文件 IO、数据库 IO、用户输入是否符合异步要求。
- LangChain Memory/message history 是否真实使用，不得把普通列表拼接描述成 Memory。
- 模型切换是否保留上下文并持久化 `Session.model_name`。
- 用户隔离、级联删除、确认机制、事务、异常处理和资源关闭。
- 配置入口、敏感字段保护、JSON 日志和脱敏。
- SQLite、MySQL、File 后端是否为真实实现，接口能力是否一致。
- H1-H5 的接口和 stub 实际状态。
- 是否存在占位函数、空壳实现、硬编码、死代码或模拟结果冒充真实功能。

### 3. 自动化验证

至少执行并记录完整命令、退出状态和关键输出：

```text
uv run python -m src.main --smoke
uv run ruff check .
uv run pytest -q
git status --ignored
git status --short --branch
```

如果仓库提供其他安全、非真实 API 的验收命令，可以补充执行。不得通过修改项目文件来使命令通过。

### 4. 功能证据核验

结合现有测试和安全的本地验证，覆盖：

- 创建、切换、删除用户及唯一性、隔离、二次确认。
- 新建、加载、列表、重命名、删除、自动保存和恢复会话。
- 首条消息前 30 字符自动标题及边界情况。
- 多轮上下文、流式事件、模型切换、Token 单轮和累计统计。
- 系统预设与用户预设的增删改查、选择和隔离。
- 搜索结果及所属会话。
- Markdown 导出的内容、路径、文件名和隔离。
- 超时、重试、失败处理、结构化日志和敏感信息脱敏。
- 存储后端选择、后端契约和 H1-H5 预留状态。

不得为验收创建会污染用户正式数据的记录。真实 LLM、真实 MySQL 未执行时必须如实说明。

## 记录内容

### Session log

`acceptance_round01_session_log.md` 按时间顺序记录：

- 基线状态和假设。
- 阅读和检查的主要文件。
- 执行的命令及结果摘要。
- 每个关键判断及其证据。
- 遇到的失败、阻塞和未执行项。
- 本轮创建的文件和最终 Git 操作。

不得编造精确时间；无法可靠获得时使用步骤编号。

### Quality output

`acceptance_round01_quality_output.md` 保存：

- smoke、ruff、pytest 的完整关键输出和退出码。
- 测试成功、失败、跳过、警告数量。
- Git 状态检查摘要。
- 未执行命令及原因。
- 输出中的密钥、密码、token 或敏感路径必须脱敏。

### 验收报告

`acceptance_round01_report.md` 必须包含：

1. 总体结论：`通过 / 有条件通过 / 不通过`。
2. 是否建议进入下一阶段。
3. 需求总数及通过、部分通过、失败、阻塞、不适用数量。
4. P0/P1/P2/P3 数量。
5. 按严重程度排序的问题清单，每项包含需求编号、表现、预期、证据、影响和建议。
6. A1-A5、B1-B4、C1-C7、D1-D4、E1-E2、F1-F2、G1-G3、H1-H5 的逐项追踪矩阵，不能合并或省略。
7. 架构、存储、模型、目录、依赖、安全、教学要求的独立核验表。
8. 自动化测试和运行结果。
9. 测试覆盖缺口、需求歧义、环境阻塞和残余风险。
10. 按优先级排列的整改建议和可直接执行的复验清单。

追踪矩阵格式：

| 编号 | 需求摘要 | 实现位置 | 测试/验证方式 | 状态 | 证据或缺口 |
| ---- | -------- | -------- | ------------- | ---- | ---------- |

引用代码时使用真实文件路径和准确行号。没有证据时不得标记为“通过”。

## Git 记录要求

验收文件完成且复核后：

1. 再次记录
   `git status --short --branch`，对比基线，确认产品代码和用户原有改动未被本轮改变。
2. 只逐个暂存以下文件，存在才暂存：
   - `project_records/prompts/acceptance_round01_prompt.md`
   - `project_records/session_logs/acceptance_round01_session_log.md`
   - `project_records/command_outputs/acceptance_round01_quality_output.md`
   - `project_records/review_reports/acceptance_round01_report.md`
3. 使用 `git diff --cached --name-only`
   校验暂存区。若出现其他文件，停止提交并报告，不得擅自处理用户改动。
4. 提交信息：`docs: record first-round acceptance review`。
5. 创建 annotated tag：`acceptance-round01-v1`，tag message 为
   `First-round acceptance review`。
6. 获取并记录主提交 hash、tag 指向、提交文件列表、测试结果、提交前后状态。
7. 主提交完成后创建 `project_records/git_history/acceptance_round01_git_history.md`。
8. 只暂存该 Git
   history 文件，并提交：`docs: record first-round acceptance git history`。
9. 不要移动 tag；tag 必须指向验收主提交，而不是 Git history 补充提交。
10. 最终工作区允许保留基线中已有的用户改动，但不得新增其他未提交改动。不能把“仍有基线改动”描述为工作区干净。

`acceptance_round01_git_history.md` 必须记录：

- 验收前基线分支和 HEAD。
- 验收前已有未提交文件。
- 验收主提交 hash、提交信息和文件列表。
- tag 名称、类型和指向。
- Git history 补充提交 hash。
- 最终 `git status --short --branch`。
- 为什么 Git history 文件需要在主提交后单独提交。

如果测试失败，仍可提交如实记录的验收报告，但总体结论不得写“通过”。如果 Git 暂存区无法与用户原有改动安全隔离，则不要提交或打 tag，将原因记为阻塞。

## 最终输出

完成后输出：

- 验收总体结论和是否建议进入下一阶段。
- 状态与严重程度统计。
- 最关键的 P0/P1/P2 问题。
- smoke、ruff、pytest 结果。
- 创建的验收记录文件。
- 验收主提交 hash。
- Git history 补充提交 hash。
- tag 及其指向。
- 最终 Git 状态，并明确区分基线改动和本轮新增改动。
- 剩余风险和下一步建议。

完成前必须逐条自检本 Prompt 中的要求，不得隐藏失败过程，不得把未验证功能描述成已通过。
