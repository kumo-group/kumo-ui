
#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PACKAGES_DIR = ROOT / "packages"
LOG_FILE = ROOT / "1.txt"

DEPENDENCY_SECTIONS = (
    "dependencies",
    "devDependencies",
    "peerDependencies",
    "optionalDependencies",
)


class VerificationError(RuntimeError):
    pass


def log(message: str = "") -> None:
    print(message, flush=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def load_packages() -> dict[str, dict[str, Any]]:
    if not PACKAGES_DIR.is_dir():
        raise VerificationError(f"Missing directory: {PACKAGES_DIR}")

    packages: dict[str, dict[str, Any]] = {}

    for manifest_path in sorted(PACKAGES_DIR.glob("*/package.json")):
        package_dir = manifest_path.parent

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise VerificationError(
                f"Invalid package.json: {manifest_path}: {exc}"
            ) from exc

        name = manifest.get("name")
        if not isinstance(name, str) or not name:
            raise VerificationError(
                f"Missing package name: {manifest_path}"
            )

        if name in packages:
            raise VerificationError(f"Duplicate package name: {name}")

        packages[name] = {
            "name": name,
            "dir": package_dir,
            "manifest": manifest,
            "build": manifest.get("scripts", {}).get("build"),
        }

    return packages


def get_workspace_dependencies(
    package: dict[str, Any],
    packages: dict[str, dict[str, Any]],
) -> set[str]:
    manifest = package["manifest"]
    result: set[str] = set()

    for section in DEPENDENCY_SECTIONS:
        dependencies = manifest.get(section, {})
        if not isinstance(dependencies, dict):
            continue

        for dependency_name, version in dependencies.items():
            if not isinstance(version, str):
                continue

            if version.startswith("workspace:"):
                if dependency_name in packages:
                    result.add(dependency_name)

    result.discard(package["name"])
    return result


def build_order(
    packages: dict[str, dict[str, Any]],
) -> list[str]:
    dependencies = {
        name: get_workspace_dependencies(package, packages)
        for name, package in packages.items()
    }

    dependents: dict[str, set[str]] = defaultdict(set)
    indegree: dict[str, int] = {}

    for name, deps in dependencies.items():
        indegree[name] = len(deps)
        for dependency in deps:
            dependents[dependency].add(name)

    queue = deque(
        sorted(name for name, degree in indegree.items() if degree == 0)
    )

    result: list[str] = []

    while queue:
        name = queue.popleft()
        result.append(name)

        for dependent in sorted(dependents[name]):
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                queue.append(dependent)

    if len(result) != len(packages):
        remaining = sorted(
            name for name, degree in indegree.items() if degree > 0
        )
        raise VerificationError(
            "Workspace dependency cycle detected: "
            + ", ".join(remaining)
        )

    return result


def collect_export_targets(value: Any) -> list[str]:
    targets: list[str] = []

    if isinstance(value, str):
        if value.startswith("./"):
            targets.append(value)

    elif isinstance(value, dict):
        for child in value.values():
            targets.extend(collect_export_targets(child))

    elif isinstance(value, list):
        for child in value:
            targets.extend(collect_export_targets(child))

    return targets


def verify_exports(package: dict[str, Any]) -> None:
    manifest = package["manifest"]
    exports = manifest.get("exports")

    if exports is None:
        return

    targets = collect_export_targets(exports)
    missing: list[str] = []

    for target in sorted(set(targets)):
        # Pattern exports cannot be checked as literal paths.
        if "*" in target:
            continue

        # Ignore targets containing unresolved template placeholders.
        if "${" in target:
            continue

        resolved = (package["dir"] / target).resolve()

        try:
            resolved.relative_to(package["dir"].resolve())
        except ValueError:
            raise VerificationError(
                f"{package['name']}: export escapes package directory: "
                f"{target}"
            )

        if not resolved.exists():
            missing.append(target)

    if missing:
        raise VerificationError(
            f"{package['name']}: missing export targets: "
            + ", ".join(missing)
        )


def run_build(package: dict[str, Any], index: int, total: int) -> None:
    name = package["name"]
    package_dir = package["dir"]

    log()
    log("=" * 80)
    log(f"[BUILD {index}/{total}] {name}")
    log(f"Directory: {package_dir}")
    log(f"Command: pnpm run build")
    log("=" * 80)

    process = subprocess.Popen(
        ["pnpm", "run", "build"],
        cwd=package_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    assert process.stdout is not None

    for line in process.stdout:
        log(line.rstrip("\n"))

    return_code = process.wait()

    if return_code != 0:
        raise VerificationError(
            f"Build failed: {name}, exit code {return_code}"
        )

    verify_exports(package)
    log(f"BUILD PASS: {name}")
    log(f"EXPORTS PASS: {name}")


def main() -> int:
    log()
    log("#" * 80)
    log("Kumo package build verification")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")
    log("#" * 80)

    try:
        log()
        log("[1/4] Discovering packages")

        packages = load_packages()
        log(f"Packages discovered: {len(packages)}")

        buildable = {
            name: package
            for name, package in packages.items()
            if package["build"]
        }

        skipped = sorted(
            name for name, package in packages.items()
            if not package["build"]
        )

        log(f"Packages with build script: {len(buildable)}")
        log(f"Packages without build script: {len(skipped)}")

        if skipped:
            for name in skipped:
                log(f"  SKIP (no build script): {name}")

        log()
        log("[2/4] Resolving workspace dependency order")

        order = build_order(packages)
        build_order_names = [
            name for name in order if name in buildable
        ]

        log(f"Build order resolved: {len(build_order_names)} packages")

        for index, name in enumerate(build_order_names, 1):
            log(f"  {index:02d}. {name}")

        log()
        log("[3/4] Building packages")

        total = len(build_order_names)
        if total == 0:
            log("No packages have a build script")

        for index, name in enumerate(build_order_names, 1):
            run_build(buildable[name], index, total)

        log()
        log("[4/4] Summary")

        log(f"Discovered packages: {len(packages)}")
        log(f"Build passed: {total}")
        log(f"Skipped (no build script): {len(skipped)}")

        log()
        log("#" * 80)
        log("PACKAGE BUILD VERIFICATION SUCCESS")
        log("#" * 80)

        return 0

    except Exception as exc:
        log()
        log("#" * 80)
        log(f"PACKAGE BUILD VERIFICATION FAILED: {exc}")
        log("#" * 80)
        return 1


if __name__ == "__main__":
    sys.exit(main())
