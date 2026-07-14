# Step 01 Quality Output

## uv --version

```text
uv 0.11.27 (19fc8b03b 2026-07-06 x86_64-pc-windows-msvc)
```

## uv sync

首次执行：

```text
uv sync
```

结果：失败。

关键原因：

```text
Failed to fetch: `https://pypi.tuna.tsinghua.edu.cn/simple/langchain/`
tls handshake eof
```

修复方式：使用官方 PyPI 索引重试一次。

```text
uv sync --default-index https://pypi.org/simple
```

结果：成功。

摘要：

```text
Resolved 63 packages in 19.99s
Prepared 59 packages in 27.62s
Installed 59 packages in 5.02s
```

说明：安装过程提示 hardlink 失败并回退到 full
copy，这是 Windows/文件系统缓存位置导致的性能提示，不影响依赖安装结果。

## smoke

首次执行 `uv run python -m src.main --smoke` 时，`uv run` 自动同步仍使用默认镜像并失败：

```text
Failed to fetch: `https://pypi.tuna.tsinghua.edu.cn/simple/langchain-core/`
tls handshake eof
```

修复方式：指定官方 PyPI 索引后重试。

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run python -m src.main --smoke
```

最终结果：

```text
Smoke check passed: project scaffold is ready.
```

## ruff

首次执行 `uv run ruff check .` 时，`uv run` 自动同步仍使用默认镜像并失败：

```text
Failed to fetch: `https://pypi.tuna.tsinghua.edu.cn/simple/aiosqlite/`
tls handshake eof
```

指定官方 PyPI 索引后重试，ruff 发现 2 个 import 排序问题：

```text
I001 [*] Import block is un-sorted or un-formatted
Found 2 errors.
```

执行机械修复：

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run ruff check . --fix
```

修复结果：

```text
Found 2 errors (2 fixed, 0 remaining).
```

最终 ruff 结果：

```text
All checks passed!
```

## pytest

首次执行 `uv run pytest -q` 时，`uv run` 自动同步仍使用默认镜像并失败：

```text
Failed to fetch: `https://pypi.tuna.tsinghua.edu.cn/simple/python-dotenv/`
tls handshake eof
```

指定官方 PyPI 索引后重试：

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run pytest -q
```

最终结果：

```text
.....                                                                    [100%]
5 passed in 0.14s
```

## 结论

- `uv --version` 通过。
- `uv sync` 通过，需使用官方 PyPI 索引绕过当前镜像 TLS 问题。
- `uv run python -m src.main --smoke` 通过。
- `uv run ruff check .` 通过。
- `uv run pytest -q` 通过。
