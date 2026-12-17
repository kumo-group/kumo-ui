
#!/usr/bin/env python3
"""Run read-only DataTable consumer typechecks and ESM resolution checks."""

from datetime import datetime
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"

CONSUMERS = [
    ("apps/web", "apps/web"),
    ("apps/registry-test", "apps/registry-test"),
]

def run(label, command, cwd):
    print(f"\n=== {label} ===")
    print("$", " ".join(command))
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
    )
    print("exit code:", result.returncode)
    if result.stdout:
        print(result.stdout[-16000:])
    if result.stderr:
        print("[stderr]")
        print(result.stderr[-10000:])
    return result.returncode

def main():
    print("=" * 72)
    print("DataTable consumer typecheck")
    print(datetime.now().astimezone().isoformat())
    print("=" * 72)

    results = {}

    for label, relative in CONSUMERS:
        directory = ROOT / relative
        config = directory / "tsconfig.app.json"
        if not config.exists():
            config = directory / "tsconfig.json"

        if not config.exists():
            print(f"\n[MISSING] TypeScript config for {label}")
            results[label] = "NO CONFIG"
            continue

        code = run(
            f"{label}: TypeScript",
            [
                "pnpm", "exec", "tsc",
                "-p", str(config),
                "--noEmit",
                "--pretty", "false",
            ],
            directory,
        )
        results[label] = f"exit={code}"

        esm_script = (
            "console.log(import.meta.resolve("
            "'@kumo-group/ui/components/data-table'))"
        )
        esm_code = run(
            f"{label}: Node ESM package resolution",
            ["node", "--input-type=module", "-e", esm_script],
            directory,
        )
        results[f"{label} ESM"] = f"exit={esm_code}"

    print("\n=== SUMMARY ===")
    for name, result in results.items():
        print(f"{name}: {result}")

if __name__ == "__main__":
    import contextlib
    import io

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        main()

    report = (
        "\n\n" + "=" * 72
        + "\nDataTable consumer typecheck\n"
        + buffer.getvalue()
    )
    print(report, end="")
    with LOG.open("a", encoding="utf-8") as log:
        log.write(report)
