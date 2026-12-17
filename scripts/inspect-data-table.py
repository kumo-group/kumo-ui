
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

TARGET_DIRS = [
    ROOT / "packages/ui/src/components/data-table",
    ROOT / "registry/components",
    ROOT / "apps/web/src",
]

NEEDLES = [
    "use-table-url-state",
    "getPageNumbers",
    "@radix-ui/react-icons",
    "DataTable",
    "data-table",
]

def print_file(path: Path):
    print(f"\n{'=' * 90}")
    print(path.relative_to(ROOT))
    print("=" * 90)
    try:
        print(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[READ ERROR] {exc}")

def scan_sources():
    seen = set()

    for base in TARGET_DIRS:
        if not base.exists():
            continue

        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix not in {".ts", ".tsx", ".js", ".jsx", ".json"}:
                continue
            if "node_modules" in path.parts or "dist" in path.parts:
                continue

            try:
                content = path.read_text(encoding="utf-8")
            except Exception:
                continue

            matched = [
                needle for needle in NEEDLES
                if needle.lower() in content.lower()
            ]

            if matched and path not in seen:
                seen.add(path)
                print(
                    f"{path.relative_to(ROOT)} "
                    f"[matches: {', '.join(matched)}]"
                )

def main():
    print("# DataTable inspection")
    print(f"Repository: {ROOT}")

    print("\n## 1. DataTable source files")
    data_table_dir = ROOT / "packages/ui/src/components/data-table"

    if data_table_dir.exists():
        for path in sorted(data_table_dir.rglob("*")):
            if path.is_file():
                print_file(path)
    else:
        print(f"Directory not found: {data_table_dir}")

    print("\n## 2. URL state implementation")
    candidates = list(ROOT.rglob("use-table-url-state.ts"))
    candidates += list(ROOT.rglob("use-table-url-state.tsx"))

    for path in sorted(set(candidates)):
        if "node_modules" not in path.parts and "dist" not in path.parts:
            print_file(path)

    print("\n## 3. Related source references")
    scan_sources()

    print("\n## 4. Workspace package dependencies")
    package_files = [
        ROOT / "package.json",
        ROOT / "packages/ui/package.json",
        ROOT / "apps/web/package.json",
    ]

    for path in package_files:
        if not path.is_file():
            continue

        print(f"\n--- {path.relative_to(ROOT)} ---")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            print(json.dumps({
                "dependencies": data.get("dependencies", {}),
                "devDependencies": data.get("devDependencies", {}),
                "peerDependencies": data.get("peerDependencies", {}),
                "exports": data.get("exports", {}),
            }, ensure_ascii=False, indent=2))
        except Exception as exc:
            print(f"[PARSE ERROR] {exc}")

    print("\n## Inspection completed. No files were modified.")

if __name__ == "__main__":
    main()
