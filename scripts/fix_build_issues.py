
#!/usr/bin/env python3

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "packages/docs-local-content/src/integration.ts"
LOG = ROOT / "1.txt"

OLD = "fumadocs-core/source"
NEW = "docs-core/source"


def log(message):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main():
    LOG.write_text("", encoding="utf-8")
    log("Fix docs-local-content import")

    if not TARGET.is_file():
        raise RuntimeError(f"文件不存在：{TARGET}")

    content = TARGET.read_text(encoding="utf-8")

    if OLD in content:
        content = content.replace(OLD, NEW)
        TARGET.write_text(content, encoding="utf-8")
        log(f"[FIX] {OLD} -> {NEW}")
    elif NEW in content:
        log("[SKIP] Import already migrated")
    else:
        raise RuntimeError("未找到预期的 import")

    result = TARGET.read_text(encoding="utf-8")
    if OLD in result or NEW not in result:
        raise RuntimeError("验证失败")

    log("[VERIFY] PASS")
    log("修复完成")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"[ERROR] {exc}")
        sys.exit(1)
