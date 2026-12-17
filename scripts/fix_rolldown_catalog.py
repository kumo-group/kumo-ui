
#!/usr/bin/env python3

from pathlib import Path
from datetime import datetime
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "pnpm-workspace.yaml"
MANIFEST = ROOT / "packages/docs-mdx/package.json"
LOCKFILE = ROOT / "pnpm-lock.yaml"
LOG = ROOT / "1.txt"

EXPECTED_CATALOG = "catalog:\n  rolldown: ~1.4.0"
DEPENDENCY_SECTIONS = (
    "dependencies",
    "devDependencies",
    "peerDependencies",
    "optionalDependencies",
)


def log(message):
    line = f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {message}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def fail(message):
    log(f"ERROR: {message}")
    raise SystemExit(1)


def ensure_catalog():
    if not WORKSPACE.is_file():
        fail("pnpm-workspace.yaml not found")

    content = WORKSPACE.read_text(encoding="utf-8")
    lines = content.splitlines()

    catalog_index = next(
        (i for i, line in enumerate(lines) if line.strip() == "catalog:"),
        None,
    )

    if catalog_index is not None:
        next_top_level = next(
            (
                i for i in range(catalog_index + 1, len(lines))
                if lines[i]
                and not lines[i][0].isspace()
                and not lines[i].lstrip().startswith("#")
            ),
            len(lines),
        )

        catalog_lines = lines[catalog_index + 1:next_top_level]
        entries = [
            line.strip()
            for line in catalog_lines
            if line.strip().startswith("rolldown:")
        ]

        if entries:
            if entries != ["rolldown: ~1.4.0"]:
                fail(f"Unexpected rolldown catalog entry: {entries}")
            log("Existing rolldown catalog entry is correct")
        else:
            lines.insert(catalog_index + 1, "  rolldown: ~1.4.0")
            WORKSPACE.write_text(
                "\n".join(lines) + "\n",
                encoding="utf-8",
            )
            log("Added rolldown catalog entry")
    else:
        allow_index = next(
            (i for i, line in enumerate(lines)
             if line.strip() == "allowBuilds:"),
            None,
        )

        if allow_index is None:
            fail("Cannot find allowBuilds section; refusing to guess")

        lines[allow_index:allow_index] = [
            "catalog:",
            "  rolldown: ~1.4.0",
            "",
        ]

        WORKSPACE.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )
        log("Created rolldown catalog section")

    updated = WORKSPACE.read_text(encoding="utf-8")
    if EXPECTED_CATALOG not in updated:
        fail("Workspace catalog verification failed")

    log("Workspace catalog verification PASS")


def verify_manifest():
    if not MANIFEST.is_file():
        fail("packages/docs-mdx/package.json not found")

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    locations = []
    for section in DEPENDENCY_SECTIONS:
        entries = data.get(section, {})
        if "rolldown" in entries:
            locations.append((section, entries["rolldown"]))

    if not locations:
        fail("No rolldown dependency found in docs-mdx manifest")

    if not any(spec == "catalog:" for _, spec in locations):
        fail(f"rolldown does not use catalog: in any dependency section: {locations}")

    log(f"docs-mdx rolldown dependency PASS: {locations}")


def update_lockfile():
    command = ["pnpm", "install", "--lockfile-only"]
    log("$ " + " ".join(command))

    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0:
        fail(f"pnpm install --lockfile-only failed ({result.returncode})")

    log("pnpm install --lockfile-only PASS")


def verify_lockfile():
    if not LOCKFILE.is_file():
        fail("pnpm-lock.yaml not found")

    content = LOCKFILE.read_text(encoding="utf-8")

    if "packages/docs-mdx:" not in content:
        fail("packages/docs-mdx importer missing from lockfile")

    log("docs-mdx lockfile importer PASS")


def main():
    log("=" * 72)
    log("Fix missing rolldown workspace catalog")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    ensure_catalog()
    verify_manifest()
    update_lockfile()
    verify_lockfile()

    log("SUCCESS: rolldown catalog fixed and lockfile updated")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        log(f"UNEXPECTED ERROR: {exc}")
        sys.exit(1)
