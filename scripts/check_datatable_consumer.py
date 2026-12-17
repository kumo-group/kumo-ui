
#!/usr/bin/env python3
"""Inspect DataTable package exports and consumer resolution without modifying files."""

from __future__ import annotations

import json
import re
import subprocess
import tarfile
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
UI_DIR = ROOT / "packages" / "ui"
UI_PACKAGE = UI_DIR / "package.json"
TARBALL = Path("/tmp/kumo-group-ui-0.1.1.tgz")
LOG_FILE = ROOT / "1.txt"

SKIP_DIRS = {
    ".git", "node_modules", ".turbo", "dist", "build",
    ".next", "coverage", ".vite",
}

IMPORT_PATTERN = re.compile(
    r"""(?:from\s*|import\s*)["']@kumo-group/ui/components/data-table["']"""
)


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] Cannot read {path}: {exc}")
        return None


def run_git(*args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        return (result.stdout or result.stderr).strip()
    except OSError as exc:
        return str(exc)


def print_package_info() -> None:
    print("\n=== 1. Repository ===")
    print(f"Root: {ROOT}")
    print(f"Branch: {run_git('branch', '--show-current')}")
    print(f"Working tree:\n{run_git('status', '--short')}")

    print("\n=== 2. UI package manifest ===")
    package = read_json(UI_PACKAGE)
    if package is None:
        print(f"[ERROR] Missing package manifest: {UI_PACKAGE}")
        return

    print(f"Name: {package.get('name')}")
    print(f"Version: {package.get('version')}")
    print(f"Main: {package.get('main')}")
    print(f"Types: {package.get('types')}")
    print(f"Files: {package.get('files')}")

    exports = package.get("exports", {})
    print("\nExports:")
    if isinstance(exports, dict):
        for key, value in exports.items():
            if "data-table" in key or key in (".", "./*"):
                print(f"  {key}: {json.dumps(value, ensure_ascii=False)}")
    else:
        print(f"  Unexpected exports format: {type(exports).__name__}")

    exact_export = exports.get("./components/data-table") if isinstance(exports, dict) else None
    print(f"\nExact DataTable subpath export: {exact_export!r}")

    print("\n=== 3. DataTable source and build files ===")
    candidates = []
    for base in (UI_DIR / "src", UI_DIR / "dist"):
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            if path.is_file() and "data-table" in str(path).lower():
                candidates.append(path)

    if candidates:
        for path in sorted(candidates):
            print(f"  {path.relative_to(ROOT)}")
    else:
        print("  No paths containing 'data-table' found under packages/ui/src or dist.")

    print("\n=== 4. DataTable export declarations ===")
    source_roots = [UI_DIR / "src"]
    for base in source_roots:
        if not base.exists():
            continue
        for path in base.rglob("*.ts*"):
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            matches = [
                line.strip() for line in content.splitlines()
                if re.search(r"\bexport\b", line)
                and re.search(r"\bDataTable\b", line)
            ]
            if matches:
                print(f"  {path.relative_to(ROOT)}")
                for line in matches:
                    print(f"    {line[:240]}")


def print_consumer_imports() -> None:
    print("\n=== 5. Consumers importing the DataTable subpath ===")
    found = False

    for base in (ROOT / "apps", ROOT / "packages"):
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in (".ts", ".tsx", ".js", ".jsx"):
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue

            for number, line in enumerate(lines, 1):
                if IMPORT_PATTERN.search(line):
                    found = True
                    print(f"  {path.relative_to(ROOT)}:{number}: {line.strip()}")

    if not found:
        print("  No matching imports found.")


def print_installed_package() -> None:
    print("\n=== 6. Consumer-resolved package metadata ===")
    candidates = [
        ROOT / "node_modules" / "@kumo-group" / "ui" / "package.json",
        ROOT / "apps" / "web" / "node_modules" / "@kumo-group" / "ui" / "package.json",
    ]

    for path in candidates:
        if not path.exists():
            print(f"  Not found: {path.relative_to(ROOT)}")
            continue

        real_path = path.resolve()
        package = read_json(path)
        print(f"  Path: {path}")
        print(f"  Real path: {real_path}")
        if package:
            print(f"  Name: {package.get('name')}")
            print(f"  Version: {package.get('version')}")
            exports = package.get("exports", {})
            print(
                "  DataTable export: "
                + repr(exports.get("./components/data-table")
                        if isinstance(exports, dict) else None)
            )


def print_tarball_info() -> None:
    print("\n=== 7. Previously reported tarball ===")
    if not TARBALL.is_file():
        print(f"  Not found: {TARBALL}")
        return

    print(f"  File: {TARBALL}")
    print(f"  Size: {TARBALL.stat().st_size} bytes")

    try:
        with tarfile.open(TARBALL, "r:gz") as archive:
            names = archive.getnames()
            package_manifest = next(
                (name for name in names if name == "package/package.json"),
                None,
            )

            if package_manifest:
                extracted = archive.extractfile(package_manifest)
                package = json.load(extracted) if extracted else {}
                print(f"  Name: {package.get('name')}")
                print(f"  Version: {package.get('version')}")
                exports = package.get("exports", {})
                print(
                    "  DataTable export: "
                    + repr(exports.get("./components/data-table")
                            if isinstance(exports, dict) else None)
                )
            else:
                print("  [WARN] package/package.json missing from tarball.")

            matches = [
                name for name in names
                if "data-table" in name.lower()
            ]
            print("  Tarball DataTable files:")
            for name in matches:
                print(f"    {name}")
            if not matches:
                print("    None")
    except (OSError, tarfile.TarError, json.JSONDecodeError) as exc:
        print(f"  [ERROR] Cannot inspect tarball: {exc}")


def main() -> None:
    lines = [
        f"\n\n{'=' * 72}",
        f"DataTable consumer diagnostic: {datetime.now().astimezone().isoformat()}",
        f"Repository: {ROOT}",
        "=" * 72,
    ]

    import contextlib
    import io

    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        print_package_info()
        print_consumer_imports()
        print_installed_package()
        print_tarball_info()

    report = "\n".join(lines) + "\n" + output.getvalue()
    print(report, end="")

    with LOG_FILE.open("a", encoding="utf-8") as log:
        log.write(report)
        log.write("\n")


if __name__ == "__main__":
    main()
