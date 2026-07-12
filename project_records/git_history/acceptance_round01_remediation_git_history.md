# 第一轮验收整改 Git 历史记录

## 整改前基线

- 日期：2026-07-12（Asia/Shanghai）。
- 分支：`master`。
- 整改开始 HEAD：`c8d6925fb29001c18c17bc6493401ed24a0acd39`。
- 第一轮主验收提交：`593167e4af0adf4e515b12e6c7863ccc29a1068c`。
- 第一轮 Git history 提交：`85c6de041c25dd1220fdcb790189e46caa2c6ef8`。
- 第一轮 tag：`acceptance-round01-v1`，本轮未修改、删除或移动。

整改前已有用户未提交改动：

```text
 M src/core/model_manager.py
 M tests/test_model_manager.py
 M uv.lock
```

本轮未编辑、还原、覆盖、格式化、暂存或提交上述三项基线改动。整改前后
`git diff --numstat` 摘要均为：`22/10`、`41/0`、`1223/1223`。

## 整改主提交

- Hash：`507878831a4ada79a94be45125918fce5ef2c242`。
- 提交信息：`fix: address first-round acceptance findings`。
- 文件列表：
  - `docs/requirements_traceability_matrix.md`
  - `docs/teaching_3w1h_recording_standard.md`
  - `project_records/command_outputs/acceptance_round01_remediation_quality_output.md`
  - `project_records/prompts/acceptance_round01_remediation_prompt.md`
  - `project_records/review_reports/acceptance_round01_remediation_report.md`
  - `project_records/session_logs/acceptance_round01_remediation_log.md`
  - `src/core/chat_engine.py`
  - `src/core/logging_manager.py`
  - `src/core/preset_manager.py`
  - `src/core/session_manager.py`
  - `src/core/user_manager.py`
  - `src/main.py`
  - `src/ui/tui/app.py`
  - `tests/test_config_logging.py`

提交前 `git diff --cached --name-only` 仅包含上述 14 个本轮文件，不含三项用户
基线改动、敏感文件、运行数据、缓存或临时文件。

## 整改 tag

- 名称：`acceptance-round01-remediation-v1`。
- 类型：annotated tag。
- tag 信息：`First-round acceptance remediation`。
- 解引用后的指向：`507878831a4ada79a94be45125918fce5ef2c242`。
- tag 指向整改主提交，不指向本 Git history 补充提交，后续不得移动。

## 验证结果

- 日志专项测试：7 项通过、0 失败、0 跳过。
- Smoke：退出码 0，通过。
- Ruff：退出码 0，通过。
- 全量 Pytest：171 项通过、0 失败、1 项跳过。
- `git diff --check`：退出码 0，无空白错误。
- 唯一跳过项：`RUN_MYSQL_TESTS=true` 控制的真实 MySQL 可选测试。
- 未调用真实 LLM，未连接真实 MySQL，均未描述为已验证。

## Git history 补充提交

- 提交信息：`docs: record first-round remediation git history`。
- 文件：仅本文件。
- 最终 hash 在提交完成后通过 `git rev-parse HEAD` 获取并在最终交付说明中报告。

提交无法在自身内容中稳定嵌入自己的 hash，因为写入该 hash 会改变文件树并产生新
hash；因此不得伪造或使用不稳定值。

## 最终状态

整改主提交和 tag 完成后，工作区状态为：

```text
## master
 M src/core/model_manager.py
 M tests/test_model_manager.py
 M uv.lock
```

Git history 补充提交后应并将再次验证为相同状态。工作区不是干净状态，以上三项
均为整改开始前已经存在的用户基线改动；本轮不得将其描述为整改遗留文件。

## 单独提交原因

只有在整改主提交和 annotated tag 完成后，才能记录稳定的主提交 hash、提交文件
列表、tag 类型和指向。因此本 Git history 文件必须后置并单独提交，tag 继续指向
整改主提交。
