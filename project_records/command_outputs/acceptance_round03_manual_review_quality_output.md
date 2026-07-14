# 第三轮人工检验质量输出

日期：2026-07-13

| 检查                    | 退出码 | 结果                         |
| ----------------------- | -----: | ---------------------------- |
| Python 3.10.20 全量测试 |      0 | 176 passed，1 skipped        |
| Python 3.12 全量测试    |      0 | 176 passed，1 skipped        |
| 配置/对话/集成定向测试  |      0 | 27 passed                    |
| 配置与 TUI 定向测试     |      0 | 95 passed                    |
| Ruff                    |      0 | All checks passed            |
| Smoke                   |      0 | Smoke check passed           |
| `git diff --check`      |      0 | 无空白错误，仅有既有换行提示 |

唯一默认跳过项为 `RUN_MYSQL_TESTS=true` 控制的真实 MySQL 测试。该测试已在隔离 MySQL
8.0.44 环境中单独执行通过，完整 CRUD、隔离、级联、回滚、关闭及清理证据已记录于第二轮 MySQL 专项复验报告。

本文件不包含 API Key、数据库密码、连接字符串或 `.env` 内容。
