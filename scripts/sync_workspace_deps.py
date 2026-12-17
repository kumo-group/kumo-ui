
#!/usr/bin/env python3

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "1.txt"


def write_log(message):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def run(command):
    write_log("$ " + " ".join(command))
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )

    output = result.stdout or ""
    print(output, end="", flush=True)

    with LOG.open("a", encoding="utf-8") as f:
        f.write(output)

    if result.returncode != 0:
        raise RuntimeError(
            f"命令执行失败，退出码：{result.returncode}"
        )


def main():
    LOG.write_text("", encoding="utf-8")

    write_log("Synchronize pnpm workspace dependencies")
    write_log(f"Repository: {ROOT}")

    manifest = ROOT / "packages/docs-ui/package.json"
    lockfile = ROOT / "pnpm-lock.yaml"

    if not manifest.is_file() or not lockfile.is_file():
        raise RuntimeError("缺少 docs-ui manifest 或 pnpm-lock.yaml")

    import json
    data = json.loads(manifest.read_text(encoding="utf-8"))

    if data.get("devDependencies", {}).get("tinyexec") != "^1.4.0":
        raise RuntimeError("docs-ui 的 tinyexec 声明与预期不一致")

    lock = lockfile.read_text(encoding="utf-8")
    section = lock.split("  packages/docs-ui:", 1)

    if len(section) != 2 or "tinyexec:" not in section[1].split(
        "\n  packages/", 1
    )[0]:
        raise RuntimeError("pnpm-lock.yaml 中 docs-ui 未记录 tinyexec")

    run([
        "pnpm",
        "install",
        "--frozen-lockfile",
        "--ignore-scripts",
    ])

    write_log("Workspace dependency synchronization: PASS")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        write_log(f"[ERROR] {exc}")
        sys.exit(1)
