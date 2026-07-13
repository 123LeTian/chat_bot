# langchain-chat

`langchain-chat` is a teaching-oriented async Python project for a multi-turn
LangChain chat application. It currently provides a TUI workflow, pluggable
storage backends, mock-safe LLM execution, session search/export/statistics,
structured JSON logging, and reserved extension interfaces for future features.

## Feature List

- Multi-user management with user data isolation.
- Session creation, loading, renaming, deletion with confirmation, and automatic first-message title generation.
- Preset management for built-in and user-private system prompts.
- LangChain message-history integration via `BaseChatMessageHistory`.
- Streaming chat responses through LangChain-style `astream`.
- Mock LLM mode for tests and teaching without API keys.
- Runtime model switching with `Session.model_name` persistence and preserved history.
- Single-owner TUI prompts, two-stage history actions, standalone chat help, and batch history export selection.
- SQLite, file, and MySQL storage backend implementations.
- Search across the current user's historical messages.
- Markdown export under `data/users/{username}/exports/`.
- Token statistics for each turn and accumulated sessions.
- JSON structured logging with sensitive-field redaction.
- H1/H3/H4/H5 future extension interfaces and opt-in real multi-model comparison for H2.

## Tech Stack

- Python 3.10+
- uv
- asyncio
- LangChain, langchain-core, langchain-openai
- aiosqlite, aiomysql
- rich, prompt_toolkit
- pydantic, pydantic-settings, python-dotenv, pyyaml
- pytest, pytest-asyncio
- ruff

No Web framework, OCR/image-recognition dependency, speech-recognition dependency, or large Agent framework is included.

## Directory Structure

```text
config/                  Runtime-safe YAML configuration
docs/                    Architecture, plan, traceability, future extension docs
project_records/         Prompts, session logs, command outputs, review reports, git history
scripts/                 Utility scripts such as init_db
src/core/                Business managers, ChatEngine, config/logging/model compare
src/interface/           UI and future extension protocols
src/models/              Pydantic schemas and DTOs
src/storage/             Storage contracts and SQLite/File/MySQL backends
src/ui/tui/              TUI implementation
src/ui/web/              Reserved WebUI package boundary only
tests/                   Unit and integration tests
```

Runtime data is intentionally excluded from Git:

- `.env`, `.env.dev`, `.env.test`, `.env.prod`
- `data/`
- `logs/`
- `*.db`, `*.sqlite`, `*.sqlite3`

## Install uv

Install uv using the official instructions for your platform, then verify:

```bash
uv --version
```

## Install Dependencies

```bash
uv sync
```

If a local package mirror fails, you can temporarily use the official index for the current shell:

```powershell
$env:UV_DEFAULT_INDEX='https://pypi.org/simple'
```

## Select an Environment

`APP_ENV` accepts exactly `dev`, `test`, or `prod`; when it is absent the safe
application default is `dev`. Configuration precedence is:

```text
safe code defaults < config.yaml < config.{APP_ENV}.yaml
  < .env.{APP_ENV} < process environment
```

PowerShell:

```powershell
$env:APP_ENV = 'dev'
Copy-Item .env.dev.example .env.dev
uv run python -m src.main
```

POSIX-compatible shell:

```bash
export APP_ENV=test
cp .env.test.example .env.test
uv run python -m src.main
```

Use only the selected `.env.{APP_ENV}` for local secrets. Process variables
override that file. Never commit a real environment file. Default tests and
mock mode do not require a real API key. Production startup fails unless all
required MySQL settings are supplied; acceptance must use an isolated,
non-production MySQL instance.

Important variables:

- `MOCK_MODE=true` for local mock execution.
- `API_KEY` only for opt-in real LLM use.
- `API_BASE_URL` for OpenAI-compatible providers.
- `MODEL_NAME` to override the default model.
- `MYSQL_*` for optional MySQL runs.

## Initialize Database

For the default SQLite backend:

```bash
uv run python scripts/init_db.py
```

SQLite files are created under `data/` and must not be committed.

## Start TUI

```bash
uv run python -m src.main
```

The main menu includes **Multi-model comparison**. Select at least two configured models, then
enter one prompt. The requests run concurrently and the result page shows each model's output,
latency, token usage, and isolated error. This action can incur charges from every selected
provider and is never triggered by default tests.

Smoke check only verifies scaffold/config presence and never enters the interactive UI or calls a real API:

```bash
uv run python -m src.main --smoke
```

## Mock Mode

The project is designed to run tests and teaching flows without real credentials:

```bash
MOCK_MODE=true uv run pytest -q
```

On PowerShell:

```powershell
$env:MOCK_MODE='true'
uv run pytest -q
```

## Test and Lint

```bash
uv run python -m src.main --smoke
uv run ruff check .
uv run pytest -q
```

Default pytest uses mock/fake paths and must not call real LLM APIs.

Optional real MySQL integration is disabled by default. Enable it only when a real test database is configured:

```powershell
$env:RUN_MYSQL_TESTS='true'
uv run pytest tests/test_storage.py -q
```

Run the isolated three-environment acceptance utility from the project root as
a module:

```powershell
uv run python -m scripts.verify_multi_environment
```

It uses the reserved `requirement_change_round02_` marker, validates two-turn
mock chat flows in dev/test/prod, checks real MySQL writes and rollback, and
removes only the users created by its own run.

## Export

Markdown exports are created by `SessionManager.export_session_markdown()` under:

```text
data/users/{username}/exports/
```

Exported files are runtime artifacts and must not be committed.

## H1-H5 Current Status

- H1 WebUI: Interface Reserved. `UIProtocol` is the boundary; no Web framework or page implementation exists.
- H2 multi-model comparison: Implemented. The TUI explicitly selects configured models and `ModelCompareService` calls them concurrently with `asyncio.gather`; default tests use fake/mock clients and never call real APIs.
- H3 multimodal upload: Interface Reserved. DTOs and a NotImplemented stub exist; no OCR/image recognition is implemented.
- H4 speech input/output: Interface Reserved. Protocols and NotImplemented stubs exist; no speech processing dependency is implemented.
- H5 Tool Calling: Interface Reserved / Basic Registry Implemented. The registry can register and list safe tool metadata only; no dangerous default tools or execution path exists.

## project_records

Each step records:

- Original prompts
- Session logs
- Command outputs
- Review reports
- Git history metadata

This keeps the project auditable and suitable for teaching phased development.

## Gitee Submission Notes

Before pushing to Gitee:

```bash
git status --short --branch
git status --ignored
git log --oneline --decorate --graph --all
git tag
```

Confirm `.env`, `data/`, `logs/`, database files, and exports are not tracked.

## FAQ

**Do tests call real APIs?**
No. Default tests use mock/fake models and local temporary storage.

**Can I use a real OpenAI-compatible provider?**
Yes, but only by explicitly configuring `.env` and disabling mock mode. This is not part of default tests.

**Is WebUI implemented?**
No. H1 is an interface reservation only.

**Are multimodal, speech, and real tool calling implemented?**
No. H3/H4/H5 are reserved boundaries, with H5 providing only a safe metadata registry.

**Why is MySQL skipped by default?**
Real MySQL integration requires external service configuration. It runs only when `RUN_MYSQL_TESTS=true`.

## Teaching 3W1H

| Topic | Description |
|---|---|
| What | An async LangChain chat teaching project with TUI, storage, mock LLM, search/export/statistics/logging, and future extension boundaries. |
| Why | It demonstrates phased architecture, safe defaults, testable async design, and audit-friendly records. |
| Who | Students and maintainers learning LangChain, async Python, layered design, and practical project governance. |
| How | Each step adds scoped functionality, tests it with mock-safe paths, records quality outputs, and commits with tags. |
# Debug Round 03 interaction notes

The TUI model-management page supports persisted custom model metadata, built-in read-only definitions, per-user defaults, and safe connection tests. API keys are never saved: configure only the environment-variable name on a model definition and provide its value through the process environment.

Chat `/model` and `/preset` switches preserve message history and persist the new session state. `/preset` supports selecting “no preset”. `/help` commands propagate `/menu` and `/quit` to the application router.

Additional chat commands:

- `/delete` deletes the current session and all its messages after typing uppercase `DELETE`.
- `/stats` shows persisted prompt, completion, and total token usage for the current session.

The startup banner displays the active environment and storage backend without showing API keys or
database credentials.
