
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "packages/ui"
SRC = UI / "src"

def relative(path):
    return str(path.relative_to(ROOT))

def read(path):
    return path.read_text(encoding="utf-8", errors="replace")

def main():
    print("# 1. All @radix-ui/react-icons references in UI package")

    icon_refs = []
    for path in sorted(SRC.rglob("*")):
        if not path.is_file() or path.suffix not in {".ts", ".tsx"}:
            continue

        content = read(path)
        if "@radix-ui/react-icons" in content:
            icon_refs.append(path)
            for i, line in enumerate(content.splitlines(), 1):
                if "@radix-ui/react-icons" in line:
                    print(f"{relative(path)}:{i}: {line.strip()}")

    print(f"\nTotal files: {len(icon_refs)}")

    print("\n# 2. getPageNumbers implementation")
    utils_candidates = [
        SRC / "lib/utils.ts",
        SRC / "lib/utils.tsx",
    ]

    found = False
    for path in utils_candidates:
        if not path.is_file():
            continue

        content = read(path)
        match = re.search(
            r"export\s+(?:function|const)\s+getPageNumbers\b",
            content,
        )
        if match:
            found = True
            lines = content.splitlines()
            start = content[:match.start()].count("\n")
            end = min(len(lines), start + 65)
            print(f"\n--- {relative(path)}:{start + 1}-{end} ---")
            print("\n".join(lines[start:end]))

    if not found:
        print("getPageNumbers implementation not found in expected utils files.")

    print("\n# 3. DataTable and TanStack references")
    for path in sorted(SRC.rglob("*")):
        if not path.is_file() or path.suffix not in {".ts", ".tsx"}:
            continue

        content = read(path)
        if "@tanstack/react-table" in content:
            print(f"{relative(path)}")
            for line in content.splitlines():
                if "@tanstack/react-table" in line:
                    print(f"  {line.strip()}")

    print("\n# 4. UI package dependency and build configuration")
    package_file = UI / "package.json"
    package = json.loads(read(package_file))

    print(json.dumps({
        "dependencies": package.get("dependencies", {}),
        "peerDependencies": package.get("peerDependencies", {}),
        "scripts": package.get("scripts", {}),
        "exports": package.get("exports", {}),
    }, ensure_ascii=False, indent=2))

    print("\n# 5. DataTable registry configuration")
    registry_file = ROOT / "registry/registry.json"
    if registry_file.is_file():
        registry = json.loads(read(registry_file))
        for item in registry.get("items", []):
            text = json.dumps(item, ensure_ascii=False)
            if "data-table" in text.lower():
                print(json.dumps(item, ensure_ascii=False, indent=2))

    print("\nAudit completed. No files were modified.")

if __name__ == "__main__":
    main()
