# Step 02 Quality Output

## 原样验证命令

按 Step 2 要求先执行以下命令：

```text
uv run python -m src.main --smoke
uv run ruff check .
uv run pytest -q
```

三条命令首次均失败在默认镜像访问阶段，原因与 Step 1 一致：

```text
Failed to fetch: `https://pypi.tuna.tsinghua.edu.cn/simple/...`
tls handshake eof
```

这不是业务代码失败，而是当前 uv 默认索引的网络/TLS 问题。

## 修复方式

设置官方 PyPI 索引后重试：

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run python -m src.main --smoke
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run ruff check .
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run pytest -q
```

## smoke 结果

```text
Smoke check passed: project scaffold is ready.
```

## ruff 首次重试结果

ruff 发现 2 个 import 排序问题：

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

## pytest 结果

```text
..................                                                       [100%]
18 passed in 0.19s
```

## 结论

- smoke 通过。
- ruff 通过。
- pytest 通过，当前共有 18 个测试。
- 未连接真实 API。
- 未实现 SQLite/MySQL/File 具体后端。

## 矩阵状态修正后的追加验证

本次只修正 `docs/requirements_traceability_matrix.md` 中的状态表达，不修改业务代码。

原样执行以下命令时，仍因当前默认镜像 TLS 问题失败：

```text
uv run python -m src.main --smoke
uv run ruff check .
uv run pytest -q
```

关键失败原因：

```text
Failed to fetch: `https://pypi.tuna.tsinghua.edu.cn/simple/...`
tls handshake eof
```

使用官方 PyPI 索引重试：

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run python -m src.main --smoke
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run ruff check .
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run pytest -q
```

最终结果：

```text
Smoke check passed: project scaffold is ready.
All checks passed!
..................                                                       [100%]
18 passed in 0.15s
```

`git status` 在验证后显示仅有矩阵和 Step 2 记录文件待提交。
