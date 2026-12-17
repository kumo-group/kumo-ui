
#!/usr/bin/env python3

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILES = [
    "packages/ui/scripts/finish-build.mjs",
    "packages/ui/vite.styles.config.ts",
    "packages/ui/vite.config.ts",
    "packages/ui/tsconfig.build.json",
    "packages/ui/package.json",
    "packages/ui/.gitignore",
    ".gitignore",
]

def show(path: Path):
    print(f"\n{'=' * 80}")
    print(path.relative_to(ROOT))
    print("=" * 80)

    if not path.is_file():
        print("NOT FOUND")
        return

    try:
        print(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"READ ERROR: {exc}")

def main():
    print(f"Repository: {ROOT}")

    for relative in FILES:
        show(ROOT / relative)

    dist = ROOT / "packages/ui/dist"
    print(f"\n{'=' * 80}")
    print("DIST DECLARATION FILES")
    print("=" * 80)

    if not dist.exists():
        print("dist NOT FOUND")
        return

    declarations = sorted(dist.rglob("*.d.ts"))
    print(f"Count: {len(declarations)}")

    for path in declarations:
        print(path.relative_to(ROOT))

    print("\nDataTable source files:")
    source = ROOT / "packages/ui/src/components/data-table"
    if source.exists():
        for path in sorted(source.rglob("*")):
            if path.is_file():
                print(path.relative_to(ROOT))

if __name__ == "__main__":
    main()
