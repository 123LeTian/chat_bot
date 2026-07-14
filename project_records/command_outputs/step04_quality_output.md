# Step 04 Quality Output

## 执行环境

- 当前分支：`master`
- 当前阶段：Step 4 用户管理、预设管理、会话管理
- 依赖执行方式：`uv run`
- 为规避本地默认镜像 TLS 问题，质量命令执行时设置：`UV_DEFAULT_INDEX=https://pypi.org/simple`

## 命令输出摘要

| 命令                                | 结果 | 输出摘要                                         |
| ----------------------------------- | ---- | ------------------------------------------------ |
| `uv run python -m src.main --smoke` | 通过 | `Smoke check passed: project scaffold is ready.` |
| `uv run ruff check .`               | 通过 | `All checks passed!`                             |
| `uv run pytest -q`                  | 通过 | `40 passed, 1 skipped`                           |

## 过程中的问题与修复

1. 首次运行 `ruff` 发现 `src/core/__init__.py` 存在旧占位 docstring 导致 `E402`，并发现
   `src/core/preset_manager.py` 一处行宽超过限制。
   - 修复：整理 `src/core/__init__.py` 为单一模块 docstring，并拆分长行。
   - 结果：`ruff check .` 通过。

2. 首次运行 `pytest` 时，Markdown 导出测试误以为文件名使用创建会话时的标题。
   - 原因：Step
     4 要求首轮用户消息后自动标题，保存用户消息后会话标题应更新为首条用户消息前 30 字符。
   - 修复：测试改为断言自动标题后的文件名和 Markdown 正文。
   - 结果：`pytest -q` 通过。

## 覆盖范围

- `UserManager`：用户创建、重复用户名校验、切换用户、删除确认、级联删除、用户隔离。
- `PresetManager`：内置预设加载和去重初始化、自定义预设增删改、禁止修改/删除内置预设、用户私有预设隔离、支持不使用预设。
- `SessionManager`：会话创建、自动标题、历史消息加载、重命名、删除确认、当前用户搜索隔离、Markdown 导出、token 累计、C6 用户消息先持久化与 AI 流完成后保存。
- C6 异常路径：模拟 LLM/AI 流式输出失败时，已保存的用户消息仍然存在，不因 AI 失败回滚。

## 未覆盖范围

- 未实现 ChatEngine。
- 未调用真实 LLM API。
- 未实现 TUI。
- 未进入 Step 5。
- MySQL 真实集成测试仍沿用 Step 3 策略，默认跳过。
