# Leftover -> issue promotion

Trigger: a `leftovers.md` item needs more than ~1 session (several steps, design, acceptance goal), or the user asks to promote it.

1. Propose the promotion to the owner with `templates/promotion-draft.md`. One item per proposal.
2. Wait for explicit approval. No approval: leave the item in `leftovers.md`.
3. On approval, `gh-issues` drafts the issue (dry-run). Show the draft.
4. Owner approves the draft: `gh-issues` submits it.
5. `leftovers` agent marks the item done with the issue URL.

Never skip a step. Never submit without both approvals.
