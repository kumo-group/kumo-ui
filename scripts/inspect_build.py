
#!/usr/bin/env python3

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"
PACKAGES = ROOT / "packages"

DEFAULT_PACKAGE = "docs-local-content"

SOURCE_SUFFIXES = {
    ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts",
}

ERROR_MARKERS = re.compile(
    r"""
    \b(error|ERROR|Error)\b
    |Failed
    |Cannot\ find
    |Could\ not\ resolve
    |Could\ not\ load
    |Unresolved
    |ERR_MODULE_NOT_FOUND
    |TS\d{4}
    |Command\ failed
    """,
    re.VERBOSE,
)

OLD_PACKAGE = re.compile(
    r"""(?:from\s*|import\s*\(|require\s*\()\s*['"]fumadocs-core(?:/[^'"]*)?['"]"""
)


def section(title, lines):
    lines.append("")
    lines.append("=" * 78)
    lines.append(title)
    lines.append("=" * 78)


def read_json(path):
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"_parse_error": str(exc)}


def inspect_package(package, lines):
    package_dir = PACKAGES / package

    section("PACKAGE", lines)
    lines.append(f"Name: {package}")
    lines.append(f"Directory: {package_dir}")

    if not package_dir.is_dir():
        lines.append("[ERROR] Package directory does not exist")
        return

    manifest_path = package_dir / "package.json"
    manifest = read_json(manifest_path)

    lines.append("")
    lines.append("[package.json]")
    for key in (
        "name",
        "version",
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "peerDependenciesMeta",
    ):
        if key in manifest:
            lines.append(f"{key}:")
            lines.append(json.dumps(
                manifest[key],
                ensure_ascii=False,
                indent=2,
            ))

    config_path = package_dir / "tsdown.config.ts"
    if config_path.is_file():
        lines.append("")
        lines.append("[tsdown.config.ts]")
        lines.extend(config_path.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines())

    section("SOURCE IMPORT INSPECTION", lines)

    old_refs = []
    core_refs = []

    for path in sorted(package_dir.rglob("*")):
        if not path.is_file() or path.suffix not in SOURCE_SUFFIXES:
            continue
        if "node_modules" in path.parts or "dist" in path.parts:
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue

        for number, line in enumerate(content.splitlines(), 1):
            if OLD_PACKAGE.search(line):
                old_refs.append((path, number, line.strip()))
            elif "docs-core/" in line:
                core_refs.append((path, number, line.strip()))

    lines.append(f"Old fumadocs-core imports: {len(old_refs)}")
    for path, number, content in old_refs:
        lines.append(f"[OLD] {path.relative_to(ROOT)}:{number}: {content}")

    lines.append("")
    lines.append(f"docs-core references: {len(core_refs)}")
    for path, number, content in core_refs:
        lines.append(f"[NEW] {path.relative_to(ROOT)}:{number}: {content}")

    section("TARGET PACKAGE EXPORTS", lines)

    core_manifest = read_json(PACKAGES / "docs-core/package.json")
    exports = core_manifest.get("exports", {})

    lines.append("docs-core exports:")
    for key, value in exports.items():
        lines.append(f"  {key}: {json.dumps(value, ensure_ascii=False)}")


def run_build(package, lines):
    section("BUILD", lines)

    command = ["pnpm", "--filter", package, "build"]
    lines.append("Command: " + " ".join(command))
    lines.append("")

    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            check=False,
        )
    except Exception as exc:
        lines.append(f"[RUN ERROR] {exc}")
        return

    output = result.stdout.splitlines()

    lines.append(f"Exit code: {result.returncode}")
    lines.append(f"Output lines: {len(output)}")

    section("BUILD ERROR CONTEXT", lines)

    matched = [
        i for i, line in enumerate(output)
        if ERROR_MARKERS.search(line)
    ]

    if not matched:
        lines.append("No matching error markers found.")
        lines.append("Build output tail:")
        lines.extend(output[-100:])
        return

    # Merge nearby matches into continuous context blocks.
    ranges = []
    for index in matched:
        start = max(0, index - 8)
        end = min(len(output), index + 13)

        if ranges and start <= ranges[-1][1] + 3:
            ranges[-1] = (ranges[-1][0], max(ranges[-1][1], end))
        else:
            ranges.append((start, end))

    lines.append(f"Matched error lines: {len(matched)}")
    lines.append(f"Context blocks: {len(ranges)}")

    for block_index, (start, end) in enumerate(ranges, 1):
        lines.append("")
        lines.append(
            f"--- Error context {block_index} "
            f"(lines {start + 1}-{end}) ---"
        )
        for i in range(start, end):
            lines.append(f"{i + 1:5}: {output[i]}")

    section("BUILD SUMMARY", lines)
    lines.append(
        "BUILD FAILED" if result.returncode else "BUILD PASSED"
    )


def main():
    package = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PACKAGE

    if not re.fullmatch(r"[a-zA-Z0-9._-]+", package):
        raise SystemExit(f"Invalid package name: {package}")

    lines = []
    lines.append("KUMO UI PACKAGE BUILD INSPECTION")
    lines.append(f"Repository: {ROOT}")
    lines.append(f"Package: {package}")

    inspect_package(package, lines)
    run_build(package, lines)

    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Inspection written to: {LOG}")
    print(f"Package: {package}")
    print("请提交 1.txt 供进一步检查。")


if __name__ == "__main__":
    main()
