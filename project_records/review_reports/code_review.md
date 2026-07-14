# Step 09 Code Review

## Scope

Reviewed layered architecture, async boundaries, storage contracts, configuration,
logging, TUI boundaries, mock/real LLM separation, memory implementation, model
switching, and Step 8 future interfaces.

## Findings and Fixes

### Fixed: configuration entry inconsistency

- Severity: Medium
- Files: `src/core/chat_engine.py`, `scripts/init_db.py`
- Finding: Configuration loading was split between `ConfigManager`, direct
  `load_dotenv()`, and local YAML loading in `scripts/init_db.py`.
- Fix: `ChatEngineConfig` no longer calls `load_dotenv()` directly. `scripts/init_db.py`
  now uses `ConfigManager`.

## Review Checklist

| Area                                      | Result           | Notes                                                                             |
| ----------------------------------------- | ---------------- | --------------------------------------------------------------------------------- |
| Layering clear                            | Passed           | Core, storage, interface, models, and TUI remain separated.                       |
| Core does not depend on UI                | Passed           | Core imports models/storage/interface-adjacent logging only; no TUI import found. |
| Storage does not depend on TUI            | Passed           | Storage imports schemas and storage abstractions only.                            |
| TUI does not directly operate DB backends | Passed           | TUI tests scan for concrete backend imports.                                      |
| Async/await consistency                   | Passed           | Storage, managers, ChatEngine, and TUI prompt wrapper are async.                  |
| prompt_toolkit async input                | Passed           | `AsyncPrompt.ask()` uses `prompt_async`.                                          |
| Mock/real mode separation                 | Passed           | Mock is default test path; real mode requires explicit config/API key.            |
| LangChain Memory/message history          | Passed           | `SessionChatMessageHistory` extends `BaseChatMessageHistory`.                     |
| MySQLBackend not empty shell              | Passed           | Implements full storage contract; real connection tests are opt-in.               |
| ConfigManager unified config entry        | Passed after fix | Main and init_db now use `ConfigManager`; ChatEngine consumes config.             |
| StructuredLogger JSON/redaction           | Passed           | JSONL output and redaction covered by tests.                                      |
| Model switching persistence               | Passed           | Runtime engine and `Session.model_name` are both updated.                         |
| Naming clarity                            | Passed           | New Step 9 code uses explicit names.                                              |
| Comments                                  | Passed           | Comments are limited to non-obvious boundaries.                                   |
| ruff                                      | Passed           | `uv run ruff check .` passes.                                                     |
| pytest                                    | Passed           | `uv run pytest -q` passes.                                                        |

## Residual Risks

- Some historical docs/project records preserve early-stage wording, but README and
  traceability matrix now reflect current acceptance status.
- Manual TUI usability is not fully exercised by automated tests.
