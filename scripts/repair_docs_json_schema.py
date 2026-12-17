
from pathlib import Path
import hashlib
import json
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/json-schema"
TARGET = ROOT / "packages/docs-json-schema"
LOG = ROOT / "1.txt"

OLD = "@fumadocs/json-schema"
NEW = "docs-json-schema"


def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def repair_references():
    # 只恢复本次错误全局替换涉及的上游文件。
    paths = [
        "fumadocs-dev/pnpm-lock.yaml",
        "fumadocs-dev/apps/docs/package.json",
        "fumadocs-dev/apps/docs/content/docs/(framework)/[framework]/integrations/openapi/props.ts",
        "fumadocs-dev/apps/docs/content/docs/(framework)/[framework]/integrations/openapi/headless.ja.mdx",
        "fumadocs-dev/apps/docs/content/docs/(framework)/[framework]/integrations/openapi/headless.zh-TW.mdx",
        "fumadocs-dev/apps/docs/content/docs/(framework)/[framework]/integrations/openapi/headless.mdx",
        "fumadocs-dev/apps/docs/content/blog/openapi-v12.mdx",
    ]

    for relative in paths:
        path = ROOT / relative
        if not path.is_file():
            continue
        content = path.read_text(encoding="utf-8")
        restored = content.replace(NEW, OLD)
        if restored != content:
            path.write_text(restored, encoding="utf-8")
            log(f"Restored upstream reference: {relative}")

    # 修复迁移脚本自身被替换的源包名称。
    script = ROOT / "scripts/migrate_docs_json_schema.py"
    if script.is_file():
        content = script.read_text(encoding="utf-8")
        content = content.replace(
            'OLD_PACKAGE_NAME = "docs-json-schema"',
            'OLD_PACKAGE_NAME = "@fumadocs/json-schema"',
        )
        script.write_text(content, encoding="utf-8")
        log("Repaired migration script source package name.")


def verify():
    if not SOURCE.is_dir() or not TARGET.is_dir():
        raise RuntimeError("Source or target package directory is missing.")

    source_manifest = json.loads(
        (SOURCE / "package.json").read_text(encoding="utf-8")
    )
    target_manifest = json.loads(
        (TARGET / "package.json").read_text(encoding="utf-8")
    )

    if target_manifest.get("name") != NEW:
        raise RuntimeError(
            f"Wrong target package name: {target_manifest.get('name')}"
        )

    if source_manifest.get("name") != OLD:
        raise RuntimeError(
            f"Unexpected source package name: {source_manifest.get('name')}"
        )

    # CHANGELOG 是文档，不参与包结构完整性判定。
    # package.json 和 tsconfig.json 是明确允许修改的文件。
    ignored = {"package.json", "tsconfig.json", "CHANGELOG.md"}
    mismatches = []

    for path in SOURCE.rglob("*"):
        if not path.is_file():
            continue

        relative = path.relative_to(SOURCE)
        if relative.as_posix() in ignored:
            continue

        target_file = TARGET / relative
        if not target_file.is_file():
            mismatches.append(f"Missing: {relative}")
        elif digest(path) != digest(target_file):
            mismatches.append(f"Different: {relative}")

    for path in TARGET.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(TARGET)
        if relative.as_posix() not in ignored and not (SOURCE / relative).is_file():
            mismatches.append(f"Unexpected: {relative}")

    # 检查 tsconfig 继承路径。
    target_tsconfig = json.loads(
        (TARGET / "tsconfig.json").read_text(encoding="utf-8")
    )
    if target_tsconfig.get("extends") != "docs-tsconfig/base.json":
        mismatches.append("tsconfig.json extends is not docs-tsconfig/base.json")

    # 检查内部 workspace 依赖。
    dependencies = {}
    dependencies.update(target_manifest.get("dependencies", {}))
    dependencies.update(target_manifest.get("devDependencies", {}))
    if dependencies.get("docs-tsconfig") != "workspace:*":
        mismatches.append("Missing docs-tsconfig workspace dependency")

    if mismatches:
        raise RuntimeError(
            "Package verification failed:\n  " + "\n  ".join(mismatches)
        )

    log("Package structure: PASS")
    log("Package identity: PASS")
    log("tsconfig inheritance: PASS")
    log("Workspace dependency: PASS")
    log("CHANGELOG excluded from byte-for-byte comparison.")


def main():
    log("")
    log("Repair: @fumadocs/json-schema -> docs-json-schema")
    log(f"Started: {datetime.now().astimezone().isoformat()}")
    log(f"Repository: {ROOT}")

    repair_references()
    verify()

    log("RESULT: docs-json-schema migration verified successfully.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
