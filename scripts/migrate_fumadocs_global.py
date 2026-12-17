
#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path.cwd().resolve()
LOG = ROOT / "1.txt"

# 全局替换前的 Git 基准版本：从这个提交读取原始包名。
BASE = "90a58a8a445ada1a5a3e3575e7e539ada37aebb6"

SKIP_DIRS = {
    ".git", "node_modules", ".next", ".turbo", "dist", "build",
    ".output", ".cache", "coverage", ".venv", "venv",
}

TEXT_SUFFIXES = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".json", ".jsonc", ".yaml", ".yml", ".toml",
    ".md", ".mdx", ".txt", ".html", ".css", ".scss",
    ".sass", ".less", ".sh", ".py", ".go", ".rs",
    ".c", ".h", ".cc", ".cpp", ".hpp", ".cmake",
    ".xml", ".svg", ".snap", ".sql", ".graphql",
    ".gql", ".astro", ".vue", ".svelte",
}

# 这些是已确认不属于内部包名的字符串。
RESTORE = {
    "typesense-fumadocs-adapter": "typesense-fumadocs-adapter",
    "https://github.com/fuma-nama/fumadocs/issues":
        "https://github.com/fuma-nama/fumadocs/issues",
}

def run_git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Git command failed")
    return result.stdout

def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def manifest_name(content: str, label: str) -> str:
    try:
        data = json.loads(content)
    except Exception as exc:
        raise RuntimeError(f"Invalid JSON: {label}: {exc}")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise RuntimeError(f"Missing package name: {label}")
    return name.strip()

def git_manifest(path: str) -> str:
    return run_git("show", f"{BASE}:{path}")

def build_mapping() -> tuple[dict[str, str], set[str]]:
    # 读取基准提交中的原始上游包目录。
    tree = run_git(
        "ls-tree", "-r", "--name-only", BASE,
        "--", "fumadocs-dev/packages"
    )

    old_manifests = [
        p for p in tree.splitlines()
        if p.endswith("/package.json")
        and p.count("/") == 3
    ]

    if not old_manifests:
        raise RuntimeError(
            f"在基准提交 {BASE} 中找不到 "
            "fumadocs-dev/packages/*/package.json"
        )

    mapping: dict[str, str] = {}
    actual_names: set[str] = set()
    matched_dirs: set[str] = set()

    # 当前 workspace 的真实包名。
    current_manifests = sorted(
        (ROOT / "packages").glob("docs-*/package.json")
    )

    if not current_manifests:
        raise RuntimeError("没有找到 packages/docs-*/package.json")

    for path in current_manifests:
        actual_names.add(manifest_name(
            path.read_text(encoding="utf-8"),
            str(path.relative_to(ROOT))
        ))

    for old_path in old_manifests:
        # fumadocs-dev/packages/<目录>/package.json
        relative = Path(old_path).relative_to("fumadocs-dev/packages")
        package_dir = relative.parts[0]
        current_manifest = (
            ROOT / "packages" / f"docs-{package_dir}" / "package.json"
        )

        if not current_manifest.is_file():
            raise RuntimeError(
                f"原始包 {old_path} 没有对应的新包目录："
                f"{current_manifest.relative_to(ROOT)}"
            )

        old_name = manifest_name(
            git_manifest(old_path), old_path
        )
        new_name = manifest_name(
            current_manifest.read_text(encoding="utf-8"),
            str(current_manifest.relative_to(ROOT))
        )

        matched_dirs.add(package_dir)

        if old_name != new_name:
            if old_name in mapping and mapping[old_name] != new_name:
                raise RuntimeError(
                    f"旧包名映射冲突：{old_name} -> "
                    f"{mapping[old_name]} / {new_name}"
                )
            mapping[old_name] = new_name

    # 确认每个当前 docs-* 包都能在原始上游清单中找到对应项。
    expected_dirs = {
        p.parent.name[len("docs-"):]
        for p in current_manifests
    }
    missing = sorted(expected_dirs - matched_dirs)

    if missing:
        raise RuntimeError(
            "以下新包没有对应的原始上游 manifest："
            + ", ".join(missing)
        )

    if len(set(mapping.values())) != len(mapping):
        raise RuntimeError("多个旧包名映射到了同一个新包名")

    invalid = sorted(set(mapping.values()) - actual_names)
    if invalid:
        raise RuntimeError(
            "映射目标不是当前 workspace 的真实包名："
            + ", ".join(invalid)
        )

    return mapping, actual_names

def iter_files():
    for base, dirs, files in os.walk(ROOT):
        rel = Path(base).relative_to(ROOT)

        dirs[:] = [
            d for d in dirs
            if d not in SKIP_DIRS and d != "fumadocs-dev"
        ]

        for filename in files:
            path = Path(base) / filename

            if path.is_symlink():
                continue

            if (
                path.suffix.lower() in TEXT_SUFFIXES
                or filename in {
                    "Dockerfile", "Makefile", ".npmrc",
                    ".nvmrc", ".gitignore", ".prettierrc",
                }
            ):
                yield path

def replace_exact_package(text: str, old: str, new: str):
    # 支持 package/subpath，但不匹配更长的包名。
    pattern = re.compile(
        r"(?<![A-Za-z0-9._-])"
        + re.escape(old)
        + r"(?![A-Za-z0-9._-])"
    )
    return pattern.subn(lambda _: new, text)

def replace_scoped_internal(text: str, actual_names: set[str]):
    # 修复误加的 @kumo-group scope。
    # 只处理实际存在的 docs-* workspace 包。
    pattern = re.compile(
        r"(?<![A-Za-z0-9._-])@kumo-group/(docs-[A-Za-z0-9._-]+)"
        r"(?![A-Za-z0-9._-])"
    )

    def replacement(match):
        candidate = match.group(1)
        return candidate if candidate in actual_names else match.group(0)

    return pattern.subn(replacement, text)

def main() -> int:
    if not (ROOT / ".git").exists():
        print("请在 kumo-ui 仓库根目录运行。", file=sys.stderr)
        return 2

    if not (ROOT / "pnpm-workspace.yaml").is_file():
        print("找不到 pnpm-workspace.yaml。", file=sys.stderr)
        return 2

    LOG.write_text(
        "Fumadocs global migration\n"
        f"Started: {datetime.now().astimezone().isoformat()}\n"
        f"Repository: {ROOT}\n"
        f"Baseline: {BASE}\n\n",
        encoding="utf-8",
    )

    try:
        run_git("cat-file", "-e", f"{BASE}^{{commit}}")

        mapping, actual_names = build_mapping()

        log(f"映射数量：{len(mapping)}")
        for old, new in sorted(mapping.items()):
            log(f"  {old} -> {new}")

        if not mapping:
            raise RuntimeError("没有发现需要替换的包名，已中止。")

        # 先完整扫描并生成修改计划，不在扫描过程中写文件。
        changes = []
        scanned = 0

        for path in iter_files():
            try:
                original = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            updated = original
            replacements = 0

            for old, new in sorted(
                mapping.items(), key=lambda item: -len(item[0])
            ):
                updated, count = replace_exact_package(
                    updated, old, new
                )
                replacements += count

            updated, scoped_count = replace_scoped_internal(
                updated, actual_names
            )
            replacements += scoped_count

            for bad, good in RESTORE.items():
                updated = updated.replace(bad, good)

            # fumadocs-dev 是真实目录，不是重命名后的包。
            updated = re.sub(
                r"(?<![\w.-])docs-dev(?=/packages/docs-shared/)",
                "fumadocs-dev",
                updated,
            )

            if updated != original:
                changes.append((path, updated, replacements))

            scanned += 1

        log(f"扫描文本文件：{scanned}")
        log(f"待修改文件：{len(changes)}")

        for path, _, count in changes:
            log(
                f"  UPDATE {path.relative_to(ROOT)} "
                f"(包名替换 {count} 次)"
            )

        # 修改文件。
        for path, updated, _ in changes:
            path.write_text(updated, encoding="utf-8")

        # 只删除文件名严格等于 CHANGELOG.md 的文件。
        changelogs = sorted(
            p for p in ROOT.rglob("CHANGELOG.md")
            if p.is_file()
            and not any(
                part in SKIP_DIRS
                for part in p.relative_to(ROOT).parts
            )
        )

        log(f"待删除 CHANGELOG.md：{len(changelogs)}")

        for path in changelogs:
            log(f"  DELETE {path.relative_to(ROOT)}")
            path.unlink()

        # 全仓库验证。
        errors = []

        for path in iter_files():
            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            for old in mapping:
                pattern = (
                    r"(?<![A-Za-z0-9._-])"
                    + re.escape(old)
                    + r"(?![A-Za-z0-9._-])"
                )
                if re.search(pattern, content):
                    errors.append(
                        f"旧包名残留：{path.relative_to(ROOT)}: {old}"
                    )

            if "typesense-fumadocs-adapter" in content:
                errors.append(
                    f"第三方依赖名称错误：{path.relative_to(ROOT)}"
                )

            if "https://github.com/fuma-nama/fumadocs/issues" in content:
                errors.append(
                    f"GitHub URL 错误：{path.relative_to(ROOT)}"
                )

            if re.search(
                r"(?<![\w.-])docs-dev(?=/packages/docs-shared/)",
                content
            ):
                errors.append(
                    f"docs-dev 路径残留：{path.relative_to(ROOT)}"
                )

            scoped = re.findall(
                r"(?<![\w.-])@kumo-group/(docs-[A-Za-z0-9._-]+)",
                content
            )
            for name in scoped:
                if name[ len("@kumo-group/"):] in actual_names:
                    errors.append(
                        f"错误的内部包 scope："
                        f"{path.relative_to(ROOT)}: {name}"
                    )

        remaining = [
            p for p in ROOT.rglob("CHANGELOG.md")
            if p.is_file()
            and not any(
                part in SKIP_DIRS
                for part in p.relative_to(ROOT).parts
            )
        ]

        for path in remaining:
            errors.append(
                f"CHANGELOG.md 未删除：{path.relative_to(ROOT)}"
            )

        # 确认 docs-changelog 包仍然存在。
        changelog_package = ROOT / "packages/docs-changelog/package.json"
        if not changelog_package.is_file():
            errors.append("docs-changelog 包缺失")

        if errors:
            log("VALIDATION: FAIL")
            for error in errors:
                log("  ERROR " + error)
            return 1

        log("VALIDATION: PASS")
        log("docs-changelog 包保留。")
        log("仅删除 CHANGELOG.md，没有删除其他 changelog 源码。")
        return 0

    except Exception as exc:
        log(f"ABORTED: {exc}")
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
