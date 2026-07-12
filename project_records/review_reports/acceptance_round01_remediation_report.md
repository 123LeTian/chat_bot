# 第一轮验收问题整改报告

日期：2026-07-12

## 整改结论

本地可完成的第一轮验收问题已整改完成。A3“全链路异步”由“部分通过”提升为
“通过”，具备进入第二轮复验的技术条件。真实 LLM 和真实 MySQL 仍属于外部环境
未验证事项，不在本轮伪造通过或失败结论。

## A3 修复前后对比

| 项目 | 修复前 | 修复后 |
|---|---|---|
| 日志 API | 同步 `log_event()` | 可等待的异步 `log_event()` |
| 文件 IO 线程 | 异步业务路径直接执行 `mkdir/open/write` | 通过 `asyncio.to_thread` 在线程池执行 |
| 并发安全 | 多协程可能并发追加同一文件 | `asyncio.Lock` 串行化完整 JSONL 行 |
| 刷新/关闭 | 无显式日志生命周期 | `close()` 等待在途和排队写入并拒绝后续事件 |
| 写入失败 | 同步异常直接发生于业务线程 | 线程异常通过 `await` 原样受控传播，不循环、不静默吞掉 |
| 调用方式 | 同步调用 | 所有异步调用方显式 `await`，无无人管理任务 |

## 实现方案与责任边界

- 核心异步边界：`src/core/logging_manager.py:41-75`。
- 并发序列化：`src/core/logging_manager.py:38` 的 `asyncio.Lock`。
- 同步写入仅在线程池边界内调用：`src/core/logging_manager.py:67`。
- 应用关闭：`src/main.py:107` 等待日志关闭后再关闭存储。
- 调用方：ChatEngine、UserManager、SessionManager、PresetManager 和 TUI 均显式
  `await logger.log_event(...)`。
- JSON 字段、JSONL 格式和递归敏感字段脱敏保持兼容，未新增第三方依赖。

## 新增测试及证明范围

- `tests/test_config_logging.py:107`：从真实 `UserManager.create_user` 异步业务路径
  证明 `_write` 不在事件循环线程执行。
- `tests/test_config_logging.py:133`：100 个并发事件，验证有效 JSON 行、事件完整、
  无明显丢失、递归脱敏、目录创建和关闭前刷新。
- `tests/test_config_logging.py:165`：写入异常向调用方传播，随后仍可安全关闭。
- 原有必需事件、LLM 失败日志和 mock 集成流程继续通过，证明调用方兼容。

## 自动化检查结果

| 检查 | 结果 |
|---|---|
| 日志专项测试 | 7 项通过、0 失败、0 跳过 |
| Smoke | 退出码 0，通过 |
| Ruff | 退出码 0，通过 |
| 全量 Pytest | 171 项通过、0 失败、1 项跳过 |
| `git diff --check` | 退出码 0，无空白错误 |

唯一跳过项是显式由 `RUN_MYSQL_TESTS=true` 控制的真实 MySQL 可选集成测试；与
第一轮相比没有新增非预期跳过项。

## P2/P3 处理状态

| 原问题 | 级别 | 状态 | 说明 |
|---|---|---|---|
| A3 同步日志阻塞事件循环 | P2 | 已解决 | 异步 API、线程边界、并发锁、关闭和异常测试均通过。 |
| 真实 MySQL 未验证 | P2 | 外部环境待验证 | 保留显式跳过，未连接、未伪造结果。 |
| 追踪矩阵夸大 A3 | P3 | 已解决 | A3 已按实现、测试、实际验证分别更新。 |
| 3W1H 教学证据标准不足 | P3 | 已解决规范缺口 | 已建立后续统一规范，不回溯重写历史。 |

## 文档一致性

- `docs/requirements_traceability_matrix.md` 只有在专项和全量测试通过后才将 A3 标为
  Tested，并明确未验证真实 LLM/MySQL。
- H1/H3/H4/H5 继续为 Interface Reserved。
- H2 继续为 Stub Tested，仅代表 mock/stub 并发和失败隔离，不代表默认调用真实
  多模型 API。
- `docs/teaching_3w1h_recording_standard.md` 已定义 What、Why、Where/Who、How、
  人工确认点和每步证据要求，并禁止伪造时间、测试或人工确认。

## 未解决问题与残余风险

- 真实 LLM 的认证、网络、限流、流式响应和 Token 元数据未验证。
- 真实 MySQL 的建表、CRUD、隔离、级联、事务和资源关闭未验证。
- 当前实现每条日志等待线程写入，保证一致性和简单生命周期；若未来日志吞吐量显著
  增长，可在有明确背压和关闭协议的前提下评估专用异步队列。
- 三项用户基线改动参与了测试运行，但未纳入本轮整改范围或提交。

## 第二轮复验条件

本轮满足 A3 修复、专项测试、smoke、Ruff、全量零失败、无新增跳过、矩阵更新、
3W1H 规范、基线保护和过程记录等本地完成条件。完成规定的主提交、tag 和 Git
history 补充提交后，可以开始第二轮复验。

请人工确认后再执行第二轮复验 Prompt。
