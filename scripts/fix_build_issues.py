
#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

OLD_PREFIX = "../../../shared/"
NEW_PREFIX = "../../../docs-shared/"

def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def fix_docs_core_imports():
    source = ROOT / "packages/docs-core/src"
    changed = []
    remaining = []

    for path in source.rglob("*"):
        if not path.is_file():
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        if OLD_PREFIX not in content:
            continue

        updated = content.replace(OLD_PREFIX, NEW_PREFIX)
        path.write_text(updated, encoding="utf-8")
        changed.append(path.relative_to(ROOT))

        if OLD_PREFIX in updated:
            remaining.append(path.relative_to(ROOT))

    log(f"[docs-core] 修改文件数: {len(changed)}")
    for path in changed:
        log(f"  UPDATED {path}")

    if remaining:
        log("[docs-core] 仍存在旧路径:")
        for path in remaining:
            log(f"  ERROR {path}")
        return False

    return True

def check_ui_types():
    tsc = ROOT / "node_modules/.bin/tsc"
    config = ROOT / "packages/ui/tsconfig.build.json"

    if not tsc.exists():
        log("[ui] ERROR: 找不到根目录 node_modules/.bin/tsc")
        return False

    command = [
        str(tsc),
        "-p",
        str(config),
        "--pretty",
        "false",
    ]

    log("[ui] 开始执行 TypeScript 构建检查")

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = result.stdout or "(no output)"
    print(output)

    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)
        if not output.endswith("\n"):
            f.write("\n")

    log(f"[ui] TypeScript exit code: {result.returncode}")
    return result.returncode == 0

def main():
    log("")
    log("=" * 72)
    log(f"Build issue repair: {datetime.now().isoformat()}")
    log(f"Repository: {ROOT}")
    log("=" * 72)

    docs_ok = fix_docs_core_imports()
    ui_ok = check_ui_types()

    log("")
    log("结果:")
    log(f"  docs-core import repair: {'PASS' if docs_ok else 'FAIL'}")
    log(f"  ui TypeScript check: {'PASS' if ui_ok else 'FAIL'}")

    if not docs_ok or not ui_ok:
        sys.exit(1)

if __name__ == "__main__":
    main()
