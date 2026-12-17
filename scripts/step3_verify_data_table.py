
from pathlib import Path
import json
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "shadcn-admin-main"
LOG = ROOT / "1.txt"

TARGETS = [
    "src/features/tasks/components/tasks-table.tsx",
    "src/features/users/components/users-table.tsx",
    "src/components/data-table/index.ts",
]

CHECK_SCRIPTS = ("typecheck", "type-check", "check-types", "build")


def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message.rstrip() + "\n")


def run(command, cwd):
    log(f"\n$ {' '.join(command)}")
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.stdout:
        for line in result.stdout.splitlines():
            log(line)
    log(f"[exit code: {result.returncode}]")
    return result.returncode


def read_json(path):
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    if not APP.is_dir():
        raise RuntimeError(f"Application directory not found: {APP}")

    branch = subprocess.check_output(
        ["git", "branch", "--show-current"],
        cwd=ROOT,
        text=True,
    ).strip()

    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Unexpected branch: {branch}")

    package_path = APP / "package.json"
    package = read_json(package_path)
    scripts = package.get("scripts", {})
    dependencies = package.get("dependencies", {})
    dev_dependencies = package.get("devDependencies", {})

    log(f"\n===== Step 3 DataTable verification {datetime.now().isoformat()} =====")
    log(f"Repository: {ROOT}")
    log(f"Branch: {branch}")
    log(f"Application: {APP}")
    log(f"Package name: {package.get('name', '(not declared)')}")
    log(f"Package manager: {package.get('packageManager', '(not declared)')}")

    log("\n===== Package scripts =====")
    for name, command in scripts.items():
        log(f"{name}: {command}")

    log("\n===== Relevant dependencies =====")
    for name in (
        "react",
        "react-dom",
        "@tanstack/react-table",
        "@kumo-group/ui",
        "typescript",
        "vite",
    ):
        version = dependencies.get(name) or dev_dependencies.get(name)
        log(f"{name}: {version or '(not declared)'}")

    log("\n===== TypeScript configuration =====")
    tsconfigs = sorted(APP.glob("tsconfig*.json"))
    if not tsconfigs:
        log("No tsconfig*.json found.")
    for path in tsconfigs:
        log(f"\n--- {path.relative_to(ROOT)} ---")
        log(path.read_text(encoding="utf-8"))

    log("\n===== Migration files =====")
    for relative in TARGETS:
        path = APP / relative
        if not path.is_file():
            raise RuntimeError(f"Missing migration file: {relative}")
        log(f"OK: {relative}")

    log("\n===== DataTable export =====")
    barrel = APP / "src/components/data-table/index.ts"
    barrel_text = barrel.read_text(encoding="utf-8")
    expected = "@kumo-group/ui/components/data-table"
    if expected not in barrel_text:
        raise RuntimeError(f"Expected package export missing: {expected}")
    log(f"OK: {expected}")

    package_manager = "pnpm"
    root_package = read_json(ROOT / "package.json")
    declared_manager = root_package.get("packageManager", "")
    if declared_manager.startswith("npm@"):
        package_manager = "npm"
    elif declared_manager.startswith("yarn@"):
        package_manager = "yarn"
    elif declared_manager.startswith("pnpm@"):
        package_manager = "pnpm"

    log(f"\nSelected package manager: {package_manager}")

    selected = [name for name in CHECK_SCRIPTS if name in scripts]
    if not selected:
        log("No recognized typecheck/build scripts declared.")
        log("No commands were guessed or executed.")
        log("Please inspect the package scripts recorded above.")
        return

    failures = []
    for name in selected:
        if package_manager == "npm":
            command = ["npm", "run", name]
        elif package_manager == "yarn":
            command = ["yarn", name]
        else:
            command = ["pnpm", "run", name]

        if run(command, APP) != 0:
            failures.append(name)
            log(f"FAILED: {name}")
            break

    log("\n===== Git source diff check =====")
    result = subprocess.run(
        ["git", "diff", "--check", "--", ".", ":(exclude)1.txt"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.stdout:
        log(result.stdout)
    log(f"[exit code: {result.returncode}]")
    if result.returncode:
        failures.append("git diff --check")

    log("\n===== Final result =====")
    if failures:
        log(f"FAILED: {', '.join(failures)}")
        sys.exit(1)

    log("Declared typecheck/build scripts passed.")
    log("Note: This does not replace browser-level interaction testing.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
