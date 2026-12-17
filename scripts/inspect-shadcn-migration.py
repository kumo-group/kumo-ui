#!/usr/bin/env python3
"""Read-only audit for migrating shadcn-admin into the Kumo UI workspace.

Run from any directory:
  python3 scripts/inspect-shadcn-migration.py

The script does not modify project files. It writes:
  migration-audit.md
  migration-audit.json
at the Kumo repository root.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "shadcn-admin-main"
REPORT_MD = ROOT / "migration-audit.md"
REPORT_JSON = ROOT / "migration-audit.json"

SCAN_DIRS = [
    "src/components/ui",
    "src/components/data-table",
    "src/components/layout",
    "src/components",
    "src/context",
    "src/hooks",
    "src/lib",
    "src/styles",
]
CONFIG_FILES = [
    "package.json", "pnpm-workspace.yaml", "tsconfig.json", "turbo.json",
    "apps/web/package.json", "apps/web/tsconfig.json",
    "apps/web/tsconfig.app.json", "apps/web/vite.config.ts",
    "apps/web/components.json", "packages/ui/package.json",
    "packages/theme/package.json", "packages/ui/tsconfig.json",
    "packages/theme/tsconfig.json", "registry.json",
]
COMPARE_PAIRS = [
    ("shadcn-admin-main/src/components/ui/button.tsx",
     "packages/ui/src/components/button.tsx"),
    ("shadcn-admin-main/src/styles/index.css",
     "packages/ui/src/styles/globals.css"),
    ("shadcn-admin-main/src/styles/theme.css",
     "packages/theme/src/theme.css"),
]
IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[\s\S]*?\s+from\s+)?["']([^"']+)["']"""
)
DYNAMIC_RE = re.compile(r"""import\(\s*["']([^"']+)["']\s*\)""")
ALIAS_RE = re.compile(r"""["'](@/[^"']+)["']""")
PKG_RE = re.compile(r"""["']((?:@[^/]+/)?[^./][^"']*)["']""")

def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""

def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()

def collect_sources() -> list[Path]:
    found: set[Path] = set()
    for item in SCAN_DIRS:
        base = UPSTREAM / item
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.suffix in {".ts", ".tsx"} and p.is_file():
                found.add(p)
    return sorted(found)

def imports_for(path: Path) -> list[str]:
    src = read_text(path)
    vals = IMPORT_RE.findall(src) + DYNAMIC_RE.findall(src)
    return list(dict.fromkeys(vals))

def resolve_local(source: Path, spec: str) -> str | None:
    if spec.startswith("@/"):
        candidate = UPSTREAM / "src" / spec[2:]
    elif spec.startswith("."):
        candidate = source.parent / spec
    else:
        return None
    candidates = [candidate, candidate.with_suffix(".ts"), candidate.with_suffix(".tsx"),
                  candidate / "index.ts", candidate / "index.tsx"]
    for c in candidates:
        if c.exists() and c.is_file():
            return c.relative_to(UPSTREAM).as_posix()
    return None

def package_name(spec: str) -> str | None:
    if spec.startswith((".", "@/")) or spec.startswith("/"):
        return None
    parts = spec.split("/")
    return "/".join(parts[:2]) if spec.startswith("@") and len(parts) > 1 else parts[0]

def load_json(path: Path):
    try:
        return json.loads(read_text(path))
    except Exception:
        return None

def main():
    if not UPSTREAM.is_dir():
        raise SystemExit(f"Missing upstream directory: {UPSTREAM}")

    sources = collect_sources()
    import_rows = []
    external = defaultdict(set)
    unresolved = []
    alias_usage = defaultdict(set)
    for source in sources:
        for spec in imports_for(source):
            resolved = resolve_local(source, spec)
            row = {"file": rel(source), "import": spec, "resolved": resolved}
            import_rows.append(row)
            if spec.startswith("@/"):
                alias_usage[spec.split("/")[1]].add(rel(source))
            pkg = package_name(spec)
            if pkg:
                external[pkg].add(rel(source))
            elif (spec.startswith(".") or spec.startswith("@/")) and not resolved:
                unresolved.append(row)

    configs = {}
    for name in CONFIG_FILES:
        p = ROOT / name
        if p.exists():
            configs[name] = read_text(p)

    comparisons = []
    for up, km in COMPARE_PAIRS:
        a, b = ROOT / up, ROOT / km
        at, bt = read_text(a), read_text(b)
        comparisons.append({
            "upstream": up, "kumo": km,
            "upstream_exists": a.exists(), "kumo_exists": b.exists(),
            "identical": bool(a.exists() and b.exists() and at == bt),
            "upstream_bytes": len(at.encode()), "kumo_bytes": len(bt.encode()),
            "upstream_lines": len(at.splitlines()), "kumo_lines": len(bt.splitlines()),
        })

    pkg_data = {}
    for name in ["package.json", "apps/web/package.json",
                 "packages/ui/package.json", "packages/theme/package.json"]:
        data = load_json(ROOT / name)
        if data is not None:
            pkg_data[name] = data

    upstream_pkg = load_json(UPSTREAM / "package.json") or {}
    kumo_deps = {}
    for name, data in pkg_data.items():
        kumo_deps[name] = {
            **data.get("dependencies", {}),
            **data.get("devDependencies", {}),
        }
    all_kumo_packages = set()
    for deps in kumo_deps.values():
        all_kumo_packages.update(deps)

    upstream_deps = {
        **upstream_pkg.get("dependencies", {}),
        **upstream_pkg.get("devDependencies", {}),
    }
    dependency_status = []
    for name, version in sorted(upstream_deps.items()):
        dependency_status.append({
            "package": name, "upstream_version": version,
            "present_in_kumo_manifests": name in all_kumo_packages,
            "kumo_versions": {
                file: deps[name] for file, deps in kumo_deps.items() if name in deps
            },
            "used_by_files": len(external.get(name, set())),
        })

    result = {
        "root": str(ROOT),
        "upstream": str(UPSTREAM),
        "source_file_count": len(sources),
        "source_files": [rel(p) for p in sources],
        "imports": import_rows,
        "external_packages": {k: sorted(v) for k, v in sorted(external.items())},
        "alias_usage": {k: sorted(v) for k, v in sorted(alias_usage.items())},
        "unresolved_local_imports": unresolved,
        "comparisons": comparisons,
        "dependency_status": dependency_status,
        "configs_found": sorted(configs),
        "upstream_package": upstream_pkg,
    }
    REPORT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# Kumo UI / shadcn-admin migration audit", "",
        f"- Kumo root: `{ROOT}`",
        f"- Upstream directory: `{UPSTREAM}`",
        f"- Scanned TypeScript files: **{len(sources)}**",
        "- Mode: **read-only**; no source/config files were changed.", "",
        "## 1. Configuration files found", "",
    ]
    lines += [f"- `{x}`" for x in sorted(configs)] or ["- None found"]
    lines += ["", "## 2. Existing implementation comparisons", "",
              "| Upstream | Kumo target | Both exist | Identical | Upstream lines | Kumo lines |",
              "|---|---|---:|---:|---:|---:|"]
    for c in comparisons:
        lines.append(
            f"| `{c['upstream']}` | `{c['kumo']}` | {c['upstream_exists']} | "
            f"{c['identical']} | {c['upstream_lines']} | {c['kumo_lines']} |"
        )
    lines += ["", "## 3. External dependency inventory", "",
              "| Package | Upstream range | In Kumo manifests | Kumo range(s) | Files importing |",
              "|---|---|---:|---|---:|"]
    for d in dependency_status:
        versions = ", ".join(f"{k}: {v}" for k, v in d["kumo_versions"].items()) or "—"
        lines.append(
            f"| `{d['package']}` | `{d['upstream_version']}` | "
            f"{d['present_in_kumo_manifests']} | {versions} | {d['used_by_files']} |"
        )
    lines += ["", "## 4. Upstream `@/` alias usage", ""]
    if alias_usage:
        for alias, files in sorted(alias_usage.items()):
            lines.append(f"- `@/{alias}/...`: {len(files)} files")
    else:
        lines.append("- None detected")
    lines += ["", "## 5. Unresolved relative / alias imports", ""]
    if unresolved:
        for row in unresolved:
            lines.append(f"- `{row['file']}` → `{row['import']}`")
    else:
        lines.append("- None detected by the lightweight resolver")
    lines += ["", "## 6. Source file inventory", ""]
    for p in sources:
        lines.append(f"- `{rel(p)}`")
    lines += ["", "## 7. Full import graph", ""]
    for row in import_rows:
        target = f" → `{row['resolved']}`" if row["resolved"] else ""
        lines.append(f"- `{row['file']}` imports `{row['import']}`{target}")
    lines += ["", "## 8. Notes", "",
              "- This audit compares files at the paths listed above; it does not overwrite or normalize them.",
              "- External package presence is checked across the four Kumo package manifests listed in the JSON report.",
              "- The import resolver is intentionally lightweight; inspect unusual extension aliases and package exports before copying.",
              "- `shadcn-admin-main/` is not deleted.", ""]
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"Scanned {len(sources)} upstream TypeScript files.")
    print(f"Wrote: {REPORT_MD}")
    print(f"Wrote: {REPORT_JSON}")
    print("No project source or configuration files were modified.")

if __name__ == "__main__":
    main()
