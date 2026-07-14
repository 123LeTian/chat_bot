# REQ-001 Quality Output

日期：2026-07-13。输出仅记录结果和脱敏配置状态。

| 命令/验证                                         |  退出码 | 结果                                                                                           |
| ------------------------------------------------- | ------: | ---------------------------------------------------------------------------------------------- |
| `uv run python -m src.main --smoke`               |       0 | scaffold smoke passed                                                                          |
| `uv run pytest -q tests/test_config_logging.py`   |       0 | 13 passed                                                                                      |
| `uv run pytest -q tests/test_integration_flow.py` |       0 | 6 passed                                                                                       |
| `uv run ruff check .`                             |       0 | all checks passed                                                                              |
| `uv run pytest -q`                                |       0 | 180 passed, 1 skipped                                                                          |
| `git diff --check`                                |       0 | no whitespace errors; only Git line-ending notices                                             |
| dev/test SQLite cross-isolation                   |       0 | distinct files; each unique user visible only in its own database                              |
| Docker Desktop                                    |       0 | 4.81.0 installed under `D:\tools\Docker`; engine 29.6.1 ready                                  |
| Dedicated MySQL container attempt 1               | nonzero | local random-number API and credential helper PATH compatibility failure; no container created |
| Dedicated MySQL container attempt 2               | nonzero | `mysql:8.4` image request failed with Docker Hub TLS handshake timeout; no container created   |
| `.env.prod` ignore check                          |       0 | ignored; random test secret was not printed or tracked                                         |

后续网络恢复后的最终验收：

| 命令/验证                                           | 退出码 | 结果                                                                                 |
| --------------------------------------------------- | -----: | ------------------------------------------------------------------------------------ |
| `docker pull mysql:8.4`                             |      0 | digest `sha256:c831a0f11348d402b43d77453e17d770be2eef356615a2823fe0f5a0d6c8b9af`     |
| `uv run python -m scripts.verify_multi_environment` |      0 | dev/test/prod flow、cross isolation、prod transaction、prod zero-residue 全部 passed |
| `uv run python -m src.main --smoke`                 |      0 | passed                                                                               |
| `uv run pytest -q tests/test_config_logging.py`     |      0 | 13 passed                                                                            |
| `uv run pytest -q tests/test_integration_flow.py`   |      0 | 6 passed                                                                             |
| `uv run ruff check .`                               |      0 | all checks passed                                                                    |
| `uv run pytest -q`                                  |      0 | 180 passed, 1 skipped                                                                |
| `git diff --check`                                  |      0 | no whitespace errors; line-ending notices only                                       |

prod MySQL core smoke used the real isolated MySQL container; only the LLM was
controlled mock. The script confirmed transaction rollback, dedicated database location,
three-environment isolation and prefix cleanup with zero residue.
