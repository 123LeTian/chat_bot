# 最终提交准备质量输出

> 本文件只记录脱敏摘要，不包含真实环境变量、API Key、数据库密码或连接串。

| 检查                                                       | 结果                                          |
| ---------------------------------------------------------- | --------------------------------------------- |
| `.venv\Scripts\python.exe --version`                       | Python 3.10.20                                |
| `.venv\Scripts\python.exe -m pytest -q -rs`                | 219 passed，1 skipped                         |
| 唯一 skip                                                  | 真实 MySQL 可选集成测试默认关闭               |
| `.venv\Scripts\ruff.exe check .`                           | All checks passed                             |
| `.venv\Scripts\python.exe -m src.main --smoke`             | Smoke check passed                            |
| `git diff --check`                                         | 通过，仅 CRLF 转换提示                        |
| `UV_DEFAULT_INDEX=https://pypi.org/simple uv lock --check` | 66 packages，退出码 0                         |
| 跟踪 dotenv                                                | 仅 `.env.example` 与三套 `.env.{env}.example` |
| 跟踪秘密扫描                                               | 未发现真实秘密；仅模板和测试假值              |

## 范围说明

- 自动化未调用真实 LLM，不产生模型费用。
- 当前默认运行未连接真实 MySQL；真实 MySQL 行为由已有隔离专项与 REQ-001 验收记录覆盖。
- 供应商端旧凭据轮换需要用户在对应控制台完成，不能由本地测试代替。
