---
name: tidy
description: Manual cleanup, run only via /tidy. Removes merged local branches and merged linked worktrees under ~/Documents/source/aigensa. Skips dirty, locked, or unpushed work. Not for remote deletes.
disable-model-invocation: true
allowed-tools:
  - Bash
  - Read
---

# Purpose

Delete merged local branches and merged linked worktrees. Report the result.
Script: `scripts/tidy.sh`, path relative to this skill's directory (`<skill-dir>`). Root: `$TIDY_ROOT`, default `~/Documents/source/aigensa`.

# References

- Read `references/report-format.md` when reading script output or writing the report.
- Read `references/skip-rules.md` when the owner asks why an item was skipped or kept.
- Use `templates/tidy-report.md` for every report to the owner.

# Workflow

1. Run `bash <skill-dir>/scripts/tidy.sh --dry-run`. Show the WOULD-REMOVE, SKIP, WARN, ERROR lines and the SUMMARY line.
2. Nothing to remove: stop.
3. Ask the owner to approve the live run. No approval: stop.
4. On approval run `bash <skill-dir>/scripts/tidy.sh`.
5. Report with `templates/tidy-report.md`: REMOVED, SKIP, WARN, ERROR lines and the SUMMARY line.

# Validation

1. After a live run, run `git -C <repo> worktree list` for each repo with REMOVED lines.
2. Check removed paths are gone and SKIP paths still exist.
3. Name every ERROR line. Do not hide failures.

# Exceptions

- Never use `--force`, `git push`, or remote deletes.
- Never edit repo files. Never run other git commands that change state.
- Script exit code non-zero: report the ERROR lines and stop.
