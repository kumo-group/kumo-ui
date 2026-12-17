from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "shadcn-admin-main/src/components/data-table/index.ts"
LOG = ROOT / "1.txt"


def log(message):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message.rstrip() + "\n")


def main():
    branch = subprocess.check_output(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        text=True,
    ).strip()

    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Unexpected branch: {branch}")

    source = TARGET.read_text(encoding="utf-8")
    old = "export { DataTable } from './data-table'"
    new = "export { DataTable } from '@kumo-group/ui/components/data-table'"

    if source.count(old) != 1:
        raise RuntimeError(
            f"Expected exactly one incorrect export, found {source.count(old)}"
        )

    TARGET.write_text(source.replace(old, new, 1), encoding="utf-8")

    updated = TARGET.read_text(encoding="utf-8")
    if new not in updated or old in updated:
        raise RuntimeError("Export verification failed")

    log(f"Branch: {branch}")
    log(f"Fixed: {TARGET.relative_to(ROOT)}")
    log("Export now resolves through @kumo-group/ui.")

    result = subprocess.run(
        ["git", "diff", "--check", "--", ".", ":(exclude)1.txt"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    log(result.stdout.rstrip())
    log(f"git diff --check exit code: {result.returncode}")

    if result.returncode:
        raise RuntimeError("git diff --check failed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)