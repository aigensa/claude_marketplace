# Claude Code Skills Marketplace

This repo is a **custom Claude Code plugin marketplace** — a centralized collection of reusable skills installable via the Claude Code `/plugin` system.

## What Is This Repo?

`amdmax/claude_marketplace` is registered as a marketplace source in Claude Code. Users add it once and install individual skill bundles:

```bash
/plugin marketplace add amdmax/claude_marketplace
/plugin install github@thesolutionarchitect_marketplace
```

## Repo Structure

| Path | Purpose |
|------|---------|
| `.claude-plugin/marketplace.json` | Marketplace manifest — lists all bundles and their `./bundles/<name>` paths |
| `bundles/<bundle-name>/` | Each installable plugin: has `.claude-plugin/plugin.json` + `skills/` |
| `bundles/<bundle-name>/skills/<skill-name>` | **Single source of truth** for skill content — no other copies exist |
| `agents/` | Agent definition markdown files |
| `.claude/commands/` | Claude Code slash commands |
| `hooks/` | Claude Code hook scripts |

## How Skill Resolution Works

1. Claude Code reads `.claude-plugin/marketplace.json` → finds bundle sources at `./bundles/<name>`
2. On install, it copies `bundles/<bundle>/` to the plugin cache (`~/.claude/plugins/cache/`)
3. Each `bundles/<bundle>/skills/<name>` is a **real directory copy** of the skill content

## Skill Authoring Rules

**Least privilege is mandatory.** Every skill must declare its allowed tools explicitly in the SKILL.md frontmatter. Never use a wildcard or omit the tools list. Grant only the tools the skill actually needs.

`name` and `description` are required in every skill frontmatter.

```yaml
---
name: "namespace:skill-name"
description: "One-sentence description of what this skill does."
tools:
  - Read
  - Grep
  - Bash
---
```

If a skill requires broader access, justify it in a comment inside the frontmatter block.

## Adding a New Skill

1. Create `bundles/<bundle>/skills/<namespace>:<name>/SKILL.md` directly in the appropriate bundle
2. Declare allowed tools explicitly (least privilege — no wildcards)
3. Update the bundle's `plugin.json` description and skill count
4. Run `uv run scripts/hash_bundles.py` to regenerate `plugin.json` versions before committing
5. Commit and push — marketplace auto-updates for users with `autoUpdate: true`
