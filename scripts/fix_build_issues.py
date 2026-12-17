
#!/usr/bin/env python3

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"


def log(message=""):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def run(command):
    log("$ " + " ".join(command))
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    output = result.stdout or ""
    print(output, end="", flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)
        if output and not output.endswith("\n"):
            f.write("\n")

    if result.returncode:
        raise RuntimeError(
            f"命令失败，退出码 {result.returncode}: {' '.join(command)}"
        )


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main():
    LOG.write_text("", encoding="utf-8")
    log("Build migration fixes")
    log(f"Repository: {ROOT}")

    core_dir = ROOT / "packages/docs-core/src"
    remote_manifest = ROOT / "packages/docs-mdx-remote/package.json"
    remote_config = ROOT / "packages/docs-mdx-remote/tsdown.config.ts"
    radix_manifest = ROOT / "packages/docs-radix-ui/package.json"
    radix_config = ROOT / "packages/docs-radix-ui/tsdown.config.ts"
    lockfile = ROOT / "pnpm-lock.yaml"

    for path in [
        core_dir,
        remote_manifest,
        remote_config,
        radix_manifest,
        radix_config,
        lockfile,
    ]:
        if not path.exists():
            raise RuntimeError(f"缺少文件：{path.relative_to(ROOT)}")

    remote_data = read_json(remote_manifest)
    remote_sections = [
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ]

    if not any(
        remote_data.get(section, {}).get("docs-core")
        for section in remote_sections
    ):
        raise RuntimeError(
            "docs-mdx-remote/package.json 中没有 docs-core 声明"
        )

    remote_config_text = remote_config.read_text(encoding="utf-8")
    old_bundle_path = "fumadocs-core/content/md/frontmatter"

    if old_bundle_path not in remote_config_text:
        raise RuntimeError(
            "没有找到 docs-mdx-remote 中预期的旧 bundle 路径"
        )

    radix_data = read_json(radix_manifest)
    radix_config_text = radix_config.read_text(encoding="utf-8")

    if not re.search(r"""from\s*['"]tinyexec['"]""", radix_config_text):
        raise RuntimeError("docs-radix-ui 没有 tinyexec 导入")

    if "tinyexec" not in radix_data.get("devDependencies", {}):
        lock_text = lockfile.read_text(encoding="utf-8")
        if "tinyexec@1.5.1" not in lock_text:
            raise RuntimeError("lockfile 中没有找到 tinyexec@1.5.1")

    # 1. docs-core: update old shared directory references.
    shared_pattern = re.compile(
        r"""(?P<quote>['"])(?P<prefix>(?:\.\./)+)shared/"""
    )

    changed_count = 0

    for path in sorted(core_dir.rglob("*")):
        if not path.is_file() or path.suffix not in {
            ".ts", ".tsx", ".js", ".jsx"
        }:
            continue

        original = path.read_text(encoding="utf-8")
        updated, count = shared_pattern.subn(
            lambda m: (
                f"{m.group('quote')}"
                f"{m.group('prefix')}docs-shared/"
            ),
            original,
        )

        if count:
            path.write_text(updated, encoding="utf-8")
            changed_count += count
            log(
                f"[docs-core] {path.relative_to(ROOT)}: "
                f"{count} reference(s)"
            )

    log(f"[docs-core] Updated references: {changed_count}")

    # 2. docs-mdx-remote: update old package path.
    remote_config_text = remote_config_text.replace(
        old_bundle_path,
        "docs-core/content/md/frontmatter",
    )
    remote_config.write_text(remote_config_text, encoding="utf-8")
    log("[docs-mdx-remote] Updated fumadocs-core bundle path")

    # Remove any old workspace package declaration if present.
    for section in remote_sections:
        entries = remote_data.get(section)
        if isinstance(entries, dict) and "fumadocs-core" in entries:
            entries.pop("fumadocs-core")
            log(
                f"[docs-mdx-remote] Removed "
                f"{section}.fumadocs-core"
            )

    write_json(remote_manifest, remote_data)

    # 3. docs-radix-ui: declare tinyexec because tsdown config uses it.
    radix_dev = radix_data.setdefault("devDependencies", {})
    if "tinyexec" not in radix_dev:
        radix_dev["tinyexec"] = "^1.4.0"
        write_json(radix_manifest, radix_data)
        log("[docs-radix-ui] Added tinyexec ^1.4.0")
    else:
        log(
            "[docs-radix-ui] tinyexec already declared: "
            + radix_dev["tinyexec"]
        )

    # 4. Verify.
    remaining = []

    for path in core_dir.rglob("*"):
        if path.is_file() and path.suffix in {
            ".ts", ".tsx", ".js", ".jsx"
        }:
            if shared_pattern.search(path.read_text(encoding="utf-8")):
                remaining.append(str(path.relative_to(ROOT)))

    if "fumadocs-core/" in remote_config.read_text(encoding="utf-8"):
        remaining.append(str(remote_config.relative_to(ROOT)))

    remote_data = read_json(remote_manifest)
    if any(
        "fumadocs-core" in remote_data.get(section, {})
        for section in remote_sections
    ):
        remaining.append(str(remote_manifest.relative_to(ROOT)))

    radix_data = read_json(radix_manifest)
    if "tinyexec" not in radix_data.get("devDependencies", {}):
        remaining.append(str(radix_manifest.relative_to(ROOT)))

    if remaining:
        raise RuntimeError(
            "仍有未修复引用：\n" + "\n".join(remaining)
        )

    log("[verify] PASS")

    # 5. Update lockfile and refresh workspace links once.
    run(["pnpm", "install", "--lockfile-only"])
    run([
        "pnpm",
        "install",
        "--frozen-lockfile",
        "--ignore-scripts",
    ])

    # 6. Show changes.
    run([
        "git", "diff", "--",
        "packages/docs-core/src",
        "packages/docs-mdx-remote/package.json",
        "packages/docs-mdx-remote/tsdown.config.ts",
        "packages/docs-radix-ui/package.json",
        "pnpm-lock.yaml",
    ])

    log("修复完成，请重新运行 pnpm run build。")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"[ERROR] {exc}")
        sys.exit(1)
