
#!/usr/bin/env python3
from pathlib import Path
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
UI_DIR = ROOT / "packages" / "ui"
CONSUMER_DIR = ROOT / "apps" / "registry-test"
TARBALL = Path("/tmp/kumo-group-ui-0.1.1.tgz")
LOG = ROOT / "1.txt"

REQUIRED_FILES = [
    "package/dist/components/command-menu.js",
    "package/dist/components/command-menu.d.ts",
    "package/dist/components/config-drawer.js",
    "package/dist/components/config-drawer.d.ts",
    "package/dist/components/sidebar.js",
    "package/dist/components/sidebar.d.ts",
    "package/dist/components/data-table/index.js",
    "package/dist/components/data-table/index.d.ts",
]


def write_log(lines):
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(label, command, cwd):
    lines.append(f"RUN: {label}")
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.returncode != 0:
        output = result.stdout.splitlines()
        lines.append(f"FAIL: {label} (exit={result.returncode})")
        lines.extend(output[-100:])
        write_log(lines)
        print(f"FAIL: {label}")
        print(f"See {LOG}")
        sys.exit(result.returncode)

    lines.append(f"PASS: {label}")
    return result.stdout


lines = []

if not (ROOT / "pnpm-workspace.yaml").exists():
    print("FAIL: repository root not found")
    sys.exit(1)

if not (UI_DIR / "package.json").exists():
    print("FAIL: packages/ui not found")
    sys.exit(1)

if not (CONSUMER_DIR / "package.json").exists():
    print("FAIL: registry-test not found")
    sys.exit(1)

try:
    # 1. Build the current UI package.
    run(
        "build @kumo-group/ui",
        ["pnpm", "--filter", "@kumo-group/ui", "build"],
        ROOT,
    )

    # 2. Pack the built package to the exact path used by registry-test.
    run(
        "pack @kumo-group/ui",
        ["npm", "pack", "--pack-destination", "/tmp"],
        UI_DIR,
    )

    if not TARBALL.is_file():
        raise RuntimeError(f"Tarball not found: {TARBALL}")

    # 3. Verify that the tarball actually contains the new components.
    with tarfile.open(TARBALL, "r:gz") as archive:
        names = set(archive.getnames())

    missing = [name for name in REQUIRED_FILES if name not in names]
    if missing:
        raise RuntimeError(
            "Tarball missing required files:\n" + "\n".join(missing)
        )

    lines.append("PASS: tarball contains CommandMenu, ConfigDrawer, Sidebar and DataTable")

    # 4. Refresh the file dependency in the consumer.
    run(
        "refresh registry-test dependency",
        [
            "pnpm",
            "install",
            "--filter",
            "registry-test",
            "--force",
            "--no-frozen-lockfile",
        ],
        ROOT,
    )

    # 5. Compile and bundle the independent consumer.
    run(
        "build registry-test",
        ["pnpm", "--filter", "registry-test", "build"],
        ROOT,
    )

    lines.append(f"PASS: tarball={TARBALL}")
    lines.append("PASS: registry-test consumer build")

except Exception as exc:
    lines.append(f"FAIL: {exc}")
    write_log(lines)
    print(f"FAIL: {exc}")
    print(f"See {LOG}")
    sys.exit(1)

write_log(lines)
print("\n".join(lines))
print(f"Log: {LOG}")
