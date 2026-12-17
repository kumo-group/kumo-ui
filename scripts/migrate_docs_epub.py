#!/usr/bin/env python3

from copy import deepcopy
from datetime import datetime
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/epub"
TARGET = ROOT / "packages/docs-epub"
LOG = ROOT / "1.txt"

OLD_NAME = "docs-epub"
NEW_NAME = "docs-epub"

EXPECTED_FILES = {
    ".oxlintrc.json",
    "CHANGELOG.md",
    "package.json",
    "src/default-styles.ts",
    "src/image-resolver.ts",
    "src/index.ts",
    "src/markdown-to-html.ts",
    "src/toc-builder.ts",
    "src/types.ts",
    "test/chapter-links.test.ts",
    "test/download.test.ts",
    "test/export.test.ts",
    "test/image-resolver.test.ts",
    "test/markdown-to-html.test.ts",
    "tsconfig.json",
    "tsdown.config.ts",
}

CORE_REFERENCES = {
    "src/index.ts": 1,
    "src/markdown-to-html.ts": 1,
    "src/toc-builder.ts": 2,
    "src/types.ts": 1,
    "test/chapter-links.test.ts": 1,
    "test/download.test.ts": 1,
    "test/export.test.ts": 1,
}


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(directory):
    return {
        p.relative_to(directory).as_posix()
        for p in directory.rglob("*")
        if p.is_file()
    }


def expected_manifest():
    source = read_json(SOURCE / "package.json")

    if source.get("name") != OLD_NAME:
        raise RuntimeError(
            f"Unexpected upstream package name: {source.get('name')}"
        )

    expected = deepcopy(source)
    expected["name"] = NEW_NAME

    dev = expected.get("devDependencies", {})
    peer = expected.get("peerDependencies", {})

    for section, dependencies in (
        ("devDependencies", dev),
        ("peerDependencies", peer),
    ):
        if "docs-core" not in dependencies:
            raise RuntimeError(f"Missing {section}/docs-core")
        if "docs-core" in dependencies:
            raise RuntimeError(f"Unexpected existing docs-core in {section}")
        dependencies["docs-core"] = dependencies.pop("docs-core")

    if "docs-tsconfig" not in dev:
        raise RuntimeError("Missing devDependencies/docs-tsconfig")
    if "docs-tsconfig" in dev:
        raise RuntimeError("Unexpected existing docs-tsconfig")

    dev["docs-tsconfig"] = dev.pop("docs-tsconfig")

    return source, expected


def expected_tsconfig():
    source = read_json(SOURCE / "tsconfig.json")

    if source.get("extends") != "docs-tsconfig/base.json":
        raise RuntimeError(
            f"Unexpected TypeScript inheritance: {source.get('extends')}"
        )

    expected = deepcopy(source)
    expected["extends"] = "docs-tsconfig/base.json"
    return source, expected


def expected_source_text(relative):
    content = (SOURCE / relative).read_text(encoding="utf-8")
    count = content.count("docs-core")

    if count != CORE_REFERENCES[relative]:
        raise RuntimeError(
            f"{relative}: expected {CORE_REFERENCES[relative]} "
            f"Core references, found {count}"
        )

    return content.replace("docs-core", "docs-core")


def prepare_target():
    if not SOURCE.is_dir():
        raise RuntimeError(f"Upstream package not found: {SOURCE}")

    source_files = inventory(SOURCE)

    if source_files != EXPECTED_FILES:
        raise RuntimeError(
            "Unexpected upstream file inventory: "
            f"missing={sorted(EXPECTED_FILES - source_files)}, "
            f"extra={sorted(source_files - EXPECTED_FILES)}"
        )

    expected_manifest()
    expected_tsconfig()

    if TARGET.exists():
        target_files = inventory(TARGET)

        if target_files != EXPECTED_FILES:
            raise RuntimeError(
                "Existing target inventory mismatch; refusing to overwrite: "
                f"missing={sorted(EXPECTED_FILES - target_files)}, "
                f"extra={sorted(target_files - EXPECTED_FILES)}"
            )
    else:
        shutil.copytree(SOURCE, TARGET)

    log(f"Upstream files: {len(source_files)}")
    log("File inventory: PASS")


def apply_json(relative, source_data, expected_data):
    path = TARGET / relative
    current = read_json(path)

    if current == expected_data:
        return

    if current != source_data:
        raise RuntimeError(
            f"Unexpected existing changes; refusing to overwrite: {relative}"
        )

    write_json(path, expected_data)


def apply_text(relative):
    source_content = (SOURCE / relative).read_text(encoding="utf-8")
    expected_content = expected_source_text(relative)
    target_path = TARGET / relative

    current = target_path.read_text(encoding="utf-8")

    if current == expected_content:
        return

    if current != source_content:
        raise RuntimeError(
            f"Unexpected existing changes; refusing to overwrite: {relative}"
        )

    target_path.write_text(expected_content, encoding="utf-8")


def run(command):
    log("$ " + " ".join(command))

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.stdout:
        for line in result.stdout.rstrip().splitlines():
            log(line)

    if result.returncode:
        raise RuntimeError(
            f"Command failed with exit code {result.returncode}"
        )


def verify():
    source_files = inventory(SOURCE)
    target_files = inventory(TARGET)

    if source_files != target_files:
        raise RuntimeError("Package file inventory mismatch")

    source_manifest, expected = expected_manifest()
    actual = read_json(TARGET / "package.json")

    if actual != expected:
        raise RuntimeError("Package metadata mismatch")

    source_tsconfig, expected_tsconfig_data = expected_tsconfig()
    actual_tsconfig = read_json(TARGET / "tsconfig.json")

    if actual_tsconfig != expected_tsconfig_data:
        raise RuntimeError("TypeScript configuration mismatch")

    for relative in CORE_REFERENCES:
        actual_text = (TARGET / relative).read_text(encoding="utf-8")
        if actual_text != expected_source_text(relative):
            raise RuntimeError(f"Core reference mismatch: {relative}")

    changed_files = {
        "package.json",
        "tsconfig.json",
        *CORE_REFERENCES.keys(),
    }

    for relative in sorted(EXPECTED_FILES - changed_files):
        if digest(SOURCE / relative) != digest(TARGET / relative):
            raise RuntimeError(
                f"Unmodified upstream file changed: {relative}"
            )

    if actual["name"] != NEW_NAME:
        raise RuntimeError("Package identity mismatch")

    if actual["devDependencies"].get("docs-core") != "workspace:*":
        raise RuntimeError("docs-core workspace dependency mismatch")

    if actual["devDependencies"].get("docs-tsconfig") != "workspace:*":
        raise RuntimeError("docs-tsconfig workspace dependency mismatch")

    if actual["peerDependencies"].get("docs-core") != (
        source_manifest["peerDependencies"]["docs-core"]
    ):
        raise RuntimeError("docs-core peer dependency range mismatch")

    if actual_tsconfig["extends"] != "docs-tsconfig/base.json":
        raise RuntimeError("docs-tsconfig inheritance mismatch")

    log("Package identity: PASS")
    log("Workspace dependencies: PASS")
    log("Peer dependencies: PASS")
    log("TypeScript configuration: PASS")
    log("Core source and test references: PASS")
    log("CHANGELOG preserved: PASS")
    log("Tests and build configuration preserved: PASS")
    log("Unmodified upstream files: PASS")


def verify_lockfile():
    content = (ROOT / "pnpm-lock.yaml").read_text(encoding="utf-8")

    if "  packages/docs-epub:" not in content:
        raise RuntimeError("Lockfile importer not found: docs-epub")

    log("Lockfile importer: PASS")


def main():
    log()
    log(f"Migration: {OLD_NAME} -> {NEW_NAME}")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    log("[1/4] Checking upstream package")
    prepare_target()

    log("[2/4] Migrating package identity and Core references")

    source_manifest, manifest = expected_manifest()
    apply_json("package.json", source_manifest, manifest)

    source_tsconfig, docs-tsconfig = expected_tsconfig()
    apply_json("tsconfig.json", source_tsconfig, docs-tsconfig)

    for relative in CORE_REFERENCES:
        apply_text(relative)

    log("[3/4] Verifying migration")
    verify()

    log("[4/4] Updating root pnpm lockfile")
    run(["pnpm", "install", "--lockfile-only"])

    verify_lockfile()

    log("Migration result: SUCCESS")
    log(f"Source: {SOURCE.relative_to(ROOT)}")
    log(f"Target: {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)