#!/usr/bin/env python3
"""
Package skill/ into dist/lbs-cv.skill (a zip) for one-click install in
Claude Desktop / Cowork, and dist/lbs-cv.zip for manual install elsewhere.

    python3 scripts/package_skill.py
"""
import os
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "skill")
DIST = os.path.join(ROOT, "dist")
SKIP = {"__pycache__", ".DS_Store", ".pytest_cache"}


def build(out_path):
    n = 0  # ZIP_DEFLATED in "w" mode truncates any existing file in place
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(SRC):
            dirnames[:] = [d for d in dirnames if d not in SKIP]
            for f in filenames:
                if f in SKIP or f.endswith(".pyc"):
                    continue
                full = os.path.join(dirpath, f)
                # arcname is rooted at "lbs-cv/" so the skill unpacks into its own folder
                arc = os.path.join("lbs-cv", os.path.relpath(full, SRC))
                z.write(full, arc.replace(os.sep, "/"))
                n += 1
    return n, os.path.getsize(out_path)


def main():
    os.makedirs(DIST, exist_ok=True)
    assert os.path.exists(os.path.join(SRC, "SKILL.md")), "skill/SKILL.md missing"

    skill_path = os.path.join(DIST, "lbs-cv.skill")
    n, size = build(skill_path)
    zip_path = os.path.join(DIST, "lbs-cv.zip")
    with open(skill_path, "rb") as src, open(zip_path, "wb") as dst:
        shutil.copyfileobj(src, dst)

    print(f"packaged {n} files")
    print(f"  {skill_path}  ({size/1024:.1f} KB)   <- install button in Claude Desktop / Cowork")
    print(f"  {zip_path}    ({size/1024:.1f} KB)   <- manual / Claude Code install")


if __name__ == "__main__":
    main()
