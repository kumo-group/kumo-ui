
#!/usr/bin/env python3
"""Replace upstream Fumadocs package names across migrated docs-* packages."""

from pathlib import Path
import argparse
import re
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ROOT / "packages"
LOG = ROOT / "1.txt"

# 按完整包名替换，长名称优先，避免部分匹配。
MAPPING = {
    "@fumari/json-schema-ts": None,  # 独立第三方依赖，保留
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

PATTERNS = [
    (re.compile(r"(?<![\w@./-])" + re.escape(old) + r"(?![\w./-])"), new)
    for old, new in sorted(
        ((k, v) for k, v in MAPPING.items() if v),
        key=lambda item: len(item[0]),
        reverse=True,
    )
]

SKIP_DIRS = {
    ".git", "node_modules", ".turbo", "dist",
    "build", "coverage", ".next",
}

def migrated_packages():
    return sorted(
        p for p in PACKAGES.glob("docs-*")
        if p.is_dir() and (p / "package.json").is_file()
    )

def iter_files(package):
    for path in package.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(package).parts):
            continue
        yield path

def replace_content(content):
    result = content
    counts = {}
    for pattern, replacement in PATTERNS:
        result, count = pattern.subn(replacement, result)
        if count:
            counts[replacement] = counts.get(replacement, 0) + count
    return result, counts

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查残留，不修改文件",
    )
    args = parser.parse_args()

    packages = migrated_packages()
    changed_files = []
    total_replacements = 0
    errors = []

    report = [
        "Fumadocs package-name migration",
        f"Time: {datetime.now().astimezone().isoformat()}",
        f"Repository: {ROOT}",
        f"Packages: {len(packages)}",
        f"Mode: {'check' if args.check else 'replace'}",
        "",
    ]

    for package in packages:
        package_count = 0

        for path in iter_files(package):
            try:
                original = path.read_bytes()
                content = original.decode("utf-8")
            except UnicodeDecodeError:
                continue
            except OSError as exc:
                errors.append(f"{path}: {exc}")
                continue

            updated, counts = replace_content(content)
            count = sum(counts.values())

            if not count:
                continue

            relative = path.relative_to(ROOT).as_posix()
            package_count += count
            total_replacements += count

            if not args.check:
                try:
                    path.write_text(updated, encoding="utf-8")
                except OSError as exc:
                    errors.append(f"{relative}: {exc}")
                    continue

            changed_files.append(relative)
            report.append(
                f"{'FOUND' if args.check else 'FIXED'} "
                f"{relative}: {count} replacements"
            )

        report.append(
            f"PACKAGE {package.name}: {package_count} replacements"
        )

    report.extend([
        "",
        f"Changed files: {len(changed_files)}",
        f"Total replacements: {total_replacements}",
        f"Errors: {len(errors)}",
    ])

    report.extend(errors)

    output = "\n".join(report) + "\n"

    if args.check:
        print(output)
    else:
        # 保留本次执行日志，不覆盖之前的诊断记录。
        with LOG.open("a", encoding="utf-8") as f:
            f.write("\n" + output)
        print(output)

    if errors:
        sys.exit(1)

if __name__ == "__main__":
    main()
