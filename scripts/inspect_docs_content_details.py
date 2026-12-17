from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "fumadocs-dev/packages/content"
LOG = ROOT / "1.txt"

FILES = [
    "src/index.ts",
    "src/runtime.ts",
    "tsdown.config.ts",
    "vitest.config.ts",
    ".oxlintrc.json",
    "package.json",
    "tsconfig.json",
]

NEEDLES = [
    "@fumadocs/content",
    "fumadocs-core",
    "fumadocs-ui",
    "fumadocs-cli",
    "fumadocs-dev",
    "tsconfig",
]


def main():
    output = []

    def emit(value=""):
        output.append(str(value))
        print(value)

    emit("=" * 68)
    emit("Inspect details: @fumadocs/content")
    emit(f"Started: {datetime.now().isoformat()}")
    emit("=" * 68)

    for name in FILES:
        path = SOURCE / name
        emit(f"\n{'=' * 20} {name} {'=' * 20}")

        if not path.is_file():
            emit("[MISSING]")
            continue

        emit(path.read_text(encoding="utf-8"))

    emit("\n" + "=" * 68)
    emit("Workspace references")
    emit("=" * 68)

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue

        if any(part in path.parts for part in (
            "node_modules", ".git", "dist", "build",
        )):
            continue

        if path.suffix not in {
            ".json", ".jsonc", ".ts", ".tsx", ".js",
            ".jsx", ".mjs", ".cjs", ".yaml", ".yml",
            ".md", ".mdx",
        }:
            continue

        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue

        matches = [
            (number, line.strip())
            for number, line in enumerate(lines, 1)
            if any(needle in line for needle in NEEDLES)
        ]

        if matches:
            emit(f"\n{path.relative_to(ROOT)}")
            for number, line in matches:
                emit(f"  {number}: {line}")

    LOG.write_text("\n".join(output) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()