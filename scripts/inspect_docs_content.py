from pathlib import Path
from datetime import datetime
import json

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/content"
TARGET = ROOT / "packages/docs-content"
LOG = ROOT / "1.txt"

def main():
    lines = []

    def out(value=""):
        lines.append(str(value))
        print(value)

    out("=" * 68)
    out("Inspect: @fumadocs/content -> docs-content")
    out(f"Started: {datetime.now().isoformat()}")
    out(f"Repository: {ROOT}")
    out("=" * 68)

    out(f"\nSource exists: {SOURCE.is_dir()}")
    out(f"Target exists: {TARGET.exists()}")

    if not SOURCE.is_dir():
        out("[ERROR] Source directory does not exist")
        LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return 1

    out("\n[1] Source file inventory")
    files = sorted(
        p.relative_to(SOURCE).as_posix()
        for p in SOURCE.rglob("*")
        if p.is_file()
        and "node_modules" not in p.parts
        and ".git" not in p.parts
    )
    out(f"File count: {len(files)}")
    for name in files:
        out(f"  {name}")

    out("\n[2] Package metadata")
    package_file = SOURCE / "package.json"
    if package_file.is_file():
        package = json.loads(package_file.read_text(encoding="utf-8"))
        for key in (
            "name", "version", "type", "main", "module",
            "types", "exports", "files", "scripts",
            "dependencies", "devDependencies", "peerDependencies",
        ):
            if key in package:
                out(f"{key}: {json.dumps(package[key], ensure_ascii=False, indent=2)}")
    else:
        out("[ERROR] package.json missing")

    out("\n[3] TypeScript configuration")
    for name in ("tsconfig.json", "tsconfig.build.json"):
        path = SOURCE / name
        if path.is_file():
            out(f"--- {name} ---")
            out(path.read_text(encoding="utf-8"))

    out("\n[4] README")
    readme = SOURCE / "README.md"
    if readme.is_file():
        out(readme.read_text(encoding="utf-8"))

    out("\n[5] References inside source package")
    needles = (
        "@fumadocs/content",
        "fumadocs-content",
        "@fumadocs/core",
        "fumadocs-core",
        "@fumadocs/tsconfig",
        "tsconfig",
    )
    for path in sorted(SOURCE.rglob("*")):
        if not path.is_file() or path.suffix not in {
            ".json", ".jsonc", ".ts", ".tsx", ".js", ".jsx",
            ".mjs", ".cjs", ".md", ".mdx", ".yaml", ".yml",
        }:
            continue
        if "node_modules" in path.parts or ".git" in path.parts:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(content.splitlines(), 1):
            if any(needle in line for needle in needles):
                out(f"{path.relative_to(ROOT)}:{number}: {line.strip()}")

    out("\n[6] Workspace references to source package")
    for path in sorted(ROOT.rglob("package.json")):
        if any(part in path.parts for part in (
            "node_modules", ".git", ".next", "dist", "build",
        )):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if "@fumadocs/content" in content:
            out(f"{path.relative_to(ROOT)}")
            for number, line in enumerate(content.splitlines(), 1):
                if "@fumadocs/content" in line:
                    out(f"  {number}: {line.strip()}")

    out("\nInspection complete. No files were modified.")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())