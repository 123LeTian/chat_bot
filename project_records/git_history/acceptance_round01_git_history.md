# Acceptance Round 01 Git History

## Pre-acceptance baseline

- Date: 2026-07-12 (Asia/Shanghai).
- Branch: `master`.
- HEAD: `bfde02c7967afa7230c03f8f9ceb379e91be14b0`.
- Latest commit: `bfde02c docs: record debug round07 git history`.
- Existing latest tag at HEAD: `debug-round07-interaction-reliability`.
- Pre-existing uncommitted user files:
  - `src/core/model_manager.py`
  - `tests/test_model_manager.py`
  - `uv.lock`

These baseline changes were not staged, committed, restored, overwritten, or
formatted by the acceptance round.

## Main acceptance commit

- Hash: `593167e4af0adf4e515b12e6c7863ccc29a1068c`.
- Message: `docs: record first-round acceptance review`.
- Files:
  - `project_records/prompts/acceptance_round01_prompt.md`
  - `project_records/session_logs/acceptance_round01_session_log.md`
  - `project_records/command_outputs/acceptance_round01_quality_output.md`
  - `project_records/review_reports/acceptance_round01_report.md`
- Verification recorded by the commit: smoke exit 0; Ruff exit 0; pytest exit 0
  with 168 passed and 1 skipped.
- Pre-commit staging verification contained exactly the four files above.

## Acceptance tag

- Name: `acceptance-round01-v1`.
- Type: annotated tag.
- Message: `First-round acceptance review`.
- Peeled target: `593167e4af0adf4e515b12e6c7863ccc29a1068c`.
- The tag remains on the main acceptance commit and is not moved to this history
  supplement.

## Git history supplement commit

- Message: `docs: record first-round acceptance git history`.
- File: `project_records/git_history/acceptance_round01_git_history.md` only.
- Final hash: the commit containing this file, resolved after commit with
  `git rev-parse HEAD` and reported in the acceptance handoff.

A Git commit cannot embed its own final hash: changing this file to insert that
hash would change the tree and therefore produce a different commit hash. The
post-commit hash is consequently recorded in the final handoff rather than
fabricated in this commit's content.

## Status comparison

Immediately after the main acceptance commit and before adding this history file:

```text
## master
 M src/core/model_manager.py
 M tests/test_model_manager.py
 M uv.lock
```

After the history supplement commit, the expected and subsequently verified status
retains exactly the same three baseline modifications and no acceptance-round
uncommitted files. It is not a clean worktree because the user's baseline changes
remain intentionally present.

## Why this file is separate

The main acceptance commit and annotated tag must be finalized before their stable
hash and tag target can be recorded. This history file therefore necessarily comes
after the main commit in a separate supplement commit, while the tag continues to
identify the reviewed acceptance snapshot.
