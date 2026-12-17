
#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
SOURCE = ROOT / "packages/docs-core/src"

# 只匹配相对路径中名为 shared 的旧目录。
# 保留原有 ../ 层级，只将 shared 改为 docs-shared。
OLD_IMPORT = re.compile(r"""(?P<prefix>['"](?:\.\./)+)shared/""")

def log(message=""):
    print(message)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def fix_docs_core_imports():
    changed = []
    remaining = []
    total = 0

    for path in sorted(SOURCE.rglob("*")):
        if not path.is_file():
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        updated, count = OLD_IMPORT.subn(
            lambda match: match.group("prefix") + "docs-shared/",
            content,
        )

        if count:
            path.write_text(updated, encoding="utf-8")
            changed.append(path.relative_to(ROOT))
            total += count

    log(f"[docs-core] 修复文件数: {len(changed)}")
    log(f"[docs-core] 修复引用数: {total}")

    for path in changed:
        log(f"  UPDATED {path}")

    # 再检查是否还存在指向旧 shared 目录的相对路径。
    for path in sorted(SOURCE.rglob("*")):
        if not path.is_file():
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        if OLD_IMPORT.search(content):
            remaining.append(path.relative_to(ROOT))

    if remaining:
        log("[docs-core] ERROR: 仍存在旧路径")
        for path in remaining:
            log(f"  {path}")
        return False

    log("[docs-core] 旧路径检查通过")
    return True

def check_ui_types():
    tsc = ROOT / "node_modules/.bin/tsc"
    config = ROOT / "packages/ui/tsconfig.build.json"

    if not tsc.exists():
        log("[ui] ERROR: 找不到 node_modules/.bin/tsc")
        return False

    command = [
        str(tsc),
        "-p",
        str(config),
        "--pretty",
        "false",
    ]

    log("[ui] 开始 TypeScript 检查")

    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = result.stdout or "(no output)"
    print(output, end="" if output.endswith("\n") else "\n")

    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)
        if not output.endswith("\n"):
            f.write("\n")

    log(f"[ui] TypeScript exit code: {result.returncode}")
    return result.returncode == 0

def main():
    LOG.touch(exist_ok=True)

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
