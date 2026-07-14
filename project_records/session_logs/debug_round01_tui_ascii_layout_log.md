# Debug Round 01 TUI ASCII Layout Session Log

## Step 9 baseline

- Branch: `master`.
- Starting HEAD: `93abc5c docs: record step09 git history`.
- Step 9 main commit: `25fc5714cc92f1adba6641a6f6360faaec2f0864`.
- Step 9 tag: `step09-final-review`.
- Starting worktree: clean.
- `.env`, `data/`, `logs/`, database files, and exports were not tracked.

## Goal and observed TUI issues

The existing TUI used Rich panels and tables with vertical borders, repeated full-page
output, mixed command parsing, and message bubbles. This round replaces that
presentation with horizontal ASCII hierarchy while preserving async managers, storage
boundaries, streaming, persistence, user isolation, search, export, and mock behavior.

## Design and changes

- `=` separates page-level sections; `-` separates content/actions.
- Menu choices use `[1]`, `[2]`, `[q]`; content uses indentation and blank lines.
- `screens.py` contains pure renderers and `widgets.py` keeps borderless compatibility
  renderers.
- `ScreenController` centralizes clear semantics; tests disable ANSI while checking
  clear calls.
- Menu pages clear before rendering; chat remains a continuous scrolling surface.
- Chat commands are parsed centrally and never sent to the LLM.
- New chat displays model step `1/2`, preset step `2/2`, and the selected model.
- Chat output uses `[ You ]` and `[ AI ]`, with in-place streaming instead of
  token-per-line output.
- Error messages remain friendly and do not display tracebacks or credentials.

## Modified files

- `src/ui/tui/app.py`, `chat_view.py`, `menu_view.py`, `widgets.py`, `__init__.py`
- `src/ui/tui/commands.py`, `router.py`, `screens.py`
- `tests/test_tui_logic.py`
- `docs/requirements_traceability_matrix.md`
- Debug Round 01 prompt, session log, quality output, and Git history records

## Failures and fixes

- The configured Tsinghua uv mirror repeatedly failed with TLS EOF. Quality commands
  were rerun with temporary `UV_DEFAULT_INDEX=https://pypi.org/simple`; project
  configuration was not changed.
- Renderer expectations from the prior bordered UI were updated to assert the horizontal
  ASCII contract.
- Ruff line-length/import findings were fixed before the final quality run.

## Known risks

- Exact emoji width and wrapping vary by terminal; text labels remain the primary
  information source.
- Real interactive behavior should still receive a manual check in a 60-column Windows
  terminal.
- No Step 10 or WebUI implementation was started.

## 3W1H

| Item | Explanation                                                                                                                              |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| What | A borderless TUI information architecture based on horizontal separators, compact menus, explicit page transitions, and continuous chat. |
| Why  | It prevents stacked full pages and reduces visual noise while retaining navigational context.                                            |
| Who  | Terminal users, maintainers, reviewers, and learners testing the async chat workflow.                                                    |
| How  | Pure render functions, centralized command/screen control, existing managers and engine boundaries, and mock-safe regression tests.      |
