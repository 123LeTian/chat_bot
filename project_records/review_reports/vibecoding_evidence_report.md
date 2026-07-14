# VibeCoding 使用能力评测证据报告

评测依据：`VibeCodeing评价指标.txt`，版本 `20260707`。

本报告只重组已有证据和补齐可恢复记录，不修改产品源码、测试语义、配置行为或项目最终结果。恢复记录均带有来源和恢复日期，不把事后材料伪装成同期原始记录。

## 一、需求拆解与架构能力

### 首轮 Prompt 四项结构化指标

| 指标         | 证据                                                                                             | 结论 |
| ------------ | ------------------------------------------------------------------------------------------------ | ---- |
| 上下文       | `prompts/step00_master_planning_prompt.md` 明确项目名称、需求文档、教学目标和当前只做规划的边界  | 满足 |
| 技术栈限制   | 明确 Python 3.10+、uv、asyncio、LangChain、SQLite/File/MySQL、Rich、prompt_toolkit、pytest、ruff | 满足 |
| 具体产出格式 | 要求架构文档、需求追踪矩阵、实施计划、Prompt、session log、quality output、Git history           | 满足 |
| 分步实施计划 | Step 0-Step 10，每步有范围、验证、commit、tag 和人工确认门禁                                     | 满足 |

架构证据还包括 `docs/architecture.md`、`docs/implementation_plan.md` 和
`docs/requirements_traceability_matrix.md`。复杂系统被拆成数据模型、存储、manager、聊天引擎、TUI、扩展接口和最终验收，不是一次性生成全部业务代码。

## 二、Prompt 工程与精准度

### 可计算数据

- 当前 Prompt 文件：29 份。
- 明确包含审查、整改、修复、优化或验收语义的 Prompt：19 份，占 65.5%。
- Step 0-Step 9 主阶段按模块交付，每阶段完成后停止等待人工确认。
- Debug Round
  01-07 是七次独立人工测试反馈批次，不应等同于一个小功能连续盲目重试七次；原始问题分别保存在
  `finding_problems/` 和对应 Debug Prompt。

### 精准度改进

- Debug 03、Debug 06 从“外部路径摘要”修复为仓库内完整原文，消除上下文断链。
- 后期对话体验、会话命令、最终需求整改和多模型进度对应的真实用户指令已经恢复。
- `vibecoding_prompt_precision_review.md`
  区分了原始长 Prompt 的必要范围与可压缩部分，提供不改历史的等价结构化复盘。
- Prompt 中持续使用输入/输出示例、真实错误表现、文件路径、测试命令和完成条件，减少抽象指令。

## 三、逆境调试与抗幻觉能力

### 控制规则

多个 Prompt 明确规定：同一问题最多尝试两轮；第二轮仍失败时停止提交和 tag，保留现场并给出人工介入点。典型文件包括：

- `prompts/acceptance_round01_remediation_prompt.md`
- `prompts/requirement_change_round01_multi_environment_prompt.md`
- `prompts/requirement_change_round01_acceptance_round02_prompt.md`
- `prompts/step09_review_acceptance_prompt.md`

### 已记录纠偏

`vibecoding_debug_intervention_ledger.md`
收录 6 个具有明确“错误/过早完成 -> 人工证据 -> 根因方向 -> 修复验证”的事件，6 个均有成功纠偏证据。这里的 6/6 只代表文档中可复核的重复失败或幻觉样本，不冒充全部开发错误的总体统计。

最重要的透明度证据是
`session_logs/debug_round03_second_test_interaction_fixes_log.md`：它明确承认原完成声明和 tag 创建过早，并保留后续纠正提交和
`-v2` tag，没有把历史改写成一次成功。

## 四、代码审查与安全防范

### 专项材料

- `review_reports/code_review.md`
- `review_reports/security_review.md`
- `review_reports/anti_hallucination_check.md`
- `review_reports/final_acceptance_report.md`
- 多轮 acceptance、remediation 和 recheck Prompt/报告

检查范围覆盖硬编码 API Key、数据库密码、`.env`
跟踪、日志泄密、裸异常、死循环、无限阻塞、同步 I/O、依赖冗余、真实 API 误调用、事务和资源关闭。

### Git 安全演进

早期 Step Prompt 曾使用笼统的
`git add .`。后期 Prompt 已明确升级为：保护用户已有修改、逐文件暂存、检查 cached
diff、排除 `.env`、`uv.lock`、运行数据和秘密。此处保留早期原文并记录改进，不篡改历史。

当前检查确认 `.env`、`.env.*`、`data/` 和 `logs/` 受 `.gitignore`
保护，未被 Git 跟踪；`config.yaml` 是被跟踪的非秘密配置文件。

## 五、提交物完整性

| 工作包                          | Prompt            | Session log    | Git history  | 状态                       |
| ------------------------------- | ----------------- | -------------- | ------------ | -------------------------- |
| Step 0-Step 9                   | 对应 step Prompt  | 对应 step log  | 对应 history | 完整                       |
| Debug 01-07                     | 完整 Debug Prompt | 对应 Debug log | 对应 history | 完整；03/06 原文已纳入仓库 |
| Acceptance / requirement change | 对应 Prompt       | 对应 log       | 对应 history | 完整                       |
| 对话体验与多模型隔离            | 恢复 Prompt       | 恢复日志       | 既有 history | 已补齐，明确标注恢复       |
| 会话命令与启动信息              | 恢复 Prompt       | 恢复日志       | 既有 history | 已补齐，明确标注恢复       |
| 最终需求缺口整改                | 恢复 Prompt       | 恢复日志       | 既有 history | 已补齐，明确标注恢复       |
| 多模型对比动态进度              | 恢复 Prompt       | 恢复日志       | 恢复 history | 已补齐，明确标注恢复       |
| VibeCoding 记录优化             | 原始 Prompt       | 对应优化日志   | 尚未提交     | 当前工作轮次               |

## 六、边界与残余风险

- 同期 session log 多为过程摘要，不是 Codex
  JSONL 的逐条完整导出。为了避免系统指令、工具输出和秘密进入提交物，本次采用“原始用户指令 + 可验证摘要 +
  Git 对象”的安全证据形式。
- 恢复文件不能证明它们在原提交前已经存在，因此均明确标注恢复日期。
- 当前工作树还有用户自己的 README、配置、源码、测试和 `uv.lock`
  修改；本次未触碰这些文件。
- 评测分数由外部模型和教师决定，任何材料都不能保证固定分数；本报告的目标是让评分依据完整、可定位、可验证。
