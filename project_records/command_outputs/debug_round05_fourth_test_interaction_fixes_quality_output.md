# Debug Round 05 quality output

以下结果来自 2026-07-11 的真实离线执行；记录不包含密钥或 `.env` 内容。

## 定向 pytest

命令：`.venv\\Scripts\\python.exe -m pytest tests/test_tui_logic.py tests/test_chat_engine.py tests/test_model_manager.py tests/test_config_logging.py tests/test_integration_flow.py -q`

- 退出码：0
- 摘要：`87 passed in 6.77s`

## Ruff

命令：`.venv\\Scripts\\python.exe -m ruff check .`

- 退出码：0
- 摘要：`All checks passed!`

## 全量 pytest

命令：`.venv\\Scripts\\python.exe -m pytest -q`

- 退出码：0
- 摘要：`139 passed, 1 skipped in 8.89s`
