# Debug Round 02 TUI Interaction Experience Log

## Baseline

- Branch: `master`; HEAD: `6634f67`.
- Debug Round 01: `10b190f`; tag `debug-round01-tui-ascii-layout`.
- Only initial worktree change: user-owned `uv.lock` mirror/line-ending diff. It was not
  edited, restored, staged, or committed.

## Feedback and root causes

The three feedback classes were duplicate prompts, page lifecycle overlap, and duplicate
chat/token rendering. Screen renderers and `safe_prompt` both owned visible prompts;
help rendered inside chat without a clear/restore boundary; prompt-toolkit echo plus the
user bubble duplicated input; and both the stream renderer and app printed token
statistics.

## Repair

- Added a single prompt entry point and made primary screen footers the visible owner.
- Rendered startup status before the real user list query, with an explicit friendly
  failure state.
- Made chat header/history restoration bounded and help a standalone clear/restore page.
- Kept AI streaming in one renderer and persisted cumulative token output in the app
  only.
- Added two-stage history actions while retaining compound legacy commands.
- Removed current-session export from the main menu and added stable, deduplicated,
  strict multi-index/range parsing.
- Made Rich screen blocks literal so bracketed actions remain visible.

## Verification and fixes

The first focused run found Rich markup consuming bracketed commands and three lint
line-length issues. Screen blocks were changed to literal `Text` and long expressions
wrapped. The repeated focused run passed 42 tests and lint. Final smoke, full lint, and
full pytest passed: 111 passed, 1 skipped.

## Files and boundaries

Changed TUI orchestration/rendering, tests, README, traceability, and Debug Round 02
records only. Core/storage were not rewritten. No real API was called; no secrets or
environment contents were printed. Step 10 was not started.

## 3W1H

- What: repair TUI prompt, page, history, export, chat, and token interaction behavior.
- Why: terminal output had multiple owners and unstable page lifecycles.
- Who: TUI users and maintainers validating captured output.
- How: centralized input ownership, explicit screen transitions, one streaming renderer,
  and regression tests.

## Known risks

Custom model CRUD and persisted per-session preset switching require a broader
business/storage contract than this concentrated repair introduced; existing model
configuration remains config-backed and preset CRUD remains manager-backed.
