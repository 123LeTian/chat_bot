# Debug Round 07 质量输出

执行日期：2026-07-12。所有自动化路径使用 mock/fake 或本地 smoke，无真实网络请求。

| 命令                                                                                                                                                 | 退出码 | 结果                                                 |
| ---------------------------------------------------------------------------------------------------------------------------------------------------- | -----: | ---------------------------------------------------- |
| `.\.venv\Scripts\python.exe -m pytest tests/test_chat_engine.py tests/test_model_manager.py tests/test_preset_manager.py tests/test_tui_logic.py -q` |      0 | 92 passed（第一轮修复后）                            |
| `.\.venv\Scripts\python.exe -m pytest tests/test_preset_manager.py tests/test_tui_logic.py -q`                                                       |      0 | 85 passed（新增回归后）                              |
| `.\.venv\Scripts\python.exe -m pytest -q`                                                                                                            |      0 | 161 passed, 1 skipped                                |
| `.\.venv\Scripts\python.exe -m ruff check .`                                                                                                         |      0 | All checks passed                                    |
| `.\.venv\Scripts\python.exe -m src.main --smoke`                                                                                                     |      0 | Smoke check passed: project scaffold is ready.       |
| `git diff --check`                                                                                                                                   |      0 | 通过；仅显示工作区 LF/CRLF 提示，无 whitespace error |

用户复测补充后的最终结果：

| 命令                                                              | 退出码 | 结果                  |
| ----------------------------------------------------------------- | -----: | --------------------- |
| `.\.venv\Scripts\python.exe -m pytest tests/test_tui_logic.py -q` |      0 | 80 passed             |
| `.\.venv\Scripts\python.exe -m pytest -q`                         |      0 | 162 passed, 1 skipped |
| `.\.venv\Scripts\python.exe -m ruff check .`                      |      0 | All checks passed     |
| `.\.venv\Scripts\python.exe -m src.main --smoke`                  |      0 | Smoke check passed    |
| `git diff --check`                                                |      0 | 通过                  |

连接探测修复后的最终结果：TUI 定向测试 `81 passed`；完整测试
`163 passed, 1 skipped`；ruff、smoke 与 `git diff --check` 均通过。

第二次用户复测修复后的最终结果：ChatEngine/TUI 定向测试 `93 passed`；完整测试
`165 passed, 1 skipped`；ruff、smoke 与 `git diff --check` 均通过。

反馈遮盖复测修复后的最终结果：TUI 定向测试 `83 passed`；完整测试
`166 passed, 1 skipped`；ruff、smoke 与 `git diff --check` 均通过。

启动状态动画修改后的最终结果：TUI 定向测试 `84 passed`；完整测试
`167 passed, 1 skipped`；ruff、smoke 与 `git diff --check` 均通过。

AI waiting 标签修改后的最终结果：TUI 定向测试 `85 passed`；完整测试
`168 passed, 1 skipped`；ruff、smoke 与 `git diff --check` 均通过。

首次 ruff 执行退出码 1，原因是 `chat_view.py`
标准库导入顺序；修正后复跑通过。首次定向测试有 5 个兼容失败，均修正后复跑通过，未删除或放宽断言。

最终 `git status --short` 仍包含开始前的用户修改
`src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`；其中 `uv.lock`
未由本轮修改。
