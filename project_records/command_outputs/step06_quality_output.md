# Step 06 Quality Output

## 状态恢复检查命令

```text
git status --short --branch
## master
```

```text
git tag
step00-git-history-record
step00-planning
step01-scaffold
step02-matrix-status-fix
step02-models-storage-contract
step03-storage-backends
step04-core-managers
step05-chat-engine
```

```text
git ls-files .env data logs '*.db' '*.sqlite' '*.sqlite3'
# 无输出，表示这些运行期/敏感文件未被 Git 跟踪。
```

```text
Test-Path langchain-chat
nested-absent
```

## 初次质量命令

首次直接执行 `uv run ...` 时，uv 仍访问默认镜像
`https://pypi.tuna.tsinghua.edu.cn/simple/`，出现 TLS handshake eof。该问题与 Step
1-3 记录一致，不是代码失败。

## 最终质量命令

执行时临时设置：

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'
```

```text
uv run python -m src.main --smoke
Smoke check passed: project scaffold is ready.
```

```text
uv run ruff check .
All checks passed!
```

```text
uv run pytest -q
......................................s......................            [100%]
60 passed, 1 skipped in 5.26s
```

## 额外自检

```text
git diff --check
# 通过；仅提示 Windows 工作区 CRLF 转换警告，无空白错误。
```

```text
rg "input\(|src\.storage|SQLiteBackend|MySQLBackend|FileBackend" src/ui/tui tests/test_tui_logic.py
# src/ui/tui 无阻塞 input()，也不 import 具体 storage backend。
# tests/test_tui_logic.py 使用 SQLiteBackend 仅用于测试夹具和边界断言。
```

## Step 6 模型切换持久化修复质量命令

执行时临时设置：

```text
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'
```

```text
uv run python -m src.main --smoke
Smoke check passed: project scaffold is ready.
```

```text
uv run ruff check .
All checks passed!
```

```text
uv run pytest -q
.......................................s........................         [100%]
63 passed, 1 skipped in 5.22s
```
