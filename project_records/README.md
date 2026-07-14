# Project Records 导航

本目录保存项目开发过程中的 Prompt、会话摘要、质量输出、Git
history、人工问题反馈和审查报告。产品实现位于仓库其他目录；本目录的补充整理不改变产品行为。

## 建议评审顺序

1. `review_reports/vibecoding_evidence_report.md`：四项评价指标的总证据索引。
2. `prompts/step00_master_planning_prompt.md`：首轮需求拆解、技术栈、架构和分步计划。
3. `review_reports/vibecoding_debug_intervention_ledger.md`：重复失败、人工干预、根因和纠偏结果。
4. `review_reports/vibecoding_prompt_precision_review.md`：Prompt 轮次、长度和精准度复盘。
5. `review_reports/code_review.md`、`security_review.md`、`anti_hallucination_check.md`：代码、安全和事实一致性审查。
6. `git_history/`：实现提交、tag、质量门禁和用户工作树保护证据。

## 记录真实性分类

| 类型             | 含义                                                            |
| ---------------- | --------------------------------------------------------------- |
| 原始 Prompt      | 开发当时保存的完整用户/执行 Prompt。                            |
| 原始问题反馈     | `finding_problems/` 中用户人工测试后提供的逐项反馈。            |
| 同期 session log | 开发阶段生成的过程、失败、修复和验证摘要。                      |
| 恢复 Prompt      | 从本机 Codex 会话归档恢复的真实用户消息，文件顶部明确标注来源。 |
| 恢复日志         | 根据会话归档和不可变 Git 对象事后补录，不冒充同期日志。         |

## 完整性说明

Debug Round 03 和 Debug Round
06 原先只引用桌面外部文件，现已将外部原文完整纳入仓库。除统一换行和清理 Markdown 行尾空白外，正文内容保持一致。后期四个实现包的用户指令和证据日志已从本机会话与 Git 历史恢复，并明确标记为补录。

出于安全要求，不在本目录复制历史会话中曾出现的密钥、密码或完整 `.env`
内容。安全脱敏优先于逐字保留秘密原文，删除部分会留下明确说明。
