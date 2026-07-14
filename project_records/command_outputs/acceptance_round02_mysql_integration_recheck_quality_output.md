# 第二轮真实 MySQL 集成专项复验质量输出

日期：2026-07-13

以下仅记录非敏感摘要、退出码和测试计数。

| 检查                      | 退出码 | 结果                                                         |
| ------------------------- | -----: | ------------------------------------------------------------ |
| 真实 MySQL 专项           |      0 | `2 passed, 4 deselected`，真实测试未跳过；5 条建表已存在警告 |
| 一次性完整 MySQL 行为验证 |      0 | CRUD、隔离、级联、回滚、异常传播、关闭全部通过               |
| MySQL 残留检查            |      0 | 五张表 `acceptance_mysql_` 前缀计数全部为 0                  |
| Smoke                     |      0 | `Smoke check passed`                                         |
| 配置/日志专项             |      0 | `7 passed`                                                   |
| Ruff                      |      0 | `All checks passed`                                          |
| 默认全量测试              |      0 | `171 passed, 1 skipped`；跳过项为默认关闭的真实 MySQL 测试   |
| `uv lock --check`         |      0 | 66 个包解析一致                                              |
| `git diff --check`        |      0 | 无空白错误，仅有既有 LF/CRLF 提示                            |

## 环境与依赖

- MySQL：8.0.44 Community Server。
- 隔离环境：本机独立测试数据库和独立测试账号。
- `cryptography`：49.0.0，已正式加入项目依赖；同时锁定 `cffi` 2.1.0 和 `pycparser` 3.0。
- 依赖修复提交：`729aaa7`。

## 判定

MySQL 技术专项通过。生产集成仍因已公开凭据未轮换而阻塞，未创建生产 Tag。
