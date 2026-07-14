# 第三轮人工检验会话日志

日期：2026-07-13

## 目标

依据 `docs/需求说明文档.md`
重新逐项核验 A1-H5 与技术约束，修复审查发现的缺口，并保存可复核证据。

## 审查与修复

1. Python 3.10 兼容性
   - 原 TUI 直接导入 Python 3.11 才提供的 `enum.StrEnum`。
   - 新增集中兼容层，在 Python 3.10 使用 `str + Enum`
     等价实现，在 3.11+ 使用标准库实现。
2. 类型安全配置
   - `.env` 和进程环境由 `EnvironmentSettings(BaseSettings)` 解析。
   - 合并后的 `config.yaml`、`config/logging.yaml` 和环境覆盖值由嵌套
     `ApplicationSettings(BaseSettings)` 完整验证。
   - 覆盖 storage、LLM、TUI、export、logging，并保留扩展字段和既有字典接口。
3. 真实 Token usage
   - `ChatOpenAI` 启用 `stream_usage`。
   - 流式链路保留原始 LangChain chunk，优先读取供应商 `usage_metadata`。
   - 供应商不提供 usage 时才回退估算，不影响 OpenAI 兼容后端的可用性。
4. 追踪矩阵
   - 更新 Python 3.10/3.12 测试计数、真实 MySQL 状态、E2 和 G3 证据。

## 验证

- Python 3.10.20 独立环境：176 passed，1 skipped。
- 默认 Python 3.12 环境：176 passed，1 skipped。
- 定向配置/对话/集成测试：27 passed。
- 配置与 TUI 定向测试：95 passed。
- Ruff：通过。
- Smoke：通过。
- `git diff --check`：通过，仅有既有 LF/CRLF 提示。
- TUI 人工体验：由用户确认已完成。

## 工作树保护

本轮开始前已有 `src/core/model_manager.py`、`tests/test_model_manager.py`、镜像版
`uv.lock` 和未跟踪外部集成报告。本轮未把这些文件纳入主提交；`.env` 保持忽略。
