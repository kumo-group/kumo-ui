#!/usr/bin/env python3
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP = {
    "node_modules", ".git", "dist", ".turbo",
    ".next", ".output", "coverage",
}

def heading(value):
    print("\n" + "=" * 76)
    print(value)
    print("=" * 76)

def read_json(path):
    try:
        return json.loads(path.read_text())
    except Exception as exc:
        print(f"[ERROR] {path}: {exc}")
        return None

def files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP for part in path.relative_to(ROOT).parts):
            continue
        yield path

heading("1. components.json")
for path in sorted(ROOT.rglob("components.json")):
    if any(part in SKIP for part in path.relative_to(ROOT).parts):
        continue

    print(f"\n--- {path.relative_to(ROOT)} ---")
    data = read_json(path)
    if data is not None:
        print(json.dumps(data, ensure_ascii=False, indent=2))

heading("2. Registry JSON and file path resolution")
registry_files = [
    ROOT / "registry.json",
    ROOT / "registry" / "registry.json",
    ROOT / "public" / "r" / "registry.json",
]

for registry in registry_files:
    if not registry.exists():
        continue

    print(f"\n--- {registry.relative_to(ROOT)} ---")
    data = read_json(registry)
    if not data:
        continue

    print("name:", data.get("name"))
    print("include:", data.get("include"))

    for item in data.get("items", []):
        print(f"\n[{item.get('name')}]")
        for entry in item.get("files", []):
            value = entry.get("path", "")
            candidates = [
                ROOT / value,
                registry.parent / value,
                ROOT / "registry" / value,
                ROOT / "public" / "r" / value,
            ]

            found = [
                str(p.relative_to(ROOT))
                for p in candidates
                if p.is_file()
            ]

            print(f"  path: {value}")
            print(f"  target: {entry.get('target')}")
            print(f"  resolved: {found or 'NOT FOUND'}")

heading("3. Registry references and generation chain")
patterns = re.compile(
    r"registry\.json|components\.json|public/r|registry build|"
    r"registry:build|shadcn|registry-item",
    re.IGNORECASE,
)

for path in sorted(files()):
    if path.suffix not in {
        ".json", ".yaml", ".yml", ".js", ".mjs",
        ".cjs", ".ts", ".tsx", ".py", ".sh",
    }:
        continue

    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        continue

    matches = [
        (i, line.strip())
        for i, line in enumerate(lines, 1)
        if patterns.search(line)
    ]

    if matches:
        print(f"\n--- {path.relative_to(ROOT)} ---")
        for number, line in matches:
            print(f"{number}: {line[:240]}")

heading("4. Package scripts")
for manifest in [
    ROOT / "package.json",
    ROOT / "packages/ui/package.json",
    ROOT / "apps/web/package.json",
    ROOT / "apps/registry-test/package.json",
]:
    if not manifest.exists():
        continue

    data = read_json(manifest)
    if data:
        print(f"\n{manifest.relative_to(ROOT)}")
        print(json.dumps(data.get("scripts", {}), indent=2))

heading("5. Summary")
print("Read-only audit completed.")
print("No files were modified.")