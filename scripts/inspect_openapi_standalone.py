
from pathlib import Path
from datetime import datetime
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "fumadocs-dev/packages/openapi-standalone"
LOG = ROOT / "1.txt"

EXPECTED_FILES = {
    "CHANGELOG.md",
    "package.json",
    "src/app/client.tsx",
    "src/app/index.tsx",
    "src/app/search.tsx",
    "src/app/styles.css",
    "src/app/types.ts",
    "src/build.ts",
    "src/cli.ts",
    "src/hono.ts",
    "src/index.ts",
    "src/render.tsx",
    "src/worker.ts",
    "tsconfig.json",
    "tsdown.config.ts",
    "vite.config.ts",
}

PACKAGE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_.-])"
    r"(@fumadocs/[A-Za-z0-9_-]+|@fumari/[A-Za-z0-9_-]+|"
    r"fumadocs-[A-Za-z0-9_-]+|docs-tsconfig)"
    r"(?![A-Za-z0-9_.-])"
)

def emit(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def section(name):
    emit()
    emit("=" * 80)
    emit(name)
    emit("=" * 80)

def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")

def main():
    LOG.write_text("", encoding="utf-8")

    emit("=" * 80)
    emit("Inspection: docs-openapi-standalone -> docs-openapi-standalone")
    emit(f"Time: {datetime.now().astimezone().isoformat(timespec='seconds')}")
    emit(f"Repository: {ROOT}")
    emit(f"Source: {SOURCE}")
    emit("=" * 80)

    if not SOURCE.is_dir():
        emit("ERROR: source package directory does not exist")
        return 1

    actual_files = {
        p.relative_to(SOURCE).as_posix()
        for p in SOURCE.rglob("*")
        if p.is_file()
    }

    section("FILE INVENTORY")
    emit(f"Expected files: {len(EXPECTED_FILES)}")
    emit(f"Actual files: {len(actual_files)}")

    missing = sorted(EXPECTED_FILES - actual_files)
    extra = sorted(actual_files - EXPECTED_FILES)

    for item in missing:
        emit(f"MISSING: {item}")
    for item in extra:
        emit(f"EXTRA: {item}")

    if missing or extra:
        emit("INVENTORY: FAIL")
        emit("STOP: resolve inventory differences before migration")
        return 1

    emit("INVENTORY: PASS")

    section("package.json")
    manifest_path = SOURCE / "package.json"
    if not manifest_path.is_file():
        emit("ERROR: package.json missing")
        return 1

    try:
        manifest = json.loads(read_text(manifest_path))
    except Exception as exc:
        emit(f"ERROR: invalid package.json: {exc}")
        return 1

    emit(json.dumps(manifest, ensure_ascii=False, indent=2))

    section("tsconfig.json")
    docs-tsconfig = SOURCE / "tsconfig.json"
    if tsconfig.exists():
        emit(read_text(docs-tsconfig))
    else:
        emit("MISSING")

    section("tsdown.config.ts")
    tsdown = SOURCE / "tsdown.config.ts"
    if tsdown.exists():
        emit(read_text(tsdown))
    else:
        emit("MISSING")

    section("vite.config.ts")
    vite = SOURCE / "vite.config.ts"
    if vite.exists():
        emit(read_text(vite))
    else:
        emit("MISSING")

    section("PACKAGE REFERENCES")

    for relative in sorted(EXPECTED_FILES):
        path = SOURCE / relative
        if path.suffix.lower() not in {
            ".md", ".mdx", ".json", ".ts", ".tsx", ".js",
            ".jsx", ".mjs", ".cjs", ".css", ".scss",
        }:
            continue

        content = read_text(path)
        matches = list(PACKAGE_PATTERN.finditer(content))
        if not matches:
            continue

        emit(f"--- {relative} ---")
        lines = content.splitlines()
        reported = set()

        for match in matches:
            line_number = content.count("\n", 0, match.start()) + 1
            key = (line_number, match.group(0))
            if key in reported:
                continue
            reported.add(key)
            emit(f"{line_number}: {lines[line_number - 1].strip()}")

    section("WORKSPACE PACKAGE CANDIDATES")

    for key in (
        "dependencies",
        "devDependencies",
        "peerDependencies",
        "optionalDependencies",
    ):
        values = manifest.get(key, {})
        if not isinstance(values, dict):
            continue
        for name, version in values.items():
            if (
                name.startswith("@fumadocs/")
                or name.startswith("@fumari/")
                or name.startswith("fumadocs-")
                or name == "docs-tsconfig"
            ):
                emit(f"{key}: {name} = {version}")

    section("INSPECTION COMPLETE")
    return 0

if __name__ == "__main__":
    sys.exit(main())
