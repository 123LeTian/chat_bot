# 第二轮需求验收复验质量输出

日期：2026-07-12（Asia/Shanghai）

## 必须执行的命令

### `uv run python -m src.main --smoke`

退出码：`0`。

```text
冒烟检查通过：项目脚手架已就绪。
```

### `uv run pytest -q tests/test_config_logging.py`

退出码：`0`。

```text
.......                                                                  [100%]
7 项通过，耗时 1.31 秒
```

统计：7 项通过、0 项失败、0 项跳过，未报告警告。

### `uv run ruff check .`

退出码：`0`。

```text
全部检查通过。
```

### `uv run pytest -q`

退出码：`0`。

```text
........................................................................ [ 41%]
...s.................................................................... [ 83%]
............................                                             [100%]
171 项通过，1 项跳过，耗时 9.92 秒
```

统计：171 项通过、0 项失败、1 项跳过，未报告警告。唯一跳过项是由
`RUN_MYSQL_TESTS=true` 控制的真实 MySQL 可选集成测试；未新增非预期跳过项。

### `git diff --check`

退出码：`0`。未发现空白错误；仅对三项用户基线文件报告 Windows 工作区预期的
LF/CRLF 提示。

### `git status --ignored`

退出码：`0`。关键输出中文转述：

```text
当前分支：master
未暂存的用户基线改动：
  src/core/model_manager.py
  tests/test_model_manager.py
  uv.lock
已忽略：.env、缓存、.venv、data/、logs/ 和各 __pycache__/ 目录
没有改动被加入暂存区。
```

### `git status --short --branch`（开始基线）

退出码：`0`。

```text
## master
 M src/core/model_manager.py
 M tests/test_model_manager.py
 M uv.lock
```

## 环境和安全基线

- 系统日期：2026-07-12，时区 Asia/Shanghai。
- 分支：`master`；开始 HEAD：`b1e83b914e30643b4216ee606548d04e1eef2770`。
- uv：`0.11.27`；uv 管理的 Python：`3.12.13`，满足 Python 3.10+。
- 已安装需求指定依赖；三个固定 LangChain 版本为 `1.3.11`、`1.4.8`、`1.3.2`。
- 敏感及运行时路径跟踪检查只返回 `.env.example`；`.env` 未被跟踪且内容未读取。
- `acceptance-round01-remediation-v1` 类型为 annotated tag，解引用后准确指向
  `507878831a4ada79a94be45125918fce5ef2c242`。

## 未执行项

- 真实 LLM：未调用；没有明确授权或测试凭据，认证、网络、限流、真实流式分块和
  Token 元数据均为外部集成未验证。
- 真实 MySQL：未连接；没有隔离环境和明确授权，建表、CRUD、隔离、级联、事务和
  资源关闭均为外部集成未验证。
- 未读取或记录 `.env`、API Key、密码或其他敏感原文。
