
#!/usr/bin/env python3
"""Read-only consistency audit for Kumo UI, Theme and Registry."""

from datetime import datetime
from pathlib import Path
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"

REPORT = []

def out(value=""):
    REPORT.append(str(value))

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        out(f"[READ ERROR] {path.relative_to(ROOT)}: {exc}")
        return {}

def relative(path):
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)

def flatten_targets(value, prefix=""):
    """Collect package export targets recursively."""
    result = []
    if isinstance(value, str):
        result.append((prefix, value))
    elif isinstance(value, dict):
        for key, child in value.items():
            result.extend(flatten_targets(child, f"{prefix}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            result.extend(flatten_targets(child, f"{prefix}[{index}]"))
    return result

def resolve_export_target(package_dir, target):
    if not target.startswith("./"):
        return None
    return package_dir / target[2:]

def audit_package(package_dir):
    manifest_path = package_dir / "package.json"
    if not manifest_path.exists():
        out(f"[MISSING] {relative(manifest_path)}")
        return {}

    manifest = read_json(manifest_path)
    name = manifest.get("name", "<unnamed>")
    version = manifest.get("version", "<unknown>")
    exports = manifest.get("exports", {})
    files = manifest.get("files", [])

    out()
    out("=" * 72)
    out(f"PACKAGE: {name}@{version}")
    out(f"PATH: {relative(package_dir)}")
    out("=" * 72)
    out(f"files: {json.dumps(files, ensure_ascii=False)}")
    out(f"main: {manifest.get('main')}")
    out(f"module: {manifest.get('module')}")
    out(f"types: {manifest.get('types')}")
    out(f"scripts: {json.dumps(manifest.get('scripts', {}), ensure_ascii=False)}")
    out(f"exports entries: {len(exports) if isinstance(exports, dict) else 'invalid'}")

    missing = []
    checked = 0

    if not isinstance(exports, dict):
        out("[ERROR] exports is not an object")
        return manifest

    for export_key, export_value in exports.items():
        out()
        out(f"EXPORT {export_key}")
        targets = flatten_targets(export_value)

        if not targets:
            out("  [WARN] no string targets found")
            continue

        for condition, target in targets:
            checked += 1
            label = f"{condition or '<direct>'}: {target}"

            if "*" in target:
                base = target.split("*", 1)[0]
                base_path = resolve_export_target(package_dir, base)
                if base_path and base_path.exists():
                    out(f"  [PATTERN] {label}")
                    out(f"    base exists: {relative(base_path)}")
                else:
                    out(f"  [WARN] pattern base missing: {label}")
                    missing.append(label)
                continue

            target_path = resolve_export_target(package_dir, target)
            if target_path is None:
                out(f"  [EXTERNAL] {label}")
                continue

            if target_path.is_file():
                out(f"  [PASS] {label}")
            else:
                out(f"  [FAIL] {label}")
                missing.append(label)

    out()
    out(f"Export targets checked: {checked}")
    out(f"Missing export targets: {len(missing)}")
    for item in missing:
        out(f"  - {item}")

    dist = package_dir / "dist"
    if dist.exists():
        dist_files = sorted(p for p in dist.rglob("*") if p.is_file())
        out(f"Dist files: {len(dist_files)}")
        out("Dist sample:")
        for path in dist_files[:40]:
            out(f"  {relative(path)}")
        if len(dist_files) > 40:
            out(f"  ... {len(dist_files) - 40} more")
    else:
        out("[WARN] dist directory does not exist")

    return manifest

def scan_registry():
    out()
    out("=" * 72)
    out("REGISTRY INVENTORY")
    out("=" * 72)

    roots = [
        ROOT / "apps/registry",
        ROOT / "apps/registry-test",
        ROOT / "registry",
        ROOT / "packages/registry",
    ]

    found = []
    for base in roots:
        if base.exists():
            found.append(base)

    if not found:
        out("No conventional registry directory found.")
        out("Searching repository for registry-related files.")

    candidates = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {"node_modules", ".git", "dist", ".turbo"} for part in path.parts):
            continue
        if path.suffix.lower() not in {".json", ".yaml", ".yml", ".ts", ".tsx"}:
            continue
        name = path.name.lower()
        if "registry" in name or "component" in name:
            candidates.append(path)

    out(f"Registry/component-related files: {len(candidates)}")
    for path in sorted(candidates)[:120]:
        out(f"  {relative(path)}")
    if len(candidates) > 120:
        out(f"  ... {len(candidates) - 120} more")

    # Search package import references in registry-related source/config files.
    patterns = (
        "@kumo-group/ui/",
        "@kumo-group/theme/",
    )
    out()
    out("Package references in registry/component files:")
    for path in sorted(candidates):
        if path.suffix.lower() not in {".json", ".yaml", ".yml", ".ts", ".tsx"}:
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            if any(pattern in line for pattern in patterns):
                out(f"  {relative(path)}:{number}: {line.strip()[:300]}")

def audit_lockfile():
    out()
    out("=" * 72)
    out("PNPM LOCKFILE")
    out("=" * 72)

    path = ROOT / "pnpm-lock.yaml"
    if not path.exists():
        out("[MISSING] pnpm-lock.yaml")
        return

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    needles = (
        "apps/web:",
        "apps/registry-test:",
        "packages/ui:",
        "packages/theme:",
        "'@kumo-group/ui':",
        "'@kumo-group/theme':",
    )

    for index, line in enumerate(lines):
        if any(line.strip() == needle for needle in needles):
            out(f"\n--- line {index + 1}: {line.strip()} ---")
            for item in lines[index:index + 14]:
                out(item)

def audit_workspace():
    out()
    out("=" * 72)
    out("WORKSPACE CONFIGURATION")
    out("=" * 72)

    for name in ("pnpm-workspace.yaml", "package.json", "turbo.json"):
        path = ROOT / name
        if path.exists():
            out(f"\n--- {name} ---")
            content = path.read_text(encoding="utf-8", errors="replace")
            out(content[:12000])

    for name in (
        "packages/ui/package.json",
        "packages/theme/package.json",
        "apps/registry-test/package.json",
    ):
        path = ROOT / name
        if path.exists():
            manifest = read_json(path)
            out(f"\n--- {name} dependency summary ---")
            out(f"name: {manifest.get('name')}")
            out(f"version: {manifest.get('version')}")
            for section in ("dependencies", "devDependencies", "peerDependencies"):
                deps = manifest.get(section, {})
                selected = {
                    key: value for key, value in deps.items()
                    if key.startswith("@kumo-group/")
                }
                if selected:
                    out(f"{section}: {json.dumps(selected, ensure_ascii=False)}")

def main():
    out("=" * 72)
    out("KUMO PACKAGE CONSISTENCY AUDIT")
    out(datetime.now().astimezone().isoformat())
    out(f"Repository: {ROOT}")
    out("=" * 72)

    ui = audit_package(ROOT / "packages/ui")
    theme = audit_package(ROOT / "packages/theme")

    audit_workspace()
    scan_registry()
    audit_lockfile()

    out()
    out("=" * 72)
    out("AUDIT SUMMARY")
    out("=" * 72)
    out(f"UI package: {ui.get('name')}@{ui.get('version')}")
    out(f"Theme package: {theme.get('name')}@{theme.get('version')}")
    out("This audit is read-only; no files or dependencies were changed.")
    out("Pattern exports require consumer-level verification.")

if __name__ == "__main__":
    main()
    report = "\n".join(REPORT) + "\n"
    print(report, end="")
    with LOG.open("a", encoding="utf-8") as stream:
        stream.write("\n\n" + report)
