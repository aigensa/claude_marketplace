# tidy.sh output format

One line per event. First word is the type.

| Line | Meaning |
|---|---|
| `MODE dry-run` / `MODE live` | Run mode. Dry-run changes nothing. |
| `NOTE gh unavailable: squash-merge detection off` | `gh auth status` failed. Only ancestor-merged branches are found. |
| `WOULD-REMOVE worktree <path> (<why>)` | Dry-run: this worktree would be removed. |
| `WOULD-REMOVE branch <repo>/<branch> (<why>)` | Dry-run: this local branch would be deleted. |
| `REMOVED worktree <path> (<why>)` | Live: worktree removed (`git worktree remove`). |
| `REMOVED branch <repo>/<branch> (<why>)` | Live: local branch deleted. |
| `SKIP <repo>[/<branch>]: <reason>` | Left in place. Reasons in `skip-rules.md`. |
| `WARN <repo>: fetch failed, refs may be stale` | `git fetch --prune` failed. Results for that repo may be incomplete. |
| `ERROR <repo>/<branch>: <step>: <git message>` | A remove or delete failed. Counted in `errors`. |
| `SUMMARY removed=<n> skipped=<n> errors=<n>` | Last line. Exit code 0 only if `errors=0`. |

`<why>`:
- `merged`: branch tip is an ancestor of the default branch (`git branch -d`).
- `pr-merged`: a merged PR on GitHub has the same head commit (squash/rebase merge). Deleted with `git branch -D` because git cannot see the merge.

Dry-run prints no REMOVED lines, so its SUMMARY shows `removed=0`.
Count the WOULD-REMOVE lines instead.
