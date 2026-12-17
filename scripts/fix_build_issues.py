
#!/usr/bin/env python3

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"


def log(message=""):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main():
    LOG.write_text("", encoding="utf-8")

    log("Fix migrated package references")
    log(f"Repository: {ROOT}")

    packages = ROOT / "packages"
    shared = packages / "shared"
    docs_shared = packages / "docs-shared"

    if not docs_shared.is_dir():
        raise RuntimeError("packages/docs-shared 不存在")

    if shared.exists():
        raise RuntimeError(
            "packages/shared 仍然存在，请先确认目录迁移状态"
        )

    # 1. Fix all relative imports that resolve to packages/shared.
    pattern = re.compile(
        r"""(?P<quote>['"])(?P<path>\.{1,2}/[^'"]+)(?P=quote)"""
    )

    changed_files = 0
    changed_refs = 0

    text_extensions = {
        ".ts", ".tsx", ".js", ".jsx",
        ".mjs", ".cjs", ".json",
    }

    for file in sorted(packages.rglob("*")):
        if not file.is_file() or file.suffix not in text_extensions:
            continue

        try:
            original = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        def replace(match):
            nonlocal changed_refs

            import_path = match.group("path")
            resolved = (file.parent / import_path).resolve()

            try:
                relative = resolved.relative_to(shared.resolve())
            except ValueError:
                return match.group(0)

            new_target = docs_shared / relative
            new_import = Path(
                __import__("os").path.relpath(
                    new_target,
                    file.parent,
                )
            ).as_posix()

            if not new_import.startswith("."):
                new_import = "./" + new_import

            changed_refs += 1
            log(
                f"[shared] {file.relative_to(ROOT)}: "
                f"{import_path} -> {new_import}"
            )

            return (
                match.group("quote")
                + new_import
                + match.group("quote")
            )

        updated = pattern.sub(replace, original)

        if updated != original:
            file.write_text(updated, encoding="utf-8")
            changed_files += 1

    log(
        f"[shared] Updated {changed_refs} references "
        f"in {changed_files} files"
    )

    # 2. Fix docs-core runtime import.
    remark_image = (
        packages / "docs-core/src/mdx-plugins/remark-image.ts"
    )

    content = remark_image.read_text(encoding="utf-8")
    old = "@fumari/image-size"
    new = "docs-image-size"

    if old in content:
        content = content.replace(old, new)
        remark_image.write_text(content, encoding="utf-8")
        log(f"[docs-core] {old} -> {new}")

    # 3. Fix docs-core peerDependenciesMeta key.
    manifest = packages / "docs-core/package.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))

    metadata = data.get("peerDependenciesMeta", {})

    if "@fumari/oxc-wasm" in metadata:
        if "docs-oxc-wasm" in metadata:
            raise RuntimeError(
                "docs-oxc-wasm metadata 已存在，不能自动合并"
            )

        metadata["docs-oxc-wasm"] = metadata.pop(
            "@fumari/oxc-wasm"
        )

        manifest.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        log("[docs-core] Updated peerDependenciesMeta key")

    # 4. Verify no package-level shared imports remain.
    remaining = []

    for file in sorted(packages.rglob("*")):
        if not file.is_file() or file.suffix not in text_extensions:
            continue

        try:
            content = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        for match in pattern.finditer(content):
            resolved = (file.parent / match.group("path")).resolve()
            try:
                resolved.relative_to(shared.resolve())
                remaining.append(
                    f"{file.relative_to(ROOT)}: {match.group('path')}"
                )
            except ValueError:
                pass

    content = remark_image.read_text(encoding="utf-8")
    if "@fumari/image-size" in content:
        remaining.append("docs-core: old image-size import")

    data = json.loads(manifest.read_text(encoding="utf-8"))
    if "@fumari/oxc-wasm" in data.get("peerDependenciesMeta", {}):
        remaining.append("docs-core: old oxc-wasm metadata")

    if remaining:
        raise RuntimeError(
            "仍有旧引用：\n" + "\n".join(remaining)
        )

    log("[verify] PASS")

    # 5. Show diff.
    import subprocess

    result = subprocess.run(
        ["git", "diff", "--", "packages"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    print(result.stdout, end="", flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(result.stdout)

    if result.returncode:
        raise RuntimeError("git diff 执行失败")

    log("修复完成。")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"[ERROR] {exc}")
        sys.exit(1)
