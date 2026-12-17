
from pathlib import Path
import json
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "shadcn-admin-main"
UI = ROOT / "packages/ui"
LOG = ROOT / "1.txt"

def log(value=""):
    value = str(value)
    print(value)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(value.rstrip() + "\n")

def read_json(path):
    if not path.exists():
        log(f"MISSING: {path.relative_to(ROOT)}")
        return {}
    log(f"\n--- {path.relative_to(ROOT)} ---")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        log(json.dumps(data, ensure_ascii=False, indent=2))
        return data
    except Exception as exc:
        log(f"JSON ERROR: {exc}")
        return {}

def show_file(path):
    log(f"\n--- {path.relative_to(ROOT)} ---")
    if path.is_file():
        log(path.read_text(encoding="utf-8"))
    else:
        log("NOT FOUND")

def main():
    log(f"\n===== Step 3 dependency inspection {datetime.now().isoformat()} =====")

    root_package = read_json(ROOT / "package.json")
    app_package = read_json(APP / "package.json")
    ui_package = read_json(UI / "package.json")

    log("\n===== Workspace configuration =====")
    for name in ("pnpm-workspace.yaml", "pnpm-lock.yaml"):
        path = ROOT / name
        if name.endswith(".yaml"):
            show_file(path)
        elif path.exists():
            log(f"EXISTS: {name}")

    log("\n===== Package dependency relationship =====")
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        log(f"{section}:")
        log(f"  app: {app_package.get(section, {}).get('@kumo-group/ui', '(not declared)')}")
        log(f"  ui: {ui_package.get(section, {}).get('@tanstack/react-table', '(not declared)')}")

    log("\n===== UI package entry points =====")
    log(json.dumps({
        "name": ui_package.get("name"),
        "version": ui_package.get("version"),
        "type": ui_package.get("type"),
        "main": ui_package.get("main"),
        "module": ui_package.get("module"),
        "types": ui_package.get("types"),
        "exports": ui_package.get("exports"),
        "files": ui_package.get("files"),
    }, ensure_ascii=False, indent=2))

    log("\n===== UI build artifacts =====")
    for relative in (
        "dist/components/data-table/index.js",
        "dist/components/data-table/index.d.ts",
        "dist/components/data-table/data-table.js",
        "dist/components/data-table/data-table.d.ts",
    ):
        path = UI / relative
        log(f"{'EXISTS' if path.exists() else 'MISSING'}: {relative}")

    log("\n===== App TypeScript configuration =====")
    for name in ("tsconfig.json", "tsconfig.app.json", "vite.config.ts"):
        show_file(APP / name)

    log("\n===== Root workspace membership =====")
    for path in (ROOT / "pnpm-workspace.yaml",):
        if path.exists():
            content = path.read_text(encoding="utf-8")
            log("shadcn-admin-main mentioned: " +
                str("shadcn-admin-main" in content))
            log("packages/ui mentioned: " +
                str("packages/ui" in content))

    log("\n===== Git status =====")
    result = subprocess.run(
        ["git", "status", "--short"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    log(result.stdout)
    log(f"exit code: {result.returncode}")

    log("\nInspection completed. No files modified.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"ERROR: {exc}")
        sys.exit(1)
