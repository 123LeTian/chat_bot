# Step 07 Git History

## 阶段说明

Step 7 完成搜索、导出、统计、独立配置管理和 JSON 结构化日志。

## 提交信息

```text
feat: add search export stats and structured logging
```

## tag

```text
step07-search-export-logging
```

## 质量命令

最终质量命令均在临时设置 `UV_DEFAULT_INDEX=https://pypi.org/simple` 后通过：

```text
uv run python -m src.main --smoke
Smoke check passed: project scaffold is ready.

uv run ruff check .
All checks passed!

uv run pytest -q
69 passed, 1 skipped
```

## 范围确认

- 已实现 `ConfigManager` 独立配置管理。
- 已实现 JSON Structured Logger，并覆盖敏感字段脱敏。
- `ChatEngineConfig` 支持 `ConfigManager` 配置来源。
- `main.py` 使用统一配置入口。
- 搜索结果包含 session title、role、time、content。
- Markdown 导出包含会话标题、创建时间、使用模型、预设信息、token 统计和完整消息。
- 统计功能包含 token 总量、消息数量和会话数量。
- 日志事件覆盖
  `user_created`、`user_switched`、`session_created`、`message_saved`、`llm_call_started`、`llm_call_failed`、`export_created`。

## 安全确认

- 未读取或打印 `.env` 完整内容。
- 未提交 `.env`。
- 未提交 `data/`、`logs/` 或数据库文件。
- 默认 pytest 不调用真实 API。
- `MOCK_MODE` 测试保持稳定。

## Commit Hash 说明

本文件随 Step 7 功能提交一起生成；最终 commit
hash 只能在提交完成后确定，因此以最终交付消息中的 commit hash 为准。
