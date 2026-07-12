# First-Round Requirements Acceptance Report

Date: 2026-07-12

## Conclusion

Overall conclusion: **conditionally passed** (`有条件通过`).

Recommendation: do **not** declare v1.1 fully accepted or enter an unrestricted
next phase until A3 synchronous logging I/O is corrected and reverified. Planning
for the next phase may proceed in parallel. Real LLM and MySQL deployment readiness
remain unverified external-environment items.

Functional requirement count: 32 total; 31 passed, 1 partially passed, 0 failed,
0 blocked, 0 not applicable. External validation blocks are listed separately and
are not double-counted as functional requirements.

Severity count: P0 0, P1 0, P2 2, P3 2.

## Findings

### P2 - A3 synchronous logging blocks the event loop

- Behavior: async core workflows call `StructuredLogger.log_event()`, which invokes
  synchronous `mkdir`, `Path.open`, and `write` operations.
- Expected: all file I/O must cross an asynchronous boundary.
- Evidence: `src/core/logging_manager.py:38-67`; calls from
  `src/core/chat_engine.py:297-315` and session/user managers.
- Impact: logging can stall the event loop on slow or contended filesystems; A3 is
  not fully satisfied even though ordinary tests pass.
- Recommendation: use an async queue/writer or `asyncio.to_thread`, then add a test
  proving business coroutines do not perform direct filesystem writes.

### P2 - Real MySQL behavior is not validated

- Behavior: the backend is concrete and contract-complete, but its integration test
  is skipped unless `RUN_MYSQL_TESTS=true` and external connection variables exist.
- Expected: deployment claims for the enterprise backend should have a repeatable
  integration run covering schema creation, CRUD, isolation, cascades, transactions,
  and resource closure.
- Evidence: `src/storage/mysql_backend.py:43-476`,
  `tests/test_storage.py:246-263`; pytest reported one skipped test.
- Impact: SQL/dialect/transaction defects can remain undetected in the real backend.
- Recommendation: run the opt-in suite against an isolated disposable MySQL service.

### P3 - Traceability documentation overstates A3

- Behavior: `docs/requirements_traceability_matrix.md` marks A3 as tested without
  disclosing synchronous log I/O.
- Expected: documentation must distinguish implementation, coverage, and actual
  validation.
- Evidence: matrix A3 entry versus `src/core/logging_manager.py:62-67`.
- Impact: readers can infer full async compliance from a green test label.
- Recommendation: update the matrix only in a later documentation/fix round.

### P3 - Teaching-process evidence is incomplete

- Behavior: Chinese comments and extensive step records exist, but consistent 3W1H
  explanations and per-step confirmation evidence are not uniformly demonstrable
  from the repository.
- Expected: v1.1 line 21 requires 3W1H teaching, detailed Chinese comments, and
  confirmation at every step.
- Evidence: `docs/需求说明文档.md:21`; mixed coverage across source and records.
- Impact: low runtime risk, but the teaching deliverable is not fully auditable.
- Recommendation: define objective 3W1H evidence criteria and audit future steps.

## A-H Traceability

| ID | Requirement summary | Implementation | Test/verification | Status | Evidence or gap |
|---|---|---|---|---|---|
| A1 | LangChain multi-turn memory/history | `src/core/chat_engine.py:73` | `tests/test_chat_engine.py`, integration suite | 通过 | Real `BaseChatMessageHistory`; persisted messages converted and loaded. |
| A2 | Token streaming via `astream` | `src/core/chat_engine.py:145`, `src/ui/tui/chat_view.py:48` | chat/TUI/integration tests | 通过 | Async chunk and done events tested. |
| A3 | End-to-end async | core/storage/TUI | full suite plus static review | 部分通过 | DB, input, exports mostly async; logger file I/O is synchronous at `logging_manager.py:62`. |
| A4 | Configurable OpenAI-compatible LLM | `src/core/chat_engine.py:322`, `src/core/config_manager.py:100` | config/client-factory tests | 通过 | Construction/config tested with fakes; real provider not called. |
| A5 | In-session model switch with history | `src/core/session_manager.py:129`, `src/core/chat_engine.py:198` | session/chat/TUI tests | 通过 | Model persists and history survives; atomic failure path covered. |
| B1 | Create unique user | `src/core/user_manager.py:48` | user/storage/integration tests | 通过 | Manager and storage uniqueness verified. |
| B2 | Runtime user switch | `src/core/user_manager.py:65`, `src/ui/tui/app.py:1267` | user/TUI tests | 通过 | Current-user context synchronized. |
| B3 | Confirmed cascading user delete | `src/core/user_manager.py:74` | user/storage/integration tests | 通过 | Confirmation and associated-data deletion covered. |
| B4 | User isolation | managers and all storage backends | storage/preset/session/integration tests | 通过 | Cross-user sessions, messages and presets rejected/hidden. |
| C1 | New unique session | `src/core/session_manager.py:89`, `src/models/schemas.py:55` | schema/session tests | 通过 | UUID default and new context path tested. |
| C2 | Load and continue history | `src/core/session_manager.py:107`, `src/core/chat_engine.py:86` | session/chat/integration tests | 通过 | Persisted LangChain history reload tested. |
| C3 | Session list metadata | `src/core/session_manager.py:117`, `src/ui/tui/widgets.py:24` | session/TUI tests | 通过 | User-scoped metadata rendering covered. |
| C4 | Auto/manual rename | `src/core/session_manager.py:125`, `:178` | session/storage tests | 通过 | Manual and first-message title paths tested. |
| C5 | Confirmed session/message delete | `src/core/session_manager.py:146` | session/integration tests | 通过 | Confirmation plus cascade verified. |
| C6 | Automatic crash-resilient save | `src/core/session_manager.py:153`, `:184` | failure and integration tests | 通过 | Human saved before LLM; AI saved after completed stream. |
| C7 | First 30-character title | `src/core/session_manager.py:179` | boundary tests in session suite | 通过 | First-human-message and length behavior verified. |
| D1 | Shared built-in presets | `src/core/preset_manager.py:43`, `config/presets.yaml` | preset/integration tests | 通过 | Idempotent initialization and updates tested. |
| D2 | Isolated custom preset CRUD | `src/core/preset_manager.py:84` | preset/integration tests | 通过 | CRUD, ownership, built-in protection covered. |
| D3 | Preset or none on session | `src/core/session_manager.py:89`, `:135` | session/TUI tests | 通过 | Optional persisted preset selection tested. |
| D4 | TUI preset management | `src/ui/tui/app.py:1222` | TUI routing/form tests | 通过 | List/create/edit/delete paths have automated UI logic evidence. |
| E1 | User-scoped search with session | `src/core/session_manager.py:256` | session/integration/TUI tests | 通过 | Results are scoped and enriched with session data. |
| E2 | Turn and cumulative tokens | `src/core/chat_engine.py:246`, `src/core/session_manager.py:272` | chat/session/integration tests | 通过 | Parsing, display, and accumulation covered; built-in mock intentionally reports zero. |
| F1 | Complete Markdown export | `src/core/session_manager.py:304` | session/integration tests | 通过 | Metadata, messages and token content checked. |
| F2 | User export path/title/date | `src/core/session_manager.py:304` | path/isolation tests | 通过 | Username directory and filename/date assertions exist. |
| G1 | Configurable timeout/retry | `src/core/chat_engine.py:272`, `config.yaml` | fake timeout success/failure tests | 通过 | Retry count and terminal failure covered. |
| G2 | Redacted JSON logging | `src/core/logging_manager.py:22` | config/logging/integration tests | 通过 | JSONL and nested sensitive-field redaction tested; async gap belongs to A3. |
| G3 | Unified env/YAML config | `src/core/config_manager.py:76`, `src/main.py:77` | config/integration tests | 通过 | Central entry and env overrides tested. |
| H1 | Shared Web/TUI UI protocol | `src/interface/ui_protocol.py:9` | future-interface/TUI tests | 通过 | Interface reservation only, as required. |
| H2 | Parallel model comparison stub | `src/core/model_compare.py:17`, `src/models/schemas.py:119` | `tests/test_model_compare_stub.py` | 通过 | Mock-only gather, result structures, failure isolation; not real APIs. |
| H3 | Multimodal protocol | `src/interface/multimodal_protocol.py:9` | future-interface tests | 通过 | Interface/data reservation only. |
| H4 | Audio protocols | `src/interface/audio_protocol.py:9` | future-interface tests | 通过 | STT/TTS interface reservation only. |
| H5 | Tool/Agent protocol | `src/interface/tool_protocol.py:9` | future-interface tests | 通过 | Safe interface/registry reservation, no execution claim. |

## Independent Checks

| Area | Result | Evidence / limitation |
|---|---|---|
| Architecture | 通过 | Core depends on abstractions, not UI; TUI has no concrete backend imports. |
| Storage abstraction | 部分通过 | Interface/factory and three implementations exist; SQLite/File tested locally, real MySQL blocked. |
| Models/entities | 通过 | Required fields at `src/models/schemas.py:39-106`; relations represented in storage schemas. |
| Directory/module responsibilities | 通过 | `src/core`, `models`, `storage`, `interface`, and `ui` boundaries present and smoke-importable. |
| Dependencies | 通过 | uv Python 3.12.13; exact LangChain 1.3.11/core 1.4.8/openai 1.3.2 installed. |
| TUI/runtime | 部分通过 | Smoke and extensive TUI logic tests pass; no manual interactive acceptance in this run. |
| Security | 通过 | `.env` ignored/untracked, redaction tests pass, no secret values persisted in model JSON. |
| Teaching requirement | 部分通过 | Chinese documentation/comments exist; uniform 3W1H/confirmation evidence is incomplete. |
| README/matrix accuracy | 部分通过 | H reservations are described accurately; A3 is overstated as fully tested. |

## Automated Results

| Command | Exit | Result |
|---|---:|---|
| `uv run python -m src.main --smoke` | 0 | Smoke passed. |
| `uv run ruff check .` | 0 | All checks passed. |
| `uv run pytest -q` | 0 | 168 passed, 1 skipped, 0 failed. |
| `git status --ignored` | 0 | Baseline changes and ignored runtime files recorded. |
| `git status --short --branch` | 0 | Baseline initially contained exactly three modified files. |

No real API was called and no real MySQL database was connected. The real MySQL
test is the one skipped test. No acceptance records were created in user data.

## Coverage Gaps, Ambiguity, Blocks, Risks

- No real LLM streaming, provider authentication, rate-limit, or provider token
  metadata validation was performed; this is an environment block.
- No real MySQL schema/CRUD/transaction/cascade validation was performed; this is
  an environment block.
- Manual terminal rendering and interactive usability were not exercised.
- No dedicated test asserts that logging file I/O leaves the event-loop thread.
- H2 wording says it “must be implemented after basics,” while section H says
  current phase defines interfaces only. The repository implements a mock/stub
  concurrency service, structures, isolation, and tests. Under this round's explicit
  H2 rule that is sufficient and the ambiguity does not change the conclusion.
- Baseline user modifications affect model-secret migration and lockfile indexes;
  they were included in tests but not reviewed as acceptance-authored changes.

## Remediation and Reverification

1. P2: move structured log writes off the event loop and add an async-boundary test.
2. P2: run the existing opt-in MySQL integration test against a disposable database;
   expand it to full backend contract parity if needed.
3. P3: after fixes, update the traceability matrix to disclose code/test/runtime
   evidence separately and correct A3.
4. P3: define auditable 3W1H and confirmation artifacts for future teaching steps.
5. Re-run `uv run python -m src.main --smoke`, `uv run ruff check .`, and
   `uv run pytest -q`; require zero failures and review any skips.
6. Perform an isolated manual TUI pass in mock mode, then optional real-provider and
   MySQL checks only with explicitly provisioned test credentials and data.
