# REQ-001 第二次验收 Git History

## 基线

- 分支：`master`
- HEAD：`98bf614b5a42a2ec495fe43641c026f550635622`
- REQ-001 主提交：`0c031060b0e106f29cc430d635480762b1c396af`
- REQ-001 tag：`requirement-change-round01-multi-env-v1`
- debug 提交：`fa88397df586e1555ce1de9574747bf551a346b7`
- debug history 提交：`98bf614b5a42a2ec495fe43641c026f550635622`

## 用户基线保留

- `uv.lock`：用户已有包索引镜像重写，未还原、未格式化、未暂存。
- `project_records/review_reports/acceptance_round02_external_integration_report.md`：
  用户已有未跟踪报告，未覆盖、未删除、未作为本轮证据。
- 真实 `.env*`、data、logs、数据库、导出和缓存均未加入版本控制。

## 本轮提交与 Tag

- 第二次人工检验修复主提交：
  `54065b7bef034df6010a60a3343ac9b85f106046 fix: address second manual interaction review`。
- Git history 记录：本文件所在的后续纯记录提交；可用
  `git log -1 --format=%H -- project_records/git_history/requirement_change_round01_acceptance_round02_git_history.md`
  查询，避免在提交内容中写入无法自引用的 hash。
- `requirement-change-round01-acceptance-round02-v1`：未创建。
- 不创建完成 tag 的原因：M2/M7/M9 没有本轮人工证据，本轮修复路径需重启复测；精确
  frozen Python 3.10 命令仍受用户锁定镜像 TLS EOF 阻塞。

## 第二次人工检验记录

- 自定义模型目录、连接测试、真实 API 对话、内置预设、历史会话加载和 token 展示已人工执行。
- 修复模型名称被角色 Prompt 覆盖、身份回答口吻机械、`/help -> /menu` 回到历史页、历史页
  纯数字绕过 `l` 操作契约等问题。
- Prompt 拆为平台规则、角色预设、会话上下文三层；平台维护模型、日期、能力与正确性边界。
- 明确保留每轮 token 统计，不加入默认隐藏开关。

## 质量门禁

- `.venv\\Scripts\\python.exe -m pytest -q`：`196 passed, 1 skipped`。
- `.venv\\Scripts\\python.exe -m ruff check .`：通过。
- `.venv\\Scripts\\python.exe -m src.main --smoke`：通过。
- `git diff --cached --check`：通过。
- 自动化使用 mock/fake；真实 API 证据只来自用户人工输出，未在测试中产生额外模型费用。

## 主提交清单与排除

- 主提交包含验收脚本、实现、回归测试、README/architecture/追踪矩阵/变更登记，以及本轮
  prompt、report、session log、quality output。
- `uv.lock` 保持未暂存；未格式化、未还原用户镜像改写。
- `project_records/review_reports/acceptance_round02_external_integration_report.md` 保持未跟踪，
  未覆盖、未删除、未纳入本轮证据。
- 真实 `.env*`、data、logs、数据库、导出与缓存均未加入版本控制。

## 后续

重启后复测本轮修复，补齐 M2/M7/M9 和 M3/M6/M8 未覆盖项；镜像恢复后重跑精确 frozen
命令。全部具备证据后再创建完成验收 annotated tag。
