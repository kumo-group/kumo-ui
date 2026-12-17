
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
TEST = ROOT / "scripts/step3_data_table_test.mjs"

def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def run(command):
    log("\n$ " + " ".join(command))
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    output = result.stdout or ""
    print(output, end="")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)
        if output and not output.endswith("\n"):
            f.write("\n")
        f.write(f"[exit code: {result.returncode}]\n")
    if result.returncode:
        raise RuntimeError("Command failed: " + " ".join(command))

def main():
    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            "\n\n===== Step 3 test recovery "
            + datetime.now().isoformat(timespec="seconds")
            + " =====\n"
        )

    branch = subprocess.check_output(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        text=True,
    ).strip()

    log(f"Branch: {branch}")
    if branch != "feat/sidebar-primitives":
        raise RuntimeError("Wrong branch.")

    if not TEST.exists():
        raise RuntimeError(f"Test file not found: {TEST}")

    source = TEST.read_text(encoding="utf-8")

    old = """import assert from 'node:assert/strict'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { useTableUrlState } from '../packages/ui/dist/hooks/use-table-url-state.js'
"""

    new = """import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(
  new URL('../packages/ui/package.json', import.meta.url)
)
const { createElement } = require('react')
const { renderToStaticMarkup } = require('react-dom/server')

const { useTableUrlState } = await import(
  '../packages/ui/dist/hooks/use-table-url-state.js'
)
"""

    if old in source:
        source = source.replace(old, new, 1)
        TEST.write_text(source, encoding="utf-8")
        log("Fixed React module resolution in Hook test.")
    elif "createRequire(" in source:
        log("React module resolution already fixed.")
    else:
        raise RuntimeError(
            "Unexpected test file imports. Refusing an unsafe replacement."
        )

    # Confirm dependencies from the UI package context.
    run([
        "pnpm", "--filter", "@kumo-group/ui", "exec",
        "node", "--input-type=module", "-e",
        "const { createRequire } = await import('node:module'); "
        "const r = createRequire(new URL('./package.json', "
        "'file://' + process.cwd() + '/')); "
        "r.resolve('react'); r.resolve('react-dom/server'); "
        "console.log('React and React DOM resolved from UI package')",
    ])

    run(["pnpm", "--filter", "@kumo-group/ui", "typecheck"])
    run(["pnpm", "--filter", "@kumo-group/ui", "build"])
    run(["node", "scripts/step3_data_table_test.mjs"])
    run(["git", "diff", "--check"])
    run(["git", "status", "--short"])
    run([
        "git", "diff", "--",
        "packages/ui/src/components/data-table",
        "packages/ui/src/hooks/use-table-url-state.ts",
    ])

    log("\nStep 3 recovery checks completed.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"\nERROR: {exc}")
        sys.exit(1)
