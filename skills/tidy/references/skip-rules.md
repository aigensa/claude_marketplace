# What tidy.sh keeps, and why

Scope: every git repo directly under `$TIDY_ROOT` (default `~/Documents/source/aigensa`). Local branches and linked worktrees only. Remotes are never changed.

## Repo-level skips (printed as SKIP)

- `no remote`: nothing to compare against.
- `no default branch`: no `origin/HEAD`, `origin/main`, or `origin/master`.

## Branches never touched (silent)

- `main`, `master`, `develop`, the default branch, and the branch checked out in the main clone.
- Unmerged branches: tip not in the default branch and no merged PR with the same head commit. This covers unpushed and in-progress work.
- A merged PR whose head commit differs from the local tip: local has commits the PR did not include.

## Branches skipped with a line

- `tip equals default (no own commits)`: a fresh branch with no work yet. Kept on purpose.
- `worktree locked`: `git worktree lock` was set. Unlock by hand if it should go.
- `worktree dirty (<path>)`: uncommitted or untracked files in the worktree. Commit, stash, or discard by hand first.

## Safety

- Worktree removal uses `git worktree remove` without `--force`, so git itself refuses dirty trees.
- Branch delete uses `-d`, which refuses unmerged branches. `-D` only for `pr-merged`, where GitHub confirms the merge.
- Live runs end with `git worktree prune` per repo.
