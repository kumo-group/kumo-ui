
#!/usr/bin/env python3
"""Audit Tailwind CSS source coverage for @kumo/ui."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "packages/ui"
CSS = UI / "src/styles/globals.css"

EXTENSIONS = {".ts", ".tsx", ".js", ".jsx"}

# Tailwind class-bearing attributes and common helper calls.
CLASS_PATTERNS = [
    re.compile(r'\bclassName\s*=\s*"([^"]*)"'),
    re.compile(r"\bclassName\s*=\s*'([^']*)'"),
    re.compile(r'\bclass\s*=\s*"([^"]*)"'),
    re.compile(r"\bclass\s*=\s*'([^']*)'"),
    re.compile(r'\b(?:clsx|cn|classnames|cva|tv)\s*\('),
]

DYNAMIC_PATTERNS = [
    re.compile(r'className\s*=\s*\{'),
    re.compile(r'className\s*=\s*`'),
    re.compile(r'\b(?:clsx|cn|classnames|cva|tv)\s*\('),
    re.compile(r'\b(?:bg|text|border|p|px|py|m|w|h|gap)-\$\{'),
    re.compile(r'\$\{[^}]*\}\s*(?:bg|text|border|p|px|py|m|w|h|gap)-'),
]

def files_under(path):
    if not path.exists():
        return []
    return sorted(
        p for p in path.rglob("*")
        if p.is_file() and p.suffix in EXTENSIONS
        and "node_modules" not in p.parts
        and "dist" not in p.parts
    )

def main():
    if not UI.exists():
        sys.exit(f"ERROR: UI package not found: {UI}")

    if not CSS.exists():
        sys.exit(f"ERROR: CSS entry not found: {CSS}")

    print("=== Tailwind Source Audit ===")
    print(f"Repository: {ROOT}")
    print(f"UI package: {UI}")
    print(f"CSS entry:  {CSS}")

    print("\n=== 1. @source declarations ===")

    css = CSS.read_text(errors="replace")
    sources = re.findall(r'@source\s+["\']([^"\']+)["\']', css)

    for source in sources:
        resolved = (CSS.parent / source).resolve()
        exists = resolved.exists()
        inside_ui = resolved == UI.resolve() or UI.resolve() in resolved.parents

        print(f"\n  {source}")
        print(f"    Exists: {exists}")
        print(f"    Inside UI package: {inside_ui}")
        print(f"    Resolved: {resolved}")

    print("\n=== 2. UI source files ===")

    files = files_under(UI / "src")
    print(f"Files found: {len(files)}")

    for p in files:
        print(f"  {p.relative_to(ROOT)}")

    print("\n=== 3. Dynamic class candidates ===")

    dynamic_count = 0

    for p in files:
        try:
            lines = p.read_text(errors="replace").splitlines()
        except OSError:
            continue

        for number, line in enumerate(lines, 1):
            if any(pattern.search(line) for pattern in DYNAMIC_PATTERNS):
                dynamic_count += 1
                print(f"{p.relative_to(ROOT)}:{number}: {line.strip()}")

    if dynamic_count == 0:
        print("No obvious dynamic class patterns found.")

    print("\n=== 4. Static class candidates ===")

    classes = set()

    for p in files:
        content = p.read_text(errors="replace")
        for pattern in CLASS_PATTERNS:
            for match in pattern.finditer(content):
                if match.lastindex:
                    classes.update(match.group(1).split())

    print(f"Static class tokens found: {len(classes)}")
    for name in sorted(classes):
        print(f"  {name}")

    print("\n=== 5. External source directories ===")

    for relative in ("apps", "components"):
        path = ROOT / relative
        found = files_under(path)
        print(f"{relative}: {len(found)} TS/TSX/JS/JSX files")

    print("\n=== Summary ===")
    print(f"UI source files: {len(files)}")
    print(f"Dynamic candidates: {dynamic_count}")
    print(f"Static class tokens: {len(classes)}")
    print(f"@source declarations: {len(sources)}")
    print("\nAudit completed. No files were modified.")

if __name__ == "__main__":
    main()

