#!/usr/bin/env python3
"""
hash_published_artifacts.py — Generate a deterministic manifest of all published artifacts.

Canonical published paths:
  - skills/<name>/          — multi-file skill directories
  - commands/<name>.md      — single-file commands (excludes references/)
  - agents/<name>.md        — agents (excludes references/); optional siblings in agents/<name>/

Each artifact carries:
  - hash:  legacy content hash (unchanged semantics, see hash_artifact)
  - files: [{path, hash}] — every shipped file, plain sha256, path relative to the
           type root (skills/, commands/ or agents/), sorted by path

Output: .claude-plugin/published-artifacts-manifest.json
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
COMMANDS_DIR = REPO_ROOT / "commands"
AGENTS_DIR = REPO_ROOT / "agents"
DEFAULT_OUTPUT = REPO_ROOT / ".claude-plugin" / "published-artifacts-manifest.json"

REPO_ID = "amdmax/claude_marketplace"

SKIP_DIRS = {"__pycache__", "references"}
SKIP_FILES = {".DS_Store", ".gitkeep"}
SKIP_EXTENSIONS = {".pyc"}


def should_skip(path: Path) -> bool:
    for part in path.parts:
        if part in SKIP_DIRS:
            return True
    if path.name in SKIP_FILES:
        return True
    if path.suffix in SKIP_EXTENSIONS:
        return True
    return False


def _read_content(path: Path) -> str:
    """Read file as UTF-8 text; fall back to hex-encoded bytes for binary files."""
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.hex()


def _sha256(canonical: str) -> str:
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _extract_description(entry_path: Path, entry_type: str) -> str:
    """Extract description from YAML frontmatter of the primary file."""
    if entry_type == "skill":
        primary = entry_path / "SKILL.md"
    else:
        primary = entry_path
    if not primary.is_file():
        return ""
    try:
        content = primary.read_text(encoding="utf-8")
    except Exception:
        return ""
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
    if end is None:
        return ""
    import yaml as _yaml
    try:
        data = _yaml.safe_load("\n".join(lines[1:end]))
        return data.get("description", "") if isinstance(data, dict) else ""
    except Exception:
        return ""


def _plain_sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _is_junk(rel: Path) -> bool:
    """Files never shipped: caches and OS metadata. Unlike should_skip, keeps references/."""
    return (
        "__pycache__" in rel.parts
        or rel.name in SKIP_FILES
        or rel.suffix in SKIP_EXTENSIONS
    )


def list_files(entry_path: Path, entry_type: str, type_root: Path) -> list[dict]:
    """
    Every shipped file of an artifact as {path, hash}: plain sha256 of the bytes,
    path relative to the type root (skills/ or agents/), sorted by path.

    skill: all files under skills/<name>/ (references/ included).
    agent/command: the .md file plus siblings under <type_root>/<stem>/ if that dir exists.
    """
    candidates = []
    if entry_type == "skill":
        candidates = [f for f in entry_path.rglob("*") if f.is_file()]
    else:
        candidates = [entry_path]
        sibling_dir = entry_path.parent / entry_path.stem
        if sibling_dir.is_dir():
            candidates += [f for f in sibling_dir.rglob("*") if f.is_file()]

    files = []
    for f in candidates:
        rel = f.relative_to(type_root)
        if not _is_junk(rel):
            files.append({"path": rel.as_posix(), "hash": _plain_sha256(f)})
    files.sort(key=lambda e: e["path"])
    return files


def hash_artifact(entry_path: Path, entry_type: str, type_root: Path) -> dict:
    """
    hash: unchanged legacy semantics (skill: sha256 over "rel\0content" of non-reference
          files joined by newlines; agent/command: sha256 of "name\0content").
    files: [{path, hash}] with plain sha256 per file, see list_files.
    """
    files = list_files(entry_path, entry_type, type_root)

    if entry_type == "skill":
        # Compute relative path once per file (used for skip check, sort key, and content)
        pairs = []
        for f in entry_path.rglob("*"):
            if f.is_file():
                rel = f.relative_to(entry_path)
                if not should_skip(rel):
                    pairs.append((str(rel), f))
        pairs.sort(key=lambda p: p[0])

        parts = [f"{rel}\0{_read_content(f)}" for rel, f in pairs]
        legacy_hash = _sha256("\n".join(parts))
    else:  # command or agent
        legacy_hash = _sha256(f"{entry_path.name}\0{_read_content(entry_path)}")

    return {"hash": legacy_hash, "files": files, "file_count": len(files)}


def discover_artifacts() -> list[tuple[str, str, Path]]:
    """
    Returns list of (artifact_name, artifact_type, entry_path) tuples, sorted by name.

    Artifact name conventions:
      - skills:   the directory name            e.g. "arch:create-adr"
      - commands: "commands/<filename>"          e.g. "commands/backend-dev.md"
      - agents:   "agents/<filename>"            e.g. "agents/architect.md"
    """
    artifacts = []

    if SKILLS_DIR.is_dir():
        for entry in sorted(SKILLS_DIR.iterdir()):
            if entry.is_dir() and not entry.name.startswith("_"):
                artifacts.append((entry.name, "skill", entry))

    if COMMANDS_DIR.is_dir():
        for entry in sorted(COMMANDS_DIR.glob("*.md")):
            if entry.is_file():
                artifacts.append((f"commands/{entry.name}", "command", entry))

    if AGENTS_DIR.is_dir():
        for entry in sorted(AGENTS_DIR.glob("*.md")):
            if entry.is_file():
                artifacts.append((f"agents/{entry.name}", "agent", entry))

    return artifacts


def generate_manifest(output_path: Path) -> dict:
    artifacts_list = discover_artifacts()

    if not artifacts_list:
        print(
            "ERROR: no artifacts found — check that skills/, commands/, agents/ exist",
            file=sys.stderr,
        )
        sys.exit(1)

    artifacts = {}
    for name, artifact_type, entry_path in artifacts_list:
        type_root = {"skill": SKILLS_DIR, "command": COMMANDS_DIR, "agent": AGENTS_DIR}[artifact_type]
        result = hash_artifact(entry_path, artifact_type, type_root)

        # Canonical path field: skills use "skills/<name>/SKILL.md" anchor,
        # commands/agents use their direct file path relative to repo root
        if artifact_type == "skill":
            canonical_path = f"skills/{entry_path.name}/SKILL.md"
        else:
            canonical_path = str(entry_path.relative_to(REPO_ROOT))

        artifacts[name] = {
            "type": artifact_type,
            "path": canonical_path,
            "description": _extract_description(entry_path, artifact_type),
            **result,
        }
        print(f"  {artifact_type:8s}  {name}  ({result['file_count']} file(s))")

    counts = Counter(v["type"] for v in artifacts.values())

    manifest = {
        "schema_version": "1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": REPO_ID,
        "artifacts": artifacts,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"\nManifest written to: {output_path}")
    print(
        f"Total artifacts: {len(artifacts)}"
        f"  (skills: {counts['skill']}, commands: {counts['command']}, agents: {counts['agent']})"
    )
    return manifest


def main():
    parser = argparse.ArgumentParser(
        description="Generate deterministic manifest of published artifacts"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()
    generate_manifest(args.output)


if __name__ == "__main__":
    main()
