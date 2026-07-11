# Debug Round 04 质量检查真实输出

## 环境说明

首次执行 `python -m pytest tests/test_tui_logic.py tests/test_user_manager.py tests/test_model_manager.py -q` 时，系统 `python` 版本过旧，Pydantic 在收集阶段无法解析项目既有的 `str | None` 注解，退出码 2。随后按项目环境使用 `uv run --frozen`，不更新 `uv.lock`。

## 最终定向测试

命令：`uv run --frozen pytest tests/test_tui_logic.py tests/test_user_manager.py -q`

- 退出码：0
- 摘要：`64 passed in 3.66s`

命令：`uv run --frozen pytest tests/test_model_manager.py -q`

- 退出码：0
- 摘要：`3 passed in 0.98s`

## 静态检查

命令：`uv run --frozen ruff check .`

- 退出码：0
- 摘要：`All checks passed!`

## 全量测试

命令：`uv run --frozen pytest -q`

- 退出码：0
- 摘要：`131 passed, 1 skipped in 7.95s`
- 测试使用 mock/fake；没有调用真实模型 API。

