# Step 03 Quality Output

## 命令执行记录

### 初次质量命令

原样执行 `uv run ruff check .` 和 `uv run pytest -q` 时，uv 仍访问默认镜像
`https://pypi.tuna.tsinghua.edu.cn/simple/`，出现 TLS 握手失败。该问题与 Step 1、Step
2 记录一致，属于依赖索引网络问题，不是代码错误。

随后设置官方 PyPI 索引后执行：

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run ruff check .
```

首次 ruff 发现 import 排序、行宽和测试未用变量问题，已修复。

```text
All checks passed!
```

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run pytest -q
```

```text
..................s.....                                                 [100%]
23 passed, 1 skipped in 0.40s
```

### init_db 修复记录

首次执行：

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run python scripts/init_db.py
```

失败原因：

```text
ModuleNotFoundError: No module named 'src'
```

修复方式：

- 在 `scripts/init_db.py` 中将项目根目录加入 `sys.path`，保证
  `uv run python scripts/init_db.py` 这种脚本执行方式可以导入 `src` 包。
- 显式配置 stdout/stderr 为 UTF-8，避免中文成功提示在命令捕获中出现乱码。

## 最终必跑命令结果

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run python scripts/init_db.py
```

```text
数据库初始化成功：当前存储后端为 sqlite
```

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run python -m src.main --smoke
```

```text
Smoke check passed: project scaffold is ready.
```

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run ruff check .
```

```text
All checks passed!
```

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'; uv run pytest -q
```

```text
..................s.....                                                 [100%]
23 passed, 1 skipped in 0.45s
```

## 说明

- MySQL 真实集成测试默认跳过，只有 `RUN_MYSQL_TESTS=true` 时才会连接真实 MySQL。
- `scripts/init_db.py` 运行后创建的 SQLite 数据库位于
  `data/sqlite/app.db`，属于运行期数据，受 `.gitignore` 保护，不提交到 Git。
