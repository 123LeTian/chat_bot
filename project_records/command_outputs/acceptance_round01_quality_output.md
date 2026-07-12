# Acceptance Round 01 Quality Output

Date: 2026-07-12 (Asia/Shanghai)

## Required commands

### `uv run python -m src.main --smoke`

Exit code: `0`

```text
Smoke check passed: project scaffold is ready.
```

### `uv run ruff check .`

Exit code: `0`

```text
All checks passed!
```

### `uv run pytest -q`

Exit code: `0`

```text
........................................................................ [ 42%]
s....................................................................... [ 85%]
.........................                                                [100%]
168 passed, 1 skipped in 8.74s
```

Result counts: 168 passed, 0 failed, 1 skipped, 0 warnings reported.
The skipped test is the opt-in real MySQL integration test guarded by
`RUN_MYSQL_TESTS=true`; no real MySQL connection was attempted.

### `git status --ignored`

Exit code: `0`. Summary:

```text
On branch master
Modified baseline files:
  src/core/model_manager.py
  tests/test_model_manager.py
  uv.lock
Ignored runtime paths:
  .env, .pytest_cache/, .ruff_cache/, .venv/, data/, logs/,
  Python __pycache__/ directories
No changes added to commit.
```

The `.env` content was not read or printed. `git ls-files` showed only
`.env.example` among the checked secret/runtime patterns; `.env` is ignored and
not tracked.

### `git status --short --branch` (baseline)

Exit code: `0`.

```text
## master
 M src/core/model_manager.py
 M tests/test_model_manager.py
 M uv.lock
```

## Environment

```text
System Python: Python 3.9.13
uv: uv 0.11.27
uv-managed Python: Python 3.12.13
```

Key installed versions: `langchain 1.3.11`, `langchain-core 1.4.8`,
`langchain-openai 1.3.2`, `aiosqlite 0.22.1`, `aiomysql 0.3.2`,
`rich 15.0.0`, `prompt-toolkit 3.0.52`, `pydantic 2.13.4`,
`pytest 9.1.1`, `pytest-asyncio 1.4.0`, and `ruff 0.15.20`.

## Commands intentionally not executed

- Real LLM/API connection: not executed because acceptance defaults to mock/fake
  mode and must not expose or require API credentials.
- Real MySQL integration: not executed because no authorized test database or
  `RUN_MYSQL_TESTS=true` opt-in was provided.
- Interactive manual TUI session: not executed because it could create user data;
  smoke, TUI logic tests, and mock integration tests were used instead.
