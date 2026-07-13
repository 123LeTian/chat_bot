# 会话命令与启动运行信息 Git History

## 基线

- 分支：`master`
- 基线提交：`4ba7e3def6fbcfb22ac5c49517a45af9be5fb16e`
- 本轮实现提交：
  `bb3552092d71b1efdbb52480a02e05e89121b3e6 feat: add session commands and runtime startup info`

## 变更范围

- 新增 `/delete` 聊天命令：展示当前会话信息，要求输入大写 `DELETE` 二次确认；确认后
  删除当前会话及消息并返回主菜单，直接回车则取消并返回聊天。
- 新增 `/stats` 聊天命令：从持久化存储读取当前会话累计的提示词 Token、生成 Token 和
  Token 总计，不调用模型。
- `/help` 与命令元数据同步加入 `/delete`、`/stats`。
- 启动横幅显示当前运行环境和存储后端，不显示 API Key、数据库凭据，也不显示会在会话间
  切换的模型名称。
- README 补充新命令及启动横幅行为。

## 存储边界

- 存储后端仍是应用级启动配置，不允许普通用户在运行时切换。
- dev/test 默认使用 SQLite；`STORAGE_TYPE` 可配置为 `sqlite`、`file` 或 `mysql`。
- 切换后端不会自动迁移历史数据；本轮未增加 MySQL、Docker 或在线账号依赖。

## 质量门禁

- `.venv\Scripts\python.exe -m pytest -q`：`210 passed, 1 skipped`。
- `.venv\Scripts\ruff.exe check .`：通过。
- `.venv\Scripts\python.exe -m src.main --smoke`：通过。
- `git diff --cached --check`：通过。

## 用户改动保留

- `uv.lock`：用户已有修改，未还原、未格式化、未暂存、未纳入本轮提交。
- `project_records/review_reports/acceptance_round02_external_integration_report.md`：用户已有
  未跟踪报告，未覆盖、未删除、未纳入本轮提交。
- 真实 `.env*`、API Key、data、logs、数据库、导出和缓存均未加入版本控制。

## History 提交

本文件由实现提交后的独立文档提交记录。其提交哈希可通过以下命令查询：

```powershell
git log -1 --format=%H -- project_records/git_history/session_commands_runtime_startup_git_history.md
```
