from pathlib import Path
from datetime import datetime
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "packages/docs-radix-ui/registry/index.ts"
LOG = ROOT / "1.txt"


def log(message: str) -> None:
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main() -> int:
    log("")
    log("Repair: docs-radix-ui registry")
    log(f"Started: {datetime.now().isoformat()}")

    content = REGISTRY.read_text(encoding="utf-8")

    replacements = [
        ("'@docs/radix-ui': null", "'docs-radix-ui': null"),
        (
            "'fumadocs-ui': 'npm:@docs/radix-ui'",
            "'fumadocs-ui': 'npm:docs-radix-ui'",
        ),
    ]

    for old, new in replacements:
        old_count = content.count(old)
        new_count = content.count(new)

        if old_count == 1:
            content = content.replace(old, new, 1)
            log(f"Updated: {old} -> {new}")
        elif old_count == 0 and new_count == 1:
            log(f"Already updated: {new}")
        else:
            raise RuntimeError(
                f"Unexpected content: {old!r}, "
                f"old_count={old_count}, new_count={new_count}"
            )

    required = [
        "name: 'docs/radix-ui'",
        "'docs-core': null",
        "'docs-radix-ui': null",
        "'fumadocs-ui': 'npm:docs-radix-ui'",
    ]

    for item in required:
        if content.count(item) != 1:
            raise RuntimeError(f"Verification failed: {item}")

    REGISTRY.write_text(content, encoding="utf-8")
    log("Registry verification: PASS")

    result = subprocess.run(
        ["pnpm", "install", "--lockfile-only"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    if result.stdout:
        log(result.stdout.rstrip())

    if result.returncode != 0:
        raise RuntimeError("pnpm lockfile update failed")

    log("Lockfile update: PASS")
    log("Repair result: SUCCESS")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        log(f"[ERROR] {exc}")
        log("Repair result: FAILED")
        sys.exit(1)