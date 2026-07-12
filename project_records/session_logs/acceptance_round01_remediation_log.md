# 第一轮验收问题整改会话日志

日期：2026-07-12（Asia/Shanghai）。以下使用步骤编号记录，不编造精确时间。

## 步骤 1：Git 与用户改动基线

- 分支：`master`。
- HEAD：`c8d6925fb29001c18c17bc6493401ed24a0acd39`。
- 第一轮主验收提交：`593167e4af0adf4e515b12e6c7863ccc29a1068c`。
- 第一轮 Git history 提交：`85c6de041c25dd1220fdcb790189e46caa2c6ef8`。
- tag `acceptance-round01-v1` 存在且指向第一轮主验收提交。
- 验收前用户改动仍为 `src/core/model_manager.py`、
  `tests/test_model_manager.py`、`uv.lock`。
- 已执行并检查这三项文件的 diff；本轮未修改、还原、格式化或暂存它们。测试结果
  包含其现有影响。

## 步骤 2：阅读与方案选择

- 阅读整改 Prompt、第一轮验收报告、需求说明、追踪矩阵、日志实现、应用入口、
  ChatEngine、User/Session/Preset 管理器、TUI 日志调用方及日志相关测试。
- 选择 `asyncio.to_thread` 加 `asyncio.Lock`，而非常驻后台队列。
- 理由：项目日志量和规模不需要常驻写入任务；所有调用方已是异步方法，可显式
  `await` 每次写入。该方案没有无人管理任务，调用返回即落盘，锁保证并发 JSONL
  行不交错，关闭生命周期清晰，写入异常直接传播。

## 步骤 3：实现整改

- `StructuredLogger.log_event` 改为异步方法，记录构造和递归脱敏仍在调用线程完成，
  同步目录/文件操作通过 `asyncio.to_thread` 移出事件循环。
- 使用单实例 `asyncio.Lock` 串行化写入；关闭状态下拒绝新日志。
- 新增 `close()`，等待持锁及已排队写入完成后关闭。
- ChatEngine、UserManager、SessionManager、PresetManager 和 TUI 调用方改为显式
  `await`，未创建 fire-and-forget task。
- `src/main.py` 在存储关闭前等待日志组件关闭。

## 步骤 4：专项测试

- 将原 JSONL/递归脱敏测试改为异步 API。
- 新增真实 `UserManager.create_user` 业务路径测试，记录事件循环线程和 `_write`
  执行线程，证明文件写入离开事件循环。
- 新增 100 个协程并发写入测试，验证每行有效 JSON、事件不丢失、序号完整、递归
  脱敏、目录自动创建及关闭前刷新。
- 新增关闭后拒绝写入和 `_write` 抛出 `OSError` 时受控传播测试。
- 首次专项测试 7 项全部通过；强化关闭断言后复验仍为 7 项全部通过。

## 步骤 5：全量验证与失败披露

- 首次并行调度脚本存在 JavaScript 语法错误，命令未启动；该问题与项目代码无关。
- 重新调度后：smoke 通过、Ruff 通过、全量 pytest 为 171 通过、1 跳过。
- 文档和测试强化完成后的最终复验：专项 7 通过；全量 171 通过、1 跳过；
  `git diff --check` 退出码 0。
- 唯一跳过项仍是 `RUN_MYSQL_TESTS=true` 控制的真实 MySQL 测试，没有新增跳过。

## 步骤 6：文档与记录

- 更新需求追踪矩阵 A3，分别写明实现、专项测试和实际验证结果。
- H1/H3/H4/H5 继续保持 Interface Reserved，H2 继续保持 mock/stub tested。
- 新增 `docs/teaching_3w1h_recording_standard.md`，规定 What、Why、Where/Who、
  How、人工确认点、必留证据和禁止伪造要求；未回溯改写历史步骤。
- 保存完整整改 Prompt、本日志、质量输出和整改报告。

## 步骤 7：外部环境与 Git 操作

- 未调用真实 LLM，原因是缺少明确授权和测试凭据，且默认测试必须使用 mock/fake。
- 未连接真实 MySQL，原因是未提供隔离环境和明确凭据；如实记录为外部环境未验证。
- 主提交、tag、Git history 补充提交和最终状态将在本日志完成后执行，并记录到
  `project_records/git_history/acceptance_round01_remediation_git_history.md`。
