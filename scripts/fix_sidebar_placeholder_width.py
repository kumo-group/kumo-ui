
#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "packages/ui/src/components/sidebar.tsx"

OLD_STATE = '''  // Stable placeholder width; avoid impure render-time randomness.
  const [width] = React.useState(
    () => `${Math.floor(Math.random() * 40) + 50}%`
  )'''

OLD_MEMO = '''  // Random width between 50 to 90%.
  const width = React.useMemo(() => {
    return `${Math.floor(Math.random() * 40) + 50}%`
  }, [])'''

NEW = '  const width = "70%"'

def main():
    if not TARGET.is_file():
        sys.exit(f"[ERROR] 文件不存在: {TARGET}")

    source = TARGET.read_text(encoding="utf-8")

    if source.count(NEW) == 1:
        print("[SKIP] placeholder width 已经是固定 70%")
        return

    matches = [
        block for block in (OLD_STATE, OLD_MEMO)
        if source.count(block) == 1
    ]

    if len(matches) != 1:
        sys.exit(
            "[ERROR] 未找到唯一的预期随机宽度实现，"
            "文件未修改。请检查 sidebar.tsx 对应代码。"
        )

    updated = source.replace(matches[0], NEW, 1)
    TARGET.write_text(updated, encoding="utf-8")

    print(f"[OK] 已修改: {TARGET.relative_to(ROOT)}")
    print("[OK] Skeleton placeholder width 固定为 70%")

if __name__ == "__main__":
    main()
