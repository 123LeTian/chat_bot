# 第二轮真实 MySQL 集成专项复验会话日志

日期：2026-07-13

## 执行摘要

- 使用本机正在运行的 MySQL 8.0.44 Community Server。
- 使用独立数据库和独立测试账号，六项 MySQL 配置完整，`RUN_MYSQL_TESTS=true`。
- `.env` 保持 Git 忽略，命令输出经过凭据脱敏。
- 保留用户既有的 `src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`
  和未跟踪外部集成报告改动。

## 依赖修复

首次真实认证失败，原因是 MySQL 8 默认 `caching_sha2_password` 认证需要
`cryptography`。已在 `pyproject.toml`、`requirements.txt` 和锁文件中声明该依赖。

依赖修复提交：`729aaa7`，主题为 `fix: support MySQL 8 authentication`。

## MySQL 验证

- 初始化、建表、关闭：通过。
- 用户、预设、会话、消息、用户配置 CRUD：通过。
- 用户名唯一约束、用户数据隔离、消息搜索隔离：通过。
- 会话删除级联消息、用户删除级联会话/消息/私有预设/用户配置：通过。
- 会话重命名、模型与预设持久化、Token 累计：通过。
- 显式失败事务回滚、SQL 异常传播：通过。
- 连接池关闭后 `_pool` 清空：通过。

## 数据清理

一次性验证统一使用 `acceptance_mysql_` 前缀，并在 `finally` 中清理。清理后
`messages`、`sessions`、`presets`、`user_configs`、`users`
五张表前缀残留计数均为 0。临时验证脚本已删除，未进入 Git。

## 安全结论

真实 MySQL 技术验证已经通过，但用户选择暂不轮换曾在会话中公开的 API
Key 和 MySQL 测试密码。删除 `.env`
只能避免进入 Git，不能撤销已公开凭据。因此本轮不把生产集成结论升级为通过，也不创建
`acceptance-production-integration-v1`。
