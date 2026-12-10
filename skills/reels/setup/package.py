#!/usr/bin/env python3
"""Package: the two files creators install from.
- dist/reels.zip: the skill, for hosts that install skills (Codex, ChatGPT Work, claude.ai). One folder named
  reels with SKILL.md at its top.
- dist/fempreneur-reels-plugin.zip: the Claude plugin (Claude Code, Claude Cowork). .claude-plugin/ at the top, so it is
  both a plugin to upload and a local marketplace Claude Code can add from a folder.
Both leave out everything setup.py makes on the creator's computer (the Python environment, GSAP, models) and
everything only the kit's own tests use (dev/).
Run: python3 skills/reels/setup/package.py   -> both zips in dist/ (at the repo root)
"""
import os
import zipfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".venv", ".models", ".git", "dist", "dev", "__pycache__", "vendor", "snapshots", "node_modules",
             "fonts", "board", "docs"}           # fonts and boards are generated per pack; docs/ is the README's images
SKIP_FILES = {".DS_Store"}


ROOT = os.path.dirname(os.path.dirname(KIT))
PLUGIN_EXTRAS = [".claude-plugin", "commands", "agents", "LICENSE"]   # what the plugin adds around the skill


def kit_files():
    for root, dirs, files in os.walk(KIT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for f in sorted(files):
            if f in SKIP_FILES or f.endswith(".pyc") or (f == "brand.css" and "packs" in root):
                continue
            yield os.path.join(root, f)


def main():
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    skill = os.path.join(ROOT, "dist", "reels.zip")
    with zipfile.ZipFile(skill, "w", zipfile.ZIP_DEFLATED) as z:
        n = 0
        for p in kit_files():
            z.write(p, os.path.join("reels", os.path.relpath(p, KIT)))
            n += 1
    print(f"{skill}  {n} files, {os.path.getsize(skill) / 1e6:.1f} MB")

    plugin = os.path.join(ROOT, "dist", "fempreneur-reels-plugin.zip")
    with zipfile.ZipFile(plugin, "w", zipfile.ZIP_DEFLATED) as z:
        n = 0
        for extra in PLUGIN_EXTRAS:
            src = os.path.join(ROOT, extra)
            walk = [(src, [], [""])] if os.path.isfile(src) else os.walk(src)
            for root, dirs, files in walk:
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for f in sorted(files):
                    if f in SKIP_FILES:
                        continue
                    p = os.path.join(root, f) if f else root
                    z.write(p, os.path.relpath(p, ROOT))
                    n += 1
        for p in kit_files():
            z.write(p, os.path.relpath(p, ROOT))
            n += 1
    print(f"{plugin}  {n} files, {os.path.getsize(plugin) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
