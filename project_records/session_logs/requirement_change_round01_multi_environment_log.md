# REQ-001 多环境配置 Session Log

## 目标与决策

- 目标：实现 dev/test/prod 配置、秘密文件和数据源隔离，不扩展其他需求。
- 配置优先级：代码安全默认值 < `config.yaml` < `config.{APP_ENV}.yaml` <
  `.env.{APP_ENV}` < 进程环境变量。
- `APP_ENV` 缺失时为 dev；空白、大小写错误及非白名单值立即失败。
- 通用 `.env` 不再由 `ConfigManager` 默认读取；显式 `env_path` 仅保留给受控测试注入。
- prod 必须使用 MySQL 且五项连接参数完整，但异常和记录不显示值。

## 实际变更

- 增加严格环境选择、环境 YAML 深度合并、当前环境 dotenv 加载和 Pydantic 全树校验。
- 将当前环境 dotenv 路径传给现有 `ModelManager`，避免 TUI 写入其他环境。
- 增加三套 YAML、三套无秘密模板、Git 忽略规则、配置和 SQLite 隔离测试。
- 更新 README、架构、实施计划、追踪矩阵和需求登记。
- `src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`
  是用户既有改动，本轮未编辑。
- `project_records/review_reports/acceptance_round02_external_integration_report.md`
  是既有未跟踪文件，本轮未编辑。

## 验收结果

用户确认后已将 Docker Desktop 4.81.0 安装到
`D:\tools\Docker`，Docker 引擎 29.6.1 正常响应。网络恢复后成功拉取
`mysql:8.4`，创建本轮专用容器、专用数据库 `req001_isolated` 和随机测试密码。`.env.prod`
被 Git 忽略，值未打印。

`scripts/verify_multi_environment.py`
分别加载 dev/test/prod 配置并完成创建用户、受控 mock 对话和导出；三个唯一标识仅在各自数据源可见。prod 显式事务回滚测试通过，连接位置为专用数据库，清理后
`requirement_change_round01_` 前缀用户为零残留。无未完成验收项。

## 3W1H

- What：多环境配置加载和安全边界实现，验收状态保持阻塞。
- Why：避免配置、秘密及数据在环境之间串读或误写。
- Who：本地开发、自动化测试和生产部署使用者。
- How：严格选择、分层深度合并、单环境 dotenv、类型校验及真实 SQLite 隔离测试。
