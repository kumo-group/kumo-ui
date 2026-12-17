
#!/usr/bin/env python3

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "packages/ui/dist"
TARGET = DIST / "components/data-table"

def main():
    print(f"Repository: {ROOT}")
    print(f"Dist: {DIST}")

    if not DIST.is_dir():
        print("ERROR: dist directory not found")
        return 1

    print("\n========== DataTable JS exports ==========")

    if TARGET.is_dir():
        for path in sorted(TARGET.glob("*.js")):
            print(f"\n--- {path.relative_to(ROOT)} ---")
            content = path.read_text(encoding="utf-8")
            for line in content.splitlines():
                if line.startswith(("export ", "import ")) or "export {" in line:
                    print(line[:500])
    else:
        print("DataTable directory not found")

    print("\n========== Declaration files ==========")

    declarations = sorted(
        p for p in DIST.rglob("*.d.ts")
        if "data-table" in str(p).lower()
        or "datatable" in p.name.lower()
    )

    if not declarations:
        print("No matching declarations found.")
    else:
        for path in declarations:
            print(f"\n--- {path.relative_to(ROOT)} ---")
            print(path.read_text(encoding="utf-8"))

    print("\n========== Package exports ==========")

    package_json = ROOT / "packages/ui/package.json"
    if package_json.is_file():
        import json
        package = json.loads(package_json.read_text(encoding="utf-8"))
        print(json.dumps(package.get("exports", {}), indent=2, ensure_ascii=False))

    return 0

if __name__ == "__main__":
    sys.exit(main())
