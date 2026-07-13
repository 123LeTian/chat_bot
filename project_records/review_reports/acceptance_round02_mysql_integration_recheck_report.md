# 第二轮真实 MySQL 集成专项复验报告

日期：2026-07-13

## 最终结论

真实 MySQL 技术集成专项：**通过**。

v1.1 生产集成结论：**仍阻塞**。阻塞原因不再是 MySQL 环境或代码行为，而是曾在会话中公开的 DeepSeek API Key 和 MySQL 测试密码尚未轮换。删除本地 `.env` 不会使这些凭据失效。

## 环境与配置

| 项目 | 结果 |
|---|---|
| MySQL 来源 | 本机隔离测试数据库和独立测试账号 |
| MySQL 版本 | 8.0.44 Community Server |
| 六项 MySQL 配置 | 完整 |
| `RUN_MYSQL_TESTS=true` | 已启用专项进程 |
| `.env` | Git 忽略，未提交 |

报告未记录任何密码、API Key 或连接字符串。

## 专项结果

| 能力 | 结果 |
|---|---|
| 认证、初始化、建表 | 通过 |
| 用户、预设、会话、消息、用户配置 CRUD | 通过 |
| 用户名唯一约束 | 通过 |
| 用户数据和消息搜索隔离 | 通过 |
| 会话与用户级联删除 | 通过 |
| 重命名、模型/预设持久化、Token 累计 | 通过 |
| 失败事务回滚 | 通过 |
| SQL 异常传播 | 通过 |
| 连接池关闭 | 通过 |
| SQLite/File 核心契约回归 | 通过 |

## 依赖缺口与修复

真实连接首次发现 MySQL 8 默认认证需要 `cryptography`，原项目未声明该依赖。现已在 `pyproject.toml`、`requirements.txt` 和 `uv.lock` 中正式加入 `cryptography` 49.0.0，并锁定其传递依赖。

修复提交：`729aaa7`，`fix: support MySQL 8 authentication`。

## 数据清理

完整验证数据统一使用 `acceptance_mysql_` 前缀。清理后 `messages`、`sessions`、`presets`、`user_configs`、`users` 五张表残留均为 0。临时脚本已删除。

## 回归结果

- Smoke：通过。
- 配置/日志测试：7 通过。
- Ruff：通过。
- 默认全量测试：171 通过、1 跳过、0 失败。
- 真实 MySQL 专项：2 通过、0 跳过、4 取消选择。
- `uv lock --check`：通过。
- `git diff --check`：通过，仅有既有换行提示。

## 真实 LLM 既有结论

沿用既有外部集成报告：最小真实调用主链路通过；供应商 Token 元数据、真实限流和故障重试仍未验证。本轮未重复调用真实 LLM。

## 发布决定

由于凭据泄露处置未完成，不创建 `acceptance-production-integration-v1`。轮换已公开的 API Key 和数据库密码后，仅需再次确认新凭据可用、工作树不包含 `.env`，即可完成最终生产 Tag 判定。
