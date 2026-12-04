# Context detection

Run at session start. Output: repo name, or "generic".

1. `cwd` outside `~/Documents/source/aigensa`: generic. Skip context load and project lookup. Stop here.
2. Repo name, first match wins:
   1. Primary: `basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"`. Gives the main clone's name, also from a linked worktree in any folder (e.g. `claude_marketplace-worktrees/<branch>` -> `claude_marketplace`).
   2. Fallback (not a git repo, or the common dir is not `<repo>/.git`): `basename "$(git rev-parse --show-toplevel)"`, then strip one suffix: `-wt-*`, `-wt`, or `-worktrees`.
   3. Last resort: cwd folder name with the same suffix stripping.
3. State the repo name to the user in one line (session brief).
4. No name found: say so, act generic, ask the user.

Examples:
- `~/Documents/source/aigensa/observe` -> `observe`
- `~/Documents/source/aigensa/observe-wt-fix-x` -> `observe`
- `~/Documents/source/aigensa/claude_marketplace-worktrees/foo` -> `claude_marketplace`
- `~/Downloads/x` -> generic
