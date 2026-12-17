
#!/usr/bin/env python3

import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"
LINES = []

def emit(value=""):
    LINES.append(str(value))

def rel(path):
    return str(path.relative_to(ROOT))

def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        emit(f"[ERROR] Cannot parse {rel(path)}: {exc}")
        return None

def audit_glob_exports(package_dir):
    manifest = load_json(package_dir / "package.json")
    if not manifest:
        return

    emit(f"\nPACKAGE: {manifest.get('name')}@{manifest.get('version')}")
    exports = manifest.get("exports", {})

    for key, conditions in exports.items():
        if "*" not in key:
            continue

        emit(f"\nPATTERN: {key}")

        if not isinstance(conditions, dict):
            emit("[WARN] Unsupported export declaration")
            continue

        source_pattern = key.removeprefix("./")
        source_prefix = source_pattern.split("*", 1)[0]
        source_root = package_dir / "src" / source_prefix

        if not source_root.exists():
            emit(f"[WARN] Source prefix missing: {rel(source_root)}")
            continue

        source_files = sorted(
            p for p in source_root.rglob("*")
            if p.is_file() and p.suffix in {".ts", ".tsx"}
            and not p.name.endswith(".d.ts")
        )

        for source in source_files:
            relative = source.relative_to(package_dir / "src").as_posix()
            stem = relative.rsplit(".", 1)[0]
            dist_js = package_dir / "dist" / f"{stem}.js"
            dist_types = package_dir / "dist" / f"{stem}.d.ts"

            missing = []
            if not dist_js.is_file():
                missing.append("JS")
            if not dist_types.is_file():
                missing.append("DTS")

            if missing:
                emit(f"[FAIL] {relative}: missing {', '.join(missing)}")
            else:
                emit(f"[PASS] {relative}")

def inspect_registry_json(path):
    emit(f"\nREGISTRY FILE: {rel(path)}")
    data = load_json(path)

    if data is None:
        return

    if isinstance(data, dict):
        emit(f"Top-level keys: {list(data.keys())}")
    elif isinstance(data, list):
        emit(f"Top-level array entries: {len(data)}")
    else:
        emit(f"Top-level type: {type(data).__name__}")
        return

    serialized = json.dumps(data, ensure_ascii=False, indent=2)
    emit("JSON preview:")
    emit(serialized[:5000])

    # Collect path-like strings for manual schema-aware verification.
    paths = set()

    def walk(value, location="$"):
        if isinstance(value, dict):
            for key, child in value.items():
                walk(child, f"{location}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{location}[{index}]")
        elif isinstance(value, str):
            normalized = value.replace("\\", "/")
            if (
                normalized.endswith((".tsx", ".ts", ".css", ".json"))
                or normalized.startswith("@kumo-group/")
                or normalized.startswith("./")
                or normalized.startswith("../")
            ):
                paths.add((location, value))

    walk(data)

    if paths:
        emit("Path/package-like values:")
        for location, value in sorted(paths):
            emit(f"  {location}: {value}")

def main():
    emit("=" * 72)
    emit("REGISTRY AND WILDCARD EXPORT AUDIT")
    emit(datetime.now().astimezone().isoformat())
    emit(f"Root: {ROOT}")
    emit("=" * 72)

    audit_glob_exports(ROOT / "packages/ui")

    emit("\n" + "=" * 72)
    emit("REGISTRY JSON FILES")
    emit("=" * 72)

    excluded = {"node_modules", ".git", ".turbo", "dist"}

    files = []
    for path in ROOT.rglob("*.json"):
        if any(part in excluded for part in path.parts):
            continue
        if "registry" in path.name.lower():
            files.append(path)

    for path in sorted(files):
        inspect_registry_json(path)

    emit("\n" + "=" * 72)
    emit("END OF AUDIT")
    emit("Read-only; no files changed.")

    report = "\n".join(LINES) + "\n"
    print(report, end="")
    with LOG.open("a", encoding="utf-8") as f:
        f.write("\n\n" + report)

if __name__ == "__main__":
    main()
