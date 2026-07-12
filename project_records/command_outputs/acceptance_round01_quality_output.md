# 第一轮验收质量输出

日期：2026-07-12（Asia/Shanghai）

## 必须执行的命令

### `uv run python -m src.main --smoke`

退出码：`0`

```text
冒烟检查通过：项目脚手架已就绪。
```

### `uv run ruff check .`

退出码：`0`

```text
全部检查通过。
```

### `uv run pytest -q`

退出码：`0`

```text
........................................................................ [ 42%]
s....................................................................... [ 85%]
.........................                                                [100%]
168 项通过，1 项跳过，耗时 8.74 秒
```

结果统计：168 项通过、0 项失败、1 项跳过，未报告警告。跳过项是由
`RUN_MYSQL_TESTS=true` 控制的可选真实 MySQL 集成测试；本轮未尝试连接真实
MySQL。

### `git status --ignored`

退出码：`0`。关键输出中文转述：

```text
当前分支：master
基线修改文件：
  src/core/model_manager.py
  tests/test_model_manager.py
  uv.lock
已忽略的运行时路径：
  .env、.pytest_cache/、.ruff_cache/、.venv/、data/、logs/、
  各 Python __pycache__/ 目录
没有改动被加入暂存区。
```

本轮未读取或打印 `.env` 内容。`git ls-files` 在所检查的敏感及运行时路径中
仅返回 `.env.example`；`.env` 已被忽略且未被 Git 跟踪。

### `git status --short --branch`（基线）

退出码：`0`。

```text
## master
 M src/core/model_manager.py
 M tests/test_model_manager.py
 M uv.lock
```

## 环境信息

```text
系统 Python：Python 3.9.13
uv：uv 0.11.27
uv 管理的 Python：Python 3.12.13
```

关键依赖版本：`langchain 1.3.11`、`langchain-core 1.4.8`、
`langchain-openai 1.3.2`、`aiosqlite 0.22.1`、`aiomysql 0.3.2`、
`rich 15.0.0`、`prompt-toolkit 3.0.52`、`pydantic 2.13.4`、
`pytest 9.1.1`、`pytest-asyncio 1.4.0`、`ruff 0.15.20`。

## 有意未执行的命令

- 真实 LLM/API 连接：验收默认使用 mock/fake 模式，不应暴露或要求 API 凭据。
- 真实 MySQL 集成：未提供获准使用的测试数据库，也未设置
  `RUN_MYSQL_TESTS=true`。
- 交互式人工 TUI 会话：可能创建用户数据，因此改用冒烟检查、TUI 逻辑测试和
  mock 集成测试。
