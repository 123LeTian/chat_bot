# 调试第 06 轮：质量检查输出

日期：2026-07-11（Asia/Shanghai）

| 命令 | 退出码 | 摘要 |
|---|---:|---|
| `uv run python -m src.main --smoke` | 0 | 冒烟检查通过 |
| `uv run ruff check .` | 0 | 全部检查通过 |
| `uv run pytest -q` | 0 | 144 项通过，1 项跳过 |
| 定向测试 | 0 | 77 项通过 |
| `git diff --check` | 0 | 无空白格式错误 |

`.env` 未暂存且未输出；测试仅使用模拟密钥；用户的 `uv.lock` 修改未纳入本轮。
