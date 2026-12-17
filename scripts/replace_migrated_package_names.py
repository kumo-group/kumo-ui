
#!/usr/bin/env python3
"""Migrate old Fumadocs package references in all 42 docs-* packages."""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES_DIR = ROOT / "packages"
LOG_FILE = ROOT / "1.txt"

# 精确包名映射。保留独立第三方依赖 @fumari/json-schema-ts。
MAPPING = {
    "@fumari/oxc-wasm": "docs-oxc-wasm",
    "@fumari/image-size": "docs-image-size",
    "@fumari/stf": "docs-stf",

    "@fumadocs/base-ui": "docs-base-ui",
    "@fumadocs/radix-ui": "docs-radix-ui",
    "@fumadocs/asyncapi": "docs-asyncapi",
    "@fumadocs/graphql": "docs-graphql",
    "@fumadocs/story": "docs-story",
    "@fumadocs/ai-chat": "docs-ai-chat",
    "@fumadocs/astro": "docs-astro",

    "fumadocs-core": "docs-core",
    "fumadocs-ui": "docs-ui",
    "fumadocs-mdx": "docs-mdx",
}

# 只排除生成产物和依赖目录，不限制源码文件扩展名。
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".turbo",
    "dist",
    "build",
    "coverage",
    ".next",
}

# 包名之后允许出现 /，以匹配 fumadocs-core/search/server 等子路径。
# 前后边界避免误改更长的包名或普通标识符。
PATTERNS = [
    (
        old,
        new,
        re.compile(
            r"(?<![\w@./-])"
            + re.escape(old)
            + r"(?![\w.-])"
        ),
    )
    for old, new in sorted(
        MAPPING.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )
]


def migrated_packages() -> list[Path]:
    return sorted(
        (
            path
            for path in PACKAGES_DIR.glob("docs-*")
            if path.is_dir() and (path / "package.json").is_file()
        ),
        key=lambda path: path.name,
    )


def iter_files(package: Path):
    for path in package.rglob("*"):
        if not path.is_file():
            continue

        relative = path.relative_to(package)

        if any(part in SKIP_DIRS for part in relative.parts):
            continue

        yield path


def replace_content(content: str):
    result = content
    counts: Counter[str] = Counter()

    for old, new, pattern in PATTERNS:
        result, count = pattern.subn(new, result)
        if count:
            counts[old] += count

    return result, counts


def find_remaining(content: str):
    remaining: Counter[str] = Counter()

    for old, _, pattern in PATTERNS:
        count = len(pattern.findall(content))
        if count:
            remaining[old] += count

    return remaining


def read_text(path: Path):
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise RuntimeError(str(exc)) from exc

    # 不处理二进制文件。
    if b"\0" in raw:
        return None

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


def write_text(path: Path, content: str):
    try:
        path.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(str(exc)) from exc


def append_log(content: str):
    try:
        with LOG_FILE.open("a", encoding="utf-8") as file:
            file.write("\n" + content)
    except OSError as exc:
        print(f"Cannot write log {LOG_FILE}: {exc}", file=sys.stderr)
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Replace old Fumadocs package names in docs-* packages."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查旧包名残留，不修改文件。",
    )
    parser.add_argument(
        "--no-log",
        action="store_true",
        help="不写入 1.txt。",
    )
    args = parser.parse_args()

    packages = migrated_packages()

    if not packages:
        print(f"No migrated packages found in {PACKAGES_DIR}")
        sys.exit(1)

    timestamp = datetime.now().astimezone().isoformat()
    mode = "CHECK" if args.check else "REPLACE"

    report = [
        "=" * 78,
        "FUMADOCS PACKAGE NAME MIGRATION",
        f"Time: {timestamp}",
        f"Repository: {ROOT}",
        f"Package count: {len(packages)}",
        f"Mode: {mode}",
        "=" * 78,
        "",
    ]

    errors: list[str] = []
    skipped_binary = 0
    scanned_files = 0
    changed_files = 0

    total_replacements: Counter[str] = Counter()
    total_remaining: Counter[str] = Counter()

    for package in packages:
        package_replacements: Counter[str] = Counter()
        package_remaining: Counter[str] = Counter()
        package_changed_files = 0
        package_scanned_files = 0

        for path in iter_files(package):
            try:
                content = read_text(path)
            except RuntimeError as exc:
                errors.append(f"{path.relative_to(ROOT)}: {exc}")
                continue

            if content is None:
                skipped_binary += 1
                continue

            scanned_files += 1
            package_scanned_files += 1

            updated, replacements = replace_content(content)

            if replacements:
                relative = path.relative_to(ROOT).as_posix()

                package_replacements.update(replacements)
                total_replacements.update(replacements)

                if not args.check:
                    try:
                        write_text(path, updated)
                    except RuntimeError as exc:
                        errors.append(f"{relative}: {exc}")
                        continue

                changed_files += 1
                package_changed_files += 1

                report.append(
                    f"{'FOUND' if args.check else 'REPLACED'} "
                    f"{relative}"
                )

                for old, count in sorted(replacements.items()):
                    report.append(
                        f"    {old} -> {MAPPING[old]}: {count}"
                    )

            # 替换模式下检查替换后的内容；检查模式检查原内容。
            check_content = content if args.check else updated
            remaining = find_remaining(check_content)

            if remaining:
                package_remaining.update(remaining)
                total_remaining.update(remaining)

                relative = path.relative_to(ROOT).as_posix()
                report.append(f"REMAINING {relative}")

                for old, count in sorted(remaining.items()):
                    report.append(f"    {old}: {count}")

        report.extend([
            "",
            f"PACKAGE {package.name}",
            f"    Scanned files: {package_scanned_files}",
            f"    Changed files: {package_changed_files}",
            f"    Replacements: {sum(package_replacements.values())}",
            f"    Remaining: {sum(package_remaining.values())}",
            "",
        ])

    report.extend([
        "=" * 78,
        "SUMMARY",
        "=" * 78,
        f"Packages: {len(packages)}",
        f"Scanned text files: {scanned_files}",
        f"Skipped binary files: {skipped_binary}",
        f"Changed files: {changed_files}",
        f"Total replacements: {sum(total_replacements.values())}",
        "",
        "Replacement totals:",
    ])

    for old, count in sorted(total_replacements.items()):
        report.append(f"    {old} -> {MAPPING[old]}: {count}")

    report.extend([
        "",
        f"Remaining references: {sum(total_remaining.values())}",
    ])

    for old, count in sorted(total_remaining.items()):
        report.append(f"    {old}: {count}")

    report.extend([
        "",
        f"Errors: {len(errors)}",
    ])

    if errors:
        report.extend(errors)

    if total_remaining:
        report.append("")
        report.append(
            "RESULT: FAILED - old package references remain."
        )
    elif errors:
        report.append("")
        report.append("RESULT: FAILED - file processing errors.")
    else:
        report.append("")
        report.append("RESULT: PASS")

    report.append("=" * 78)

    output = "\n".join(report) + "\n"
    print(output)

    if not args.no_log:
        append_log(output)

    if errors or total_remaining:
        sys.exit(1)


if __name__ == "__main__":
    main()
