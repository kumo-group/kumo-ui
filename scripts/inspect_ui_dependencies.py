
#!/usr/bin/env python3

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "packages/ui"
SRC = UI / "src"
PACKAGE = UI / "package.json"

IMPORT_RE = re.compile(
    r"""(?:from\s*|import\s*)["']([^"']+)["']"""
)

def package_name(specifier):
    if specifier.startswith((".", "/", "@kumo/ui/")):
        return None
    if specifier.startswith("@"):
        parts = specifier.split("/")
        return "/".join(parts[:2]) if len(parts) >= 2 else specifier
    return specifier.split("/")[0]

def main():
    package = json.loads(PACKAGE.read_text())
    dependencies = package.get("dependencies", {})
    peers = package.get("peerDependencies", {})
    dev = package.get("devDependencies", {})

    imports = {}
    files = sorted(
        p for p in SRC.rglob("*")
        if p.is_file() and p.suffix in {".ts", ".tsx", ".js", ".jsx", ".css"}
    )

    for path in files:
        content = path.read_text(errors="replace")
        for match in IMPORT_RE.finditer(content):
            specifier = match.group(1)
            name = package_name(specifier)
            if name:
                imports.setdefault(name, set()).add(
                    str(path.relative_to(ROOT))
                )

    print("Kumo UI source dependency audit")
    print(f"Source files scanned: {len(files)}")

    print("\n===== External imports =====")
    for name in sorted(imports):
        if name in dependencies:
            status = f"dependency: {dependencies[name]}"
        elif name in peers:
            status = f"peer: {peers[name]}"
        elif name in dev:
            status = f"devDependency: {dev[name]}"
        else:
            status = "UNDECLARED"

        print(f"\n{name}: {status}")
        for path in sorted(imports[name]):
            print(f"  {path}")

    print("\n===== Declared but unused dependencies =====")
    used = set(imports)
    for name in sorted(dependencies):
        if name not in used:
            print(f"  {name}: {dependencies[name]}")

    print("\n===== CSS imports =====")
    for path in files:
        if path.suffix != ".css":
            continue
        for line_no, line in enumerate(
            path.read_text(errors="replace").splitlines(), 1
        ):
            if "@import" in line or "url(" in line:
                print(f"{path.relative_to(ROOT)}:{line_no}: {line.strip()}")

if __name__ == "__main__":
    main()
