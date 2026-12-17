
#!/usr/bin/env python3
"""Migrate shadcn-admin theme and global CSS into Kumo packages.

Run from any directory:
    python3 scripts/migrate_theme_styles.py

The script:
- Copies the upstream theme tokens into packages/theme.
- Keeps the existing Kumo CSS package entry points.
- Reuses upstream global CSS rules.
- Preserves Kumo-specific Tailwind imports and @source directives.
- Creates timestamped backups before changing files.
"""

from __future__ import annotations

import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

UPSTREAM_THEME = ROOT / "shadcn-admin-main/src/styles/theme.css"
UPSTREAM_GLOBALS = ROOT / "shadcn-admin-main/src/styles/index.css"

THEME_DIR = ROOT / "packages/theme/src"
THEME_FILE = THEME_DIR / "theme.css"
THEME_INDEX = THEME_DIR / "index.css"
LEGACY_TOKENS = THEME_DIR / "tokens.css"

GLOBALS_FILE = ROOT / "packages/ui/src/styles/globals.css"

# Keep Kumo-specific imports. The theme itself is loaded through
# @kumo/theme/index.css, so the upstream relative theme import is omitted.
KUMO_IMPORTS = [
    '@import "tailwindcss";',
    '@import "tw-animate-css";',
    '@import "shadcn/tailwind.css";',
    '@import "@fontsource-variable/geist";',
    '@import "@kumo/theme/index.css";',
]


def read_text(path: Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Required file does not exist: {path}")
    return path.read_text(encoding="utf-8")


def extract_upstream_rules(css: str) -> str:
    """Remove upstream imports; retain all actual CSS rules and directives."""
    css = re.sub(
        r"(?m)^\s*@import\s+[^;]+;\s*\n?",
        "",
        css,
    )
    return css.strip()


def extract_kumo_sources(css: str) -> list[str]:
    """Preserve existing Tailwind source scanning declarations."""
    return re.findall(
        r"(?m)^\s*@source\s+[^;]+;",
        css,
    )


def make_globals(upstream_css: str, current_css: str) -> str:
    rules = extract_upstream_rules(upstream_css)
    sources = extract_kumo_sources(current_css)

    parts = [
        *KUMO_IMPORTS,
        "",
        rules,
    ]

    if sources:
        parts.extend(["", *sources])

    return "\n".join(parts).rstrip() + "\n"


def backup_files(paths: list[Path]) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_dir = ROOT / ".migration-backups" / f"theme-{timestamp}"
    backup_dir.mkdir(parents=True, exist_ok=False)

    for path in paths:
        if path.exists():
            relative = path.relative_to(ROOT)
            destination = backup_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)

    return backup_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="Print planned changes without writing files.",
    )
    args = parser.parse_args()

    required = [
        UPSTREAM_THEME,
        UPSTREAM_GLOBALS,
        THEME_INDEX,
        LEGACY_TOKENS,
        GLOBALS_FILE,
    ]

    for path in required:
        if not path.is_file():
            raise SystemExit(f"Missing required file: {path.relative_to(ROOT)}")

    upstream_theme = read_text(UPSTREAM_THEME)
    upstream_globals = read_text(UPSTREAM_GLOBALS)
    current_globals = read_text(GLOBALS_FILE)

    # Ensure the upstream theme is not accidentally an empty or placeholder file.
    if "--background" not in upstream_theme or ".dark" not in upstream_theme:
        raise SystemExit("Upstream theme.css does not contain expected theme tokens.")

    if "@custom-variant dark" not in upstream_globals:
        raise SystemExit("Upstream index.css is missing the dark variant declaration.")

    new_theme = upstream_theme.rstrip() + "\n"
    new_index = '@import "./theme.css";\n'
    new_legacy_tokens = '@import "./theme.css";\n'
    new_globals = make_globals(upstream_globals, current_globals)

    changes = {
        THEME_FILE: new_theme,
        THEME_INDEX: new_index,
        LEGACY_TOKENS: new_legacy_tokens,
        GLOBALS_FILE: new_globals,
    }

    print("Theme migration plan:")
    for path, content in changes.items():
        relative = path.relative_to(ROOT)
        status = "unchanged" if path.exists() and path.read_text(encoding="utf-8") == content else "update"
        print(f"  [{status}] {relative}")

    if args.check:
        print("\nCheck only. No files were changed.")
        return

    backup_dir = backup_files(list(changes))
    print(f"\nBackup created: {backup_dir.relative_to(ROOT)}")

    for path, content in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    print("\nMigration completed.")
    print("Changed files:")
    for path in changes:
        print(f"  {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
