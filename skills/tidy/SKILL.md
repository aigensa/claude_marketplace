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
Self-contained: the script is embedded below between the `tidy.sh:begin` and `tidy.sh:end` markers. Root: `$TIDY_ROOT`, default `~/Documents/source/aigensa`.

Run it straight from this file through process substitution (keeps stdin free) (`<skill-file>` = absolute path of this SKILL.md). Do not retype the script:

```bash
bash <(awk '/^<!-- tidy.sh:begin -->$/{f=1;next} /^<!-- tidy.sh:end -->$/{f=0} f && !/^```/' <skill-file>) --dry-run
```

Live run: same command without `--dry-run`.

# Workflow

1. Run the dry-run command. Show the WOULD-REMOVE, SKIP, WARN, ERROR lines and the SUMMARY line.
2. Nothing to remove: stop.
3. Ask the owner to approve the live run. No approval: stop.
4. On approval run the live command.
5. Report REMOVED, SKIP, WARN, ERROR lines and the SUMMARY line.

# Validation

1. After a live run, run `git -C <repo> worktree list` for each repo with REMOVED lines.
2. Check removed paths are gone and SKIP paths still exist.
3. Name every ERROR line. Do not hide failures.

# Exceptions

- Never use `--force`, `git push`, or remote deletes.
- Never edit repo files. Never run other git commands that change state.
- Script exit code non-zero: report the ERROR lines and stop.

# Script

<!-- tidy.sh:begin -->
```bash
#!/usr/bin/env bash
# tidy.sh [--dry-run] — remove merged local branches + merged linked worktrees.
set -uo pipefail
ROOT="${TIDY_ROOT:-$HOME/Documents/source/aigensa}"
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1
HAVE_GH=0; gh auth status >/dev/null 2>&1 && HAVE_GH=1
ERR=0; REMOVED=0; SKIPPED=0
say() { printf '%s\n' "$*"; }
[ $DRY -eq 1 ] && say "MODE dry-run" || say "MODE live"
[ $HAVE_GH -eq 0 ] && say "NOTE gh unavailable: squash-merge detection off"

for repo in "$ROOT"/*/; do
  repo="${repo%/}"; name="$(basename "$repo")"
  [ -d "$repo/.git" ] || continue
  git -C "$repo" remote | grep -q . || { say "SKIP $name: no remote"; continue; }
  git -C "$repo" fetch --prune --quiet 2>/dev/null || say "WARN $name: fetch failed, refs may be stale"
  def="$(git -C "$repo" symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null)"
  if [ -z "$def" ]; then
    for c in origin/main origin/master; do
      git -C "$repo" rev-parse --verify -q "$c" >/dev/null && { def="$c"; break; }
    done
  fi
  [ -n "$def" ] || { say "SKIP $name: no default branch"; continue; }
  deftip="$(git -C "$repo" rev-parse "$def")"
  cur="$(git -C "$repo" symbolic-ref --short -q HEAD || true)"
  slug="$(git -C "$repo" remote get-url origin 2>/dev/null | sed -E 's#(git@|https://)github.com[:/]##; s#\.git$##')"

  # branch -> worktree path (non-main) and lock state
  WTF="$(mktemp)"  # lines: branch<TAB>path<TAB>locked(0/1)
  p=""; b=""; lk=0
  while IFS= read -r line; do
    case "$line" in
      "worktree "*) p="${line#worktree }"; b=""; lk=0 ;;
      "branch refs/heads/"*) b="${line#branch refs/heads/}" ;;
      "locked"*) lk=1 ;;
      "") [ -n "$b" ] && [ "$p" != "$repo" ] && printf '%s\t%s\t%s\n' "$b" "$p" "$lk" >>"$WTF"; p=""; b=""; lk=0 ;;
    esac
  done < <(git -C "$repo" worktree list --porcelain; echo)

  while IFS= read -r br; do
    case "$br" in main|master|develop) continue ;; esac
    [ "$br" = "${def#origin/}" ] && continue
    [ "$br" = "$cur" ] && continue
    tip="$(git -C "$repo" rev-parse "refs/heads/$br")"
    force=0; why=""
    if [ "$tip" = "$deftip" ]; then
      say "SKIP $name/$br: tip equals default (no own commits)"; SKIPPED=$((SKIPPED+1)); continue
    elif git -C "$repo" merge-base --is-ancestor "$tip" "$def"; then
      why="merged"
    elif [ $HAVE_GH -eq 1 ] && [ -n "$slug" ]; then
      oid="$(gh pr list -R "$slug" --head "$br" --state merged --json headRefOid -q '.[0].headRefOid' 2>/dev/null)"
      if [ -n "$oid" ] && [ "$oid" = "$tip" ]; then why="pr-merged"; force=1; else continue; fi
    else
      continue
    fi
    wt=""; wlk=0
    row="$(awk -F'\t' -v b="$br" '$1==b{print $2 "\t" $3; exit}' "$WTF")"
    [ -n "$row" ] && { wt="${row%%$'\t'*}"; wlk="${row##*$'\t'}"; }
    if [ -n "$wt" ]; then
      if [ "$wlk" = "1" ]; then say "SKIP $name/$br: worktree locked"; SKIPPED=$((SKIPPED+1)); continue; fi
      if [ -n "$(git -C "$wt" status --porcelain 2>/dev/null)" ]; then
        say "SKIP $name/$br: worktree dirty ($wt)"; SKIPPED=$((SKIPPED+1)); continue
      fi
      if [ $DRY -eq 1 ]; then say "WOULD-REMOVE worktree $wt ($why)"
      elif git -C "$repo" worktree remove "$wt" 2>/tmp/tidy.err; then say "REMOVED worktree $wt ($why)"; REMOVED=$((REMOVED+1))
      else say "ERROR $name/$br: worktree remove: $(head -1 /tmp/tidy.err)"; ERR=$((ERR+1)); continue; fi
    fi
    flag="-d"; [ $force -eq 1 ] && flag="-D"
    if [ $DRY -eq 1 ]; then say "WOULD-REMOVE branch $name/$br ($why)"
    elif git -C "$repo" branch $flag "$br" >/dev/null 2>/tmp/tidy.err; then say "REMOVED branch $name/$br ($why)"; REMOVED=$((REMOVED+1))
    else say "ERROR $name/$br: branch delete: $(head -1 /tmp/tidy.err)"; ERR=$((ERR+1)); fi
  done < <(git -C "$repo" for-each-ref --format='%(refname:short)' refs/heads)
  [ $DRY -eq 0 ] && git -C "$repo" worktree prune
  rm -f "$WTF"
done
say "SUMMARY removed=$REMOVED skipped=$SKIPPED errors=$ERR"
[ $ERR -eq 0 ]
```
<!-- tidy.sh:end -->
