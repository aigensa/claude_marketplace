# GitHub Project rules

- One org-level Projects v2 board per repo, title = repo name, owner `aigensa`.
- No board matches: say so in one line. Do nothing else.
- Never create a GitHub Project unless the owner asks explicitly. No auto-create, not through `gh-issues` either.

# Stories vs leftovers

| Item | Goes to | Through |
|---|---|---|
| Story or feature with an acceptance goal | GitHub issue on the repo (and its board, if one exists) | `gh-issues` dry-run, owner approves |
| Small inquiry, under ~1 session | `leftovers.md` in the repo root | `leftovers` agent |

A leftover that outgrows ~1 session: `leftovers-promotion.md`.
