# Step 09 Security Review

## Scope

Reviewed source, tests, configuration, documentation, and project records for Step 9
acceptance. The review focused on secrets, runtime artifacts, default mock safety,
storage safety, logging redaction, deletion confirmation, user isolation, and future
tool boundaries.

## Findings and Fixes

### Fixed: distributed `.env` loading outside `ConfigManager`

- Severity: Medium
- Files: `src/core/chat_engine.py`, `scripts/init_db.py`
- Issue: `ChatEngineConfig.from_mapping()` and `scripts/init_db.py` previously called
  `load_dotenv()` directly, which weakened the Step 7 rule that `ConfigManager` is the
  unified configuration entry.
- Fix: `ChatEngineConfig.from_mapping()` now reads only already-loaded
  config/environment values. `scripts/init_db.py` now uses
  `ConfigManager(PROJECT_ROOT).load()`.

## Checks

| Check                           | Result           | Notes                                                                                                                         |
| ------------------------------- | ---------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Hardcoded real API key          | Passed           | No real `sk-...` style key found. `.env.example` contains empty placeholders only.                                            |
| `.env` tracked                  | Passed           | `.gitignore` covers `.env`; `git status --ignored` did not show `.env` tracked.                                               |
| Runtime data tracked            | Passed           | `data/`, `logs/`, DB files, and caches are ignored.                                                                           |
| Export files tracked            | Passed           | Exports live under ignored `data/users/.../exports/`.                                                                         |
| SQL parameterization            | Passed           | SQLite uses `?`; MySQL uses `%s`; no string-built SQL with user input found in storage writes/search.                         |
| Delete confirmation             | Passed           | `UserManager.delete_user()` and `SessionManager.delete_session()` require `confirm=True`; integration tests cover this.       |
| User isolation                  | Passed           | Storage and managers scope sessions/messages/private presets by user; integration tests cover userA/userB separation.         |
| Exceptions swallowed            | Passed with note | Broad exceptions are used only to log/re-wrap LLM failures, preserve user messages, or return controlled H2 candidate errors. |
| Infinite/blocking loops         | Passed with note | TUI `while True` loops have user exit paths; smoke does not enter TUI.                                                        |
| Unnecessary dependencies        | Passed           | No new dependency was added in Step 9.                                                                                        |
| Tests call real API             | Passed           | Default tests use mock/fake models; MySQL real integration is skipped unless `RUN_MYSQL_TESTS=true`.                          |
| Log leaks API key/password      | Passed           | `StructuredLogger` redacts key/password/secret-like fields; tests assert redaction.                                           |
| ToolRegistry dangerous tools    | Passed           | No default tools are registered; dangerous names are rejected.                                                                |
| `.gitignore` runtime protection | Passed           | `.env`, `data/`, `logs/`, and DB extensions are ignored.                                                                      |

## Residual Risks

- Real API mode is supported but intentionally not covered by default tests.
- Real MySQL integration depends on external infrastructure and is skipped unless
  explicitly enabled.
- TUI full manual interaction should still be manually exercised before production use.
