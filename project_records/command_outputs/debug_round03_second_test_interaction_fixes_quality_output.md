# Debug Round 03 质量输出

## 纠正版本 v2 验收

原 tag 对应测试未覆盖所有交互路由，因此验收不充分。补齐缺失流程后的 v2 纠正版本结果如下：

- `uv run python -m src.main --smoke`：退出码 0，通过。
- `uv run ruff check .`：退出码 0，全部检查通过。
- `uv run pytest -q`：退出码 0，123 passed、1 skipped，用时 8.26 秒。
- `git diff --check`：退出码 0。
- 未调用真实模型 API。
- 用户原有 `uv.lock` 修改保持未暂存，并明确排除在提交外。

- 原主提交 smoke：退出码 0；项目骨架检查通过。
- 原主提交 Ruff：退出码 0；全部检查通过。
- 原主提交 pytest：退出码 0；113 passed、1 skipped，用时 8.02 秒。
- 原主提交 `git diff --check`：退出码 0。
- 安全检查：模型持久化测试确认 JSON 中不存在假密钥值；未调用真实 API。
