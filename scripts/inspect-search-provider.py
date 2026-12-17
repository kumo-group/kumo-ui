
#!/usr/bin/env python3

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SKIP = {
    "node_modules", ".git", "dist", "build",
    ".next", ".turbo", "coverage",
}

TARGETS = {
    "search-provider.tsx",
    "search-provider.test.tsx",
    "search.tsx",
    "command-menu.tsx",
    "authenticated-layout.tsx",
    "sidebar-data.ts",
    "package.json",
    "vite.config.ts",
    "tsconfig.json",
}

def main():
    found = []

    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP for part in path.relative_to(ROOT).parts):
            continue
        if path.name in TARGETS:
            found.append(path)

    found.sort()

    print(f"Repository: {ROOT}")
    print(f"Matched files: {len(found)}")

    for path in found:
        relative = path.relative_to(ROOT)
        print("\n" + "=" * 80)
        print(f"FILE: {relative}")
        print("=" * 80)

        try:
            content = path.read_text(errors="replace")
        except OSError as exc:
            print(f"READ ERROR: {exc}")
            continue

        if len(content) > 30000:
            content = content[:30000] + "\n... [TRUNCATED]"

        print(content)

    if not found:
        print("No matching files found.")

if __name__ == "__main__":
    main()
