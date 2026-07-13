# 对话体验与多模型隔离 Git History

## 基线

- 分支：`master`
- 基线提交：`1cda6a42eb90ad96d9ea5984300019b8f33e7a85`
- 本轮实现提交：
  `81fbb0905516d031b90350290bdabf44825bef1c feat: improve chat UX and isolate model credentials`

## 变更范围

- 对话输入支持 `Enter` 发送、`Alt+Enter` 换行，并在对话界面持续显示快捷键提示。
- AI 流式输出使用 Rich Markdown 稳定刷新；`Ctrl+C` 仅停止当前生成并保留已生成内容。
- 每个自定义模型按 API 地址和模型名称使用独立 API Key 环境变量，避免不同供应商、
  不同模型及跨进程重启时发生密钥覆盖。
- 旧模型共用 `API_KEY` 时阻止含糊的连接测试，提示用户通过编辑模型逐个迁移密钥。
- 模型连接错误区分鉴权、权限、模型不存在、限流、超时和网络问题，不向界面暴露原始
  异常或密钥。
- API 模型选择器只显示当前可用的分页操作；越界输入在重绘后的界面顶部持续显示
  “已经是第一页”或“已经是最后一页”。

## 兼容与迁移

- 新增自定义模型自动写入独立的 `.env` 变量，模型定义文件只保存变量名，不保存密钥值。
- 已有 Qwen、DeepSeek 等旧模型若仍引用共享 `API_KEY`，需要分别编辑一次并输入各自正确
  的供应商密钥。
- SQLite 仍为 dev/test 默认存储；本轮不要求普通用户安装 MySQL 或 Docker。

## 质量门禁

- `.venv\Scripts\python.exe -m pytest -q`：`206 passed, 1 skipped`。
- `.venv\Scripts\ruff.exe check .`：通过。
- `.venv\Scripts\python.exe -m src.main --smoke`：通过。
- `git diff --check` 与提交前 `git diff --cached --check`：通过。

## 用户改动保留

- `uv.lock`：用户已有修改，未还原、未格式化、未暂存、未纳入本轮提交。
- `project_records/review_reports/acceptance_round02_external_integration_report.md`：用户已有
  未跟踪报告，未覆盖、未删除、未纳入本轮提交。
- 真实 `.env*`、API Key、data、logs、数据库、导出和缓存均未加入版本控制。

## History 提交

本文件由实现提交后的独立文档提交记录。其提交哈希可通过以下命令查询：

```powershell
git log -1 --format=%H -- project_records/git_history/conversation_ux_multi_model_git_history.md
```
