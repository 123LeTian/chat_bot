# Debug Round 06 quality output

日期：2026-07-11（Asia/Shanghai）

| 命令 | 退出码 | 摘要 |
|---|---:|---|
| `uv run python -m src.main --smoke` | 0 | Smoke check passed |
| `uv run ruff check .` | 0 | All checks passed |
| `uv run pytest -q` | 0 | 144 passed, 1 skipped |
| 定向测试 | 0 | 77 passed |
| `git diff --check` | 0 | 无 whitespace error |

`.env` 未暂存且未输出；测试仅用 fake secret；用户 `uv.lock` 修改未纳入本轮。
