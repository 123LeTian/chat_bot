# REQ-001 第二次验收质量输出

> 仅记录脱敏摘要。未读取或记录任何真实 dotenv 内容、API
> Key、数据库密码、连接串或 token。

| 命令/检查                                                  | 退出码 | 脱敏结果                                                                       |
| ---------------------------------------------------------- | -----: | ------------------------------------------------------------------------------ |
| `uv run python -m src.main --smoke`                        |      0 | Smoke check passed                                                             |
| `uv lock --check`                                          |      0 | Resolved 66 packages                                                           |
| `uv run python --version`                                  |      0 | Python 3.12.13                                                                 |
| `uv run --frozen --python 3.10 python --version`           |      1 | 识别 Python 3.10.20；用户锁定镜像 TLS EOF，未改写 `uv.lock`                    |
| `uv run --no-sync --frozen --python 3.10 python --version` |      0 | Python 3.10.20                                                                 |
| Python 3.10 核心矩阵                                       |      0 | 46 passed                                                                      |
| 配置专项                                                   |      0 | 13 passed                                                                      |
| 集成专项                                                   |      0 | 7 passed                                                                       |
| 模型管理                                                   |      0 | 9 passed                                                                       |
| ChatEngine                                                 |      0 | 12 passed                                                                      |
| 用户/会话/预设                                             |      0 | 21 passed                                                                      |
| H1-H5/H2                                                   |      0 | 9 passed                                                                       |
| TUI 逻辑                                                   |      0 | 86 passed                                                                      |
| SQLite/File/默认 MySQL 存储专项                            |      0 | 11 passed, 1 skipped                                                           |
| `uv run --no-sync ruff check .`                            |      0 | All checks passed                                                              |
| 宿主 `APP_ENV=prod` 下全量 pytest                          |      0 | 181 passed, 1 skipped                                                          |
| `git diff --check`                                         |      0 | 仅 CRLF 转换提示                                                               |
| Docker 容器元数据                                          |      0 | `mysql:8.4`，running=true                                                      |
| 三环境真实验收模块                                         |      0 | dev/test/prod flow、cross isolation、五实体写入、rollback、五表零残留均 passed |
| 第二次人工检验修复后 TUI 专项                              |      0 | 95 passed                                                                      |
| 第二次人工检验修复后 ChatEngine/配置/TUI 专项              |      0 | 124 passed                                                                     |
| 第二次人工检验修复后全量 pytest                            |      0 | 196 passed, 1 skipped                                                          |
| 修复文件 Ruff                                              |      0 | All checks passed                                                              |
| 修复后 YAML 加载                                           |      0 | config.yaml OK                                                                 |
| 修复后 `git diff --check`                                  |      0 | 仅 CRLF 转换提示                                                               |

## 三环境真实验收摘要

```text
dev_flow=passed test_flow=passed prod_flow=passed
cross_isolation=passed prod_five_entity_writes=passed
prod_transaction=passed prod_cleanup_zero_residue=passed
```

## 说明

- 精确 frozen 命令两次因用户 `uv.lock` 中固定镜像 URL 的 TLS EOF 失败。
- 为保留用户镜像改动，未修改锁文件；仅在本地虚拟环境用官方索引安装同一直接依赖，再用
  `--no-sync --frozen --python 3.10` 完成核心矩阵。
- 默认 MySQL 契约测试按设计跳过；prod 真实 MySQL 行为由三环境验收模块独立证明。
- 本轮人工检验修复未执行真实 API 自动化；真实 API 对话与连接测试证据来自用户人工输出，自动化使用 mock/fake，未产生额外模型费用。
