
#!/usr/bin/env python3
"""Inspect DataTable export targets and consumer module resolution."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"
UI = ROOT / "packages/ui"
WEB = ROOT / "apps/web"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"[MISSING] {path.relative_to(ROOT)}")
    except Exception as exc:
        print(f"[ERROR] {path.relative_to(ROOT)}: {exc}")
    return None


def show_file(path: Path, limit: int = 180):
    print(f"\n--- {path.relative_to(ROOT)} ---")
    if not path.is_file():
        print("[MISSING]")
        return
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for number, line in enumerate(lines[:limit], 1):
        print(f"{number:4}: {line}")
    if len(lines) > limit:
        print(f"... truncated, total {len(lines)} lines")


def run(command: list[str]):
    print(f"\n$ {' '.join(command)}")
    result = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, check=False
    )
    print(f"exit code: {result.returncode}")
    if result.stdout:
        print(result.stdout[-12000:])
    if result.stderr:
        print("[stderr]")
        print(result.stderr[-6000:])


def main():
    print("=" * 72)
    print("DataTable resolution inspection")
    print(datetime.now().astimezone().isoformat())
    print("=" * 72)

    print("\n=== 1. UI package exports ===")
    ui_package = read_json(UI / "package.json") or {}
    print("package:", ui_package.get("name"))
    print("version:", ui_package.get("version"))

    exports = ui_package.get("exports", {})
    for key in ("./components/data-table", "./components/data-table/*"):
        print(f"{key}: {exports.get(key)}")

    print("\n=== 2. Export target files ===")
    for key in ("./components/data-table", "./components/data-table/*"):
        entry = exports.get(key)
        if not isinstance(entry, dict):
            continue
        for condition in ("types", "import", "require"):
            target = entry.get(condition)
            if not target:
                continue
            path = UI / target
            print(f"\n{key} [{condition}] -> {target}")
            print("exists:", path.is_file())
            if path.is_file() and condition == "types":
                show_file(path)

    print("\n=== 3. DataTable source barrel ===")
    show_file(UI / "src/components/data-table/index.ts")
    show_file(UI / "src/components/data-table/data-table.tsx", 100)

    print("\n=== 4. Local dist directory ===")
    dist = UI / "dist/components/data-table"
    if not dist.exists():
        print("[MISSING] packages/ui/dist/components/data-table")
    else:
        for path in sorted(dist.glob("*")):
            print(f"{path.relative_to(ROOT)} ({path.stat().st_size} bytes)")

    print("\n=== 5. Consumer package manifests ===")
    for path in (ROOT / "package.json", WEB / "package.json",
                 ROOT / "apps/registry-test/package.json"):
        package = read_json(path)
        if package is None:
            continue
        print(f"\n{path.relative_to(ROOT)}")
        print("name:", package.get("name"))
        print("scripts:", json.dumps(package.get("scripts", {}), ensure_ascii=False))
        for section in ("dependencies", "devDependencies", "peerDependencies"):
            deps = package.get(section, {})
            if "@kumo-group/ui" in deps:
                print(f"{section}.@kumo-group/ui:", deps["@kumo-group/ui"])

    print("\n=== 6. TypeScript and Vite configuration ===")
    config_names = (
        "tsconfig.json", "tsconfig.app.json", "tsconfig.node.json",
        "vite.config.ts", "vite.config.mts",
    )
    for base in (WEB, UI):
        for name in config_names:
            path = base / name
            if path.is_file():
                show_file(path, 140)

    print("\n=== 7. Lockfile importer references ===")
    lock = ROOT / "pnpm-lock.yaml"
    if lock.is_file():
        lines = lock.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if line.strip() in ("apps/web:", "apps/registry-test:", "packages/ui:"):
                print("\n".join(lines[i:i + 18]))
    else:
        print("[MISSING] pnpm-lock.yaml")

    print("\n=== 8. Node package resolution from apps/web ===")
    node_script = r"""
const fs = require('node:fs');
const path = require('node:path');
const base = process.cwd();
const id = '@kumo-group/ui/components/data-table';
console.log('cwd:', base);
try {
  console.log('require.resolve:', require.resolve(id));
} catch (e) {
  console.log('require.resolve error:', e.code, e.message);
}
const pkg = path.resolve(base, 'node_modules/@kumo-group/ui/package.json');
console.log('package.json:', fs.existsSync(pkg) ? fs.realpathSync(pkg) : 'MISSING');
try {
  const p = JSON.parse(fs.readFileSync(pkg, 'utf8'));
  console.log('package version:', p.version);
  console.log('subpath export:', JSON.stringify(p.exports?.['./components/data-table']));
} catch (e) {
  console.log('package read error:', e.message);
}
"""
    run(["node", "-e", node_script] if False else [
        "node", "-e", node_script
    ]) if False else None

    result = subprocess.run(
        ["node", "-e", node_script],
        cwd=WEB, capture_output=True, text=True, check=False
    )
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    print("exit code:", result.returncode)

    print("\n=== 9. TypeScript version ===")
    run(["pnpm", "--filter", ui_package.get("name", "@kumo-group/ui"),
         "exec", "tsc", "--version"])


if __name__ == "__main__":
    import contextlib
    import io

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        main()

    report = (
        "\n\n" + "=" * 72
        + "\nDataTable resolution inspection\n"
        + buffer.getvalue()
    )
    print(report, end="")
    with LOG.open("a", encoding="utf-8") as log:
        log.write(report)
