
#!/usr/bin/env python3

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"

TARGET = ROOT / "packages/docs-mdx-remote/src/render.ts"
OLD = "fumadocs-core/toc"
NEW = "docs-core/toc"


def log(message):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def main():
    LOG.write_text("", encoding="utf-8")

    log("Fix docs-mdx-remote package import")
    log(f"Repository: {ROOT}")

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
        raise RuntimeError("render.ts 中找不到预期的 TOC import")

    result = TARGET.read_text(encoding="utf-8")

    if OLD in result or NEW not in result:
        raise RuntimeError("Import verification failed")

    log("[VERIFY] PASS")
    log("修复完成，请运行 pnpm run build。")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log(f"[ERROR] {exc}")
        sys.exit(1)
