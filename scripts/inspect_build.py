
#!/usr/bin/env python3
from pathlib import Path
import re
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ROOT / "packages"
LOG = ROOT / "1.txt"

SKIP = {
    "node_modules", ".git", ".turbo", "dist",
    "build", "coverage", ".next",
}

PATTERNS = [
    ("旧包名", re.compile(r"fumadocs-core|@fumadocs/|@fumari/")),
    ("旧命名空间", re.compile(r"fumadocs|fumari")),
]

EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts",
    ".mjs", ".cjs", ".json", ".yaml", ".yml",
    ".md", ".mdx", ".css", ".scss",
}

def main():
    lines = [
        "KUMO UI PACKAGES GREP AUDIT",
        f"Started: {datetime.now().astimezone().isoformat()}",
        f"Scope: {PACKAGES}",
        "Mode: read-only grep; no build; no install; no upstream repository",
        "",
    ]

    if not PACKAGES.is_dir():
        raise SystemExit(f"packages directory not found: {PACKAGES}")

    package_dirs = sorted(
        p for p in PACKAGES.iterdir()
        if p.is_dir() and (p / "package.json").is_file()
    )

    lines.append(f"Package count: {len(package_dirs)}")
    lines.append("")

    total_files = 0

    for package in package_dirs:
        lines.extend([
            "=" * 90,
            f"PACKAGE: {package.name}",
            "=" * 90,
        ])

        matches = 0

        for path in sorted(package.rglob("*")):
            if not path.is_file():
                continue
            if any(part in SKIP for part in path.relative_to(package).parts):
                continue
            if path.suffix.lower() not in EXTENSIONS:
                continue

            total_files += 1

            try:
                content = path.read_text(
                    encoding="utf-8",
                    errors="replace",
                )
            except OSError as exc:
                lines.append(f"READ ERROR: {path}: {exc}")
                continue

            for number, text in enumerate(content.splitlines(), 1):
                for label, pattern in PATTERNS:
                    if pattern.search(text):
                        lines.append(
                            f"[{label}] {path.relative_to(ROOT)}:"
                            f"{number}: {text.strip()}"
                        )
                        matches += 1

        lines.append(f"Matches: {matches}")
        lines.append("")

    lines.extend([
        "=" * 90,
        "SUMMARY",
        "=" * 90,
        f"Packages: {len(package_dirs)}",
        f"Files scanned: {total_files}",
        "Builds executed: 0",
        "Dependency installation: 0",
    ])

    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Scanned {len(package_dirs)} packages, {total_files} files.")
    print(f"Report: {LOG}")

if __name__ == "__main__":
    main()
