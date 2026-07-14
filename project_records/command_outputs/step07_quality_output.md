# Step 07 Quality Output

## 环境说明

首次直接执行 `uv run ...` 时，默认镜像 `https://pypi.tuna.tsinghua.edu.cn/simple/`
出现 TLS handshake EOF，命令未进入代码质量检查阶段。随后仅对当前命令临时设置：

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'
```

未修改项目配置文件。

## uv run python -m src.main --smoke

```text
Smoke check passed: project scaffold is ready.
```

## uv run ruff check .

首次进入 ruff 后发现 import 顺序和两处行宽问题，修复后最终结果：

```text
All checks passed!
```

## uv run pytest -q

首次 pytest 有 1 个测试断言未对齐既有 C7 自动标题行为，修正测试为读取更新后的 session 标题后最终结果：

```text
............................................s.........................   [100%]
69 passed, 1 skipped in 5.14s
```

## 安全确认

- smoke 不进入 TUI，不调用真实 API。
- pytest 默认使用 mock/fake 路径，不调用真实 API。
- 本阶段未读取或打印 `.env` 完整内容。
- 日志脱敏测试确认 `api_key`、`mysql_password`、`secret` 字段写入为 `[REDACTED]`。
