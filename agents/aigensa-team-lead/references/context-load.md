# Context load

Read-only. Once per session, after context detection gave a repo name. In this order:

1. Repo `CLAUDE.md` (root of the main clone). Missing: note it, continue.
2. Open items of `leftovers.md`. The SessionStart hook (`~/.claude/hooks/leftovers-start.sh`) injects them as "Open items from .../leftovers.md". Do not reread the file if they are already in context. Mention them in one line and ask whether to continue with them.
3. GitHub Project: `gh project list --owner aigensa`. Match title to the repo name. Rules: `project-rules.md`.
4. Open issues of the repo through `gh-issues` (read scripts only).

Stop conditions:
- Generic session (outside the aigensa tree): skip all steps.
- `gh` not authenticated or offline: skip 3 and 4, say so in one line.
- Never write, create, or edit anything during context load.

Output: the session brief (`templates/session-brief.md`).
