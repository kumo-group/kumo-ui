
#!/usr/bin/env python3

from pathlib import Path
from collections import defaultdict
import json
import os
import re
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

SKIP = {
    ".git", "node_modules", ".pnpm", ".turbo", "dist", "build",
    ".next", "coverage", ".cache", ".output", ".vercel",
    "storybook-static", "playwright-report",
}

TEXT_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs",
    ".json", ".yaml", ".yml", ".md", ".mdx", ".css", ".scss",
    ".html", ".sh", ".py", ".toml",
}

OLD_PACKAGE = re.compile(r"fumadocs-core|@fumadocs/|@fumari/")
IMPORT = re.compile(
    r"""(?:from\s*|import\s*(?:\(\s*)?|require\s*\(\s*)["']([^"']+)["']"""
)

def walk():
    for current, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]
        base = Path(current)
        for name in files:
            path = base / name
            if path.suffix.lower() in TEXT_EXTENSIONS or name == "package.json":
                yield path

def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return None

def rel(path):
    return path.relative_to(ROOT).as_posix()

def main():
    report = [
        "KUMO UI — FULL REPOSITORY AUDIT",
        f"Started: {datetime.now().astimezone().isoformat()}",
        f"Root: {ROOT}",
        "",
    ]

    all_files = list(walk())
    manifests = []
    package_dirs = {}

    for path in all_files:
        if path.name != "package.json":
            continue
        data = load(path)
        if not isinstance(data, dict):
            report.append(f"INVALID PACKAGE JSON: {rel(path)}")
            continue
        if path.parent == ROOT:
            continue
        name = data.get("name")
        if name:
            manifests.append((name, path, data))
            package_dirs[name] = path.parent

    report += [
        "========== 1. COMPLETE INVENTORY ==========",
        f"Files scanned: {len(all_files)}",
        f"Packages discovered: {len(manifests)}",
    ]

    for name, path, data in sorted(manifests):
        report.append(f"{name}\t{rel(path.parent)}")

    report += ["", "========== 2. LEGACY REFERENCES =========="]

    legacy_count = 0
    for path in all_files:
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            if OLD_PACKAGE.search(line):
                legacy_count += 1
                report.append(f"{rel(path)}:{number}: {line.strip()}")

    report.append(f"Total legacy-reference lines: {legacy_count}")

    report += ["", "========== 3. WORKSPACE DEPENDENCIES =========="]

    missing = []
    undeclared = []
    names = sorted(package_dirs, key=len, reverse=True)

    for name, path, data in manifests:
        declared = set()
        for field in (
            "dependencies", "devDependencies",
            "peerDependencies", "optionalDependencies",
        ):
            deps = data.get(field) or {}
            if isinstance(deps, dict):
                declared.update(deps)

                for dep, version in deps.items():
                    if isinstance(version, str) and version.startswith("workspace:"):
                        if dep not in package_dirs:
                            missing.append((name, field, dep, version))

    for path in all_files:
        if path.suffix.lower() not in {
            ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs"
        }:
            continue

        owner = None
        for name, package_path, data in manifests:
            try:
                path.relative_to(package_path)
                if owner is None or len(package_path.parts) > len(owner[1].parts):
                    owner = (name, package_path, data)
            except ValueError:
                pass

        if owner is None:
            continue

        owner_name, _, owner_data = owner
        declared = set()
        for field in (
            "dependencies", "devDependencies",
            "peerDependencies", "optionalDependencies",
        ):
            deps = owner_data.get(field) or {}
            if isinstance(deps, dict):
                declared.update(deps)

        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        for match in IMPORT.finditer(content):
            specifier = match.group(1)
            target = next(
                (n for n in names if specifier == n or specifier.startswith(n + "/")),
                None,
            )
            if target and target != owner_name and target not in declared:
                line = content.count("\n", 0, match.start()) + 1
                undeclared.append(
                    (rel(path), line, owner_name, target, specifier)
                )

    for item in missing:
        report.append(f"MISSING WORKSPACE DEP: {item}")
    for item in undeclared:
        report.append(f"UNDECLARED INTERNAL IMPORT: {item}")

    report += [
        f"Missing workspace dependencies: {len(missing)}",
        f"Undeclared internal imports: {len(undeclared)}",
        "",
        "========== 4. PACKAGE EXPORT TARGETS ==========",
    ]

    def targets(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for child in value.values():
                yield from targets(child)
        elif isinstance(value, list):
            for child in value:
                yield from targets(child)

    export_errors = []

    for name, path, data in manifests:
        fields = ("main", "module", "types", "typings")
        for field in fields:
            target = data.get(field)
            if isinstance(target, str) and not (path.parent / target).exists():
                export_errors.append((name, field, target))

        for target in targets(data.get("exports", {})):
            if "*" in target:
                continue
            if not (path.parent / target.removeprefix("./")).exists():
                export_errors.append((name, "exports", target))

    for error in export_errors:
        report.append(f"MISSING EXPORT TARGET: {error}")
    report.append(f"Missing export targets: {len(export_errors)}")

    report += [
        "",
        "========== 5. BUILD SCRIPT INVENTORY ==========",
    ]

    build_packages = []
    for name, path, data in manifests:
        scripts = data.get("scripts") or {}
        if isinstance(scripts, dict) and scripts.get("build"):
            build_packages.append((name, path.parent, scripts["build"]))
            report.append(
                f"BUILD: {name}\t{rel(path.parent)}\t{scripts['build']}"
            )
        else:
            report.append(f"NO BUILD SCRIPT: {name}\t{rel(path.parent)}")

    report.append(f"Packages with build scripts: {len(build_packages)}")

    report += [
        "",
        "========== 6. INDEPENDENT PACKAGE BUILDS ==========",
        "Each package is executed separately.",
        "No Turbo task graph. No fail-fast. Every package gets an attempt.",
        "",
    ]

    LOG.write_text("\n".join(report) + "\n", encoding="utf-8")

    results = []

    for index, (name, directory, script) in enumerate(build_packages, 1):
        header = (
            f"\n{'=' * 90}\n"
            f"[{index}/{len(build_packages)}] BUILD {name}\n"
            f"Directory: {rel(directory)}\n"
            f"Script: {script}\n"
            f"{'=' * 90}\n"
        )

        print(header, flush=True)
        with LOG.open("a", encoding="utf-8") as log:
            log.write(header)

        try:
            result = subprocess.run(
                ["pnpm", "run", "build"],
                cwd=directory,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            output = result.stdout or ""
            code = result.returncode
        except Exception as exc:
            output = f"BUILD EXECUTION ERROR: {exc}\n"
            code = 127

        with LOG.open("a", encoding="utf-8") as log:
            log.write(output)
            log.write(f"\nBUILD EXIT CODE: {code}\n")

        print(output, end="", flush=True)
        print(f"\n[{name}] exit={code}", flush=True)
        results.append((name, code))

    with LOG.open("a", encoding="utf-8") as log:
        log.write("\n========== 7. FINAL BUILD SUMMARY ==========\n")
        for name, code in results:
            log.write(f"{'PASS' if code == 0 else 'FAIL'}\t{name}\t{code}\n")

        passed = sum(code == 0 for _, code in results)
        failed = len(results) - passed
        log.write(f"\nTOTAL: {len(results)}\n")
        log.write(f"PASSED: {passed}\n")
        log.write(f"FAILED: {failed}\n")
        log.write(f"REPORT: {LOG}\n")

    print(f"\nAudit complete: {LOG}")
    print(f"Packages built: {len(results)}")
    print(f"Passed: {sum(code == 0 for _, code in results)}")
    print(f"Failed: {sum(code != 0 for _, code in results)}")

    return 1 if any(code != 0 for _, code in results) else 0

if __name__ == "__main__":
    raise SystemExit(main())
