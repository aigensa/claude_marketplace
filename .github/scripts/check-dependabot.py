#!/usr/bin/env python3
"""Check .github/dependabot.yml covers every manifest directory in the repo."""
import os
import re
import sys

SKIP = {".git", "node_modules", ".venv", "venv", ".claude", "dist", "build", "cdk.out", "__pycache__"}
ECO_OF = {"package.json": "npm", "pyproject.toml": "python", "Dockerfile": "docker"}
ALIAS = {"pip": "python", "uv": "python", "npm": "npm", "docker": "docker", "github-actions": "github-actions"}


def parse(text):
    """Return a set of (ecosystem, directory) from dependabot.yml (no YAML library)."""
    found, eco, in_dirs = set(), None, False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        m = re.match(r"\s*-?\s*package-ecosystem:\s*[\"']?([\w-]+)", line)
        if m:
            eco, in_dirs = ALIAS.get(m.group(1), m.group(1)), False
            continue
        m = re.match(r"\s*directory:\s*[\"']?([^\"']+?)[\"']?\s*$", line)
        if m and eco:
            found.add((eco, m.group(1)))
            in_dirs = False
            continue
        if re.match(r"\s*directories:\s*$", line):
            in_dirs = True
            continue
        m = re.match(r"\s*-\s*[\"']?([^\"']+?)[\"']?\s*$", line)
        if in_dirs and m and eco:
            found.add((eco, m.group(1)))
        elif in_dirs and line.strip():
            in_dirs = False
    return found


def manifests(root):
    need = set()
    for cur, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        rel = "/" + os.path.relpath(cur, root).replace(os.sep, "/")
        rel = "/" if rel == "/." else rel
        for f in files:
            if f in ECO_OF:
                need.add((ECO_OF[f], rel))
            elif re.fullmatch(r"requirements[\w.-]*\.txt", f):
                need.add(("python", rel))
    wf = os.path.join(root, ".github", "workflows")
    if os.path.isdir(wf) and any(f.endswith((".yml", ".yaml")) for f in os.listdir(wf)):
        need.add(("github-actions", "/"))
    return need


def covered(eco, d, have):
    for e, h in have:
        if e != eco:
            continue
        if h == d or (h.endswith("/*") and d.startswith(h[:-1])) or h == "/**/*":
            return True
    return False


def main():
    root = sys.argv[1]
    cfg = os.path.join(root, ".github", "dependabot.yml")
    if not os.path.isfile(cfg):
        cfg = os.path.join(root, ".github", "dependabot.yaml")
    if not os.path.isfile(cfg):
        print("::error::.github/dependabot.yml is missing")
        return 1
    text = open(cfg, encoding="utf-8").read()
    if not re.search(r"^version:\s*2\s*$", text, re.M):
        print("::error::dependabot.yml must declare 'version: 2'")
        return 1
    have = parse(text)
    # Docker is optional until a policy requires it.
    missing = sorted(n for n in manifests(root) if n[0] != "docker" and not covered(*n, have))
    for eco, d in missing:
        print(f"::error::dependabot.yml has no '{eco}' entry for directory '{d}'")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
