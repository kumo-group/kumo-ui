
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

def run(args):
    p = subprocess.run(
        args, cwd=ROOT, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    output = p.stdout or ""
    print(output, end="")
    with LOG.open("a", encoding="utf-8") as f:
        f.write("\n$ " + " ".join(args) + "\n")
        f.write(output)
        if output and not output.endswith("\n"):
            f.write("\n")
        f.write(f"[exit code: {p.returncode}]\n")
    if p.returncode:
        raise RuntimeError(f"Command failed: {' '.join(args)}")

def main():
    branch = subprocess.check_output(
        ["git", "branch", "--show-current"],
        cwd=ROOT, text=True
    ).strip()
    if branch != "feat/sidebar-primitives":
        raise RuntimeError(f"Wrong branch: {branch}")

    # 只清理临时日志中的行尾空格，不修改源码。
    if LOG.exists():
        lines = LOG.read_text(encoding="utf-8").splitlines()
        LOG.write_text(
            "\n".join(line.rstrip() for line in lines) + "\n",
            encoding="utf-8"
        )

    with LOG.open("a", encoding="utf-8") as f:
        f.write(
            f"\n===== Step 3 final check {datetime.now().isoformat()} =====\n"
        )

    print(f"Branch: {branch}")
    run(["git", "diff", "--check"])
    run(["git", "status", "--short"])
    run(["git", "diff", "--stat"])
    run(["git", "diff", "--cached", "--stat"])

    # 检查业务页面中 TanStack Table 和 URL Hook 的实际使用位置。
    matches = []
    for base in (ROOT / "apps" / "web",):
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.suffix not in (".ts", ".tsx"):
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            if "useReactTable" in content or "useTableUrlState" in content:
                matches.append(path)

    print("\nBusiness table files:")
    for path in matches:
        print(path.relative_to(ROOT))
        content = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(content, 1):
            if "useReactTable" in line or "useTableUrlState" in line:
                print(f"  {i}: {line.strip()}")

    with LOG.open("a", encoding="utf-8") as f:
        f.write("\nBusiness table files:\n")
        for path in matches:
            f.write(str(path.relative_to(ROOT)) + "\n")

    print("\nStep 3 final check completed.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}")
        with LOG.open("a", encoding="utf-8") as f:
            f.write(f"\nERROR: {exc}\n")
        sys.exit(1)
