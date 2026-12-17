from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
TARGET = ROOT / "packages/ui/src/components/command.tsx"

def write_log(message):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def main():
    LOG.write_text(
        f"CommandMenu caret fix\n{datetime.now().isoformat()}\n",
        encoding="utf-8",
    )

    try:
        branch = subprocess.check_output(
            ["git", "branch", "--show-current"],
            cwd=ROOT,
            text=True,
        ).strip()

        if branch != "feat/sidebar-primitives":
            raise RuntimeError(
                f"当前分支为 {branch!r}，拒绝修改；要求 feat/sidebar-primitives"
            )

        if not TARGET.is_file():
            raise RuntimeError(f"文件不存在：{TARGET}")

        source = TARGET.read_text(encoding="utf-8")

        needle = (
            "'flex h-10 w-full rounded-md bg-transparent py-3 text-sm "
            "outline-hidden placeholder:text-muted-foreground "
            "disabled:cursor-not-allowed disabled:opacity-50',"
        )

        replacement = (
            "'flex h-10 w-full rounded-md bg-transparent py-3 text-sm "
            "outline-hidden placeholder:text-muted-foreground "
            "[&:placeholder-shown]:caret-transparent "
            "disabled:cursor-not-allowed disabled:opacity-50',"
        )

        if "[&:placeholder-shown]:caret-transparent" in source:
            write_log("PASS: caret-transparent already configured; no change")
            return

        count = source.count(needle)
        if count != 1:
            raise RuntimeError(
                f"预期找到唯一的 CommandInput className，实际找到 {count} 处；未修改"
            )

        TARGET.write_text(
            source.replace(needle, replacement, 1),
            encoding="utf-8",
        )

        write_log("PASS: CommandInput placeholder caret hidden")
        write_log(f"FILE: {TARGET.relative_to(ROOT)}")

    except Exception as exc:
        write_log(f"FAIL: {exc}")
        print(f"FAIL: {exc}")
        sys.exit(1)

    print("PASS: CommandMenu caret fix")
    print("LOG: 1.txt")

if __name__ == "__main__":
    main()
