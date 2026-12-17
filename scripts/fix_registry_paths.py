#!/usr/bin/env python3
"""Fix registry.json paths and build_registry.py path resolution."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_FILE = ROOT / "registry" / "registry.json"
BUILD_SCRIPT = ROOT / "scripts" / "build_registry.py"


def main():
    registry = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))

    changed = 0

    for item in registry["items"]:
        for file in item.get("files", []):
            path = file["path"]

            if path.startswith("registry/"):
                file["path"] = path.removeprefix("registry/")
                changed += 1

    REGISTRY_FILE.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"[OK] Updated {changed} registry paths")

    script = BUILD_SCRIPT.read_text(encoding="utf-8")

    old = 'source = ROOT / file.get("path", "")'
    new = 'source = REGISTRY_FILE.parent / file.get("path", "")'

    if old in script:
        script = script.replace(old, new)
        BUILD_SCRIPT.write_text(script, encoding="utf-8")
        print("[OK] Fixed build_registry.py")
    elif new in script:
        print("[OK] build_registry.py already fixed")
    else:
        raise RuntimeError("Cannot locate source path expression")

    for item in registry["items"]:
        for file in item.get("files", []):
            source = REGISTRY_FILE.parent / file["path"]
            if not source.is_file():
                raise FileNotFoundError(source)

    print("[OK] All registry source files exist")


if __name__ == "__main__":
    main()