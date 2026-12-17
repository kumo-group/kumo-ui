
#!/usr/bin/env python3

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"


def log(message=""):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main():
    LOG.write_text("", encoding="utf-8")
    log("Fix remaining migrated package references")
    log(f"Repository: {ROOT}")

    # 1. docs-core: replace the old OXC package import.
    ts2js = ROOT / "packages/docs-core/src/mdx-plugins/remark-ts2js.ts"
    old_import = "@fumari/oxc-wasm"
    new_import = "docs-oxc-wasm"

    content = ts2js.read_text(encoding="utf-8")

    if old_import in content:
        content = content.replace(old_import, new_import)
        ts2js.write_text(content, encoding="utf-8")
        log(f"[docs-core] {old_import} -> {new_import}")
    elif new_import in content:
        log("[docs-core] OXC import already migrated")
    else:
        raise RuntimeError("remark-ts2js.ts 中找不到 OXC import")

    # 2. docs-ui: declare tinyexec used by tsdown.config.ts.
    ui_config = ROOT / "packages/docs-ui/tsdown.config.ts"
    ui_manifest = ROOT / "packages/docs-ui/package.json"

    config_text = ui_config.read_text(encoding="utf-8")
    if "from 'tinyexec'" not in config_text and 'from "tinyexec"' not in config_text:
        raise RuntimeError("docs-ui/tsdown.config.ts 中找不到 tinyexec import")

    data = read_json(ui_manifest)
    dev = data.setdefault("devDependencies", {})

    if "tinyexec" not in dev:
        dev["tinyexec"] = "^1.4.0"
        write_json(ui_manifest, data)
        log("[docs-ui] Added tinyexec ^1.4.0")
    else:
        log(f"[docs-ui] tinyexec already declared: {dev['tinyexec']}")

    # 3. Verify package names.
    content = ts2js.read_text(encoding="utf-8")
    if old_import in content or new_import not in content:
        raise RuntimeError("docs-core OXC import verification failed")

    data = read_json(ui_manifest)
    if "tinyexec" not in data.get("devDependencies", {}):
        raise RuntimeError("docs-ui tinyexec dependency verification failed")

    log("[verify] PASS")

    # 4. Update lockfile.
    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = result.stdout or ""
    print(output, end="", flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)

    if result.returncode:
        raise RuntimeError("pnpm install --lockfile-only failed")

    # 5. Show exact changes.
    result = subprocess.run(
        [
            "git", "diff", "--",
            "packages/docs-core/src/mdx-plugins/remark-ts2js.ts",
            "packages/docs-ui/package.json",
            "pnpm-lock.yaml",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    print(result.stdout, end="", flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(result.stdout)

    if result.returncode:
        raise RuntimeError("git diff failed")

    log("修复完成，请重新运行 pnpm run build。")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"[ERROR] {exc}")
        sys.exit(1)
