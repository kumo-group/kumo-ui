#!/usr/bin/env python3

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]

TARGETS = [
    "package.json",
    "tsconfig.json",
    "tsconfig.build.json",
    "tsconfig.lib.json",
    "vite.config.ts",
    "vite.config.js",
    "tsup.config.ts",
    "rollup.config.ts",
    "tsconfig.node.json",
    "packages/ui/package.json",
    "packages/ui/tsconfig.json",
    "packages/ui/tsconfig.build.json",
    "packages/ui/vite.config.ts",
    "packages/ui/tsup.config.ts",
]

def show_file(relative):
    path = ROOT / relative
    if not path.is_file():
        return

    print(f"\n{'=' * 80}")
    print(relative)
    print('=' * 80)

    try:
        content = path.read_text(encoding="utf-8")
    except Exception as exc:
        print(f"READ ERROR: {exc}")
        return

    if path.name == "package.json":
        try:
            data = json.loads(content)
            print(json.dumps({
                "name": data.get("name"),
                "scripts": data.get("scripts"),
                "types": data.get("types"),
                "typings": data.get("typings"),
                "exports": data.get("exports"),
                "devDependencies": {
                    k: v for k, v in data.get("devDependencies", {}).items()
                    if any(x in k for x in ("typescript", "vite", "rollup", "tsup", "dts"))
                },
            }, ensure_ascii=False, indent=2))
            return
        except Exception:
            pass

    print(content)

def count_files(path, suffix):
    if not path.exists():
        return 0
    return sum(1 for p in path.rglob(f"*{suffix}") if p.is_file())

def main():
    print(f"Repository: {ROOT}")

    for relative in TARGETS:
        show_file(relative)

    print(f"\n{'=' * 80}")
    print("UI SOURCE / DIST TYPE FILES")
    print('=' * 80)

    paths = [
        ROOT / "packages/ui/src",
        ROOT / "packages/ui/dist",
    ]

    for path in paths:
        print(f"\n{path.relative_to(ROOT)}")
        if not path.exists():
            print("NOT FOUND")
            continue

        for suffix in (".ts", ".tsx", ".d.ts"):
            print(f"  {suffix}: {count_files(path, suffix)}")

    dist = ROOT / "packages/ui/dist/components/data-table"
    print("\nDataTable dist files:")
    if dist.exists():
        for path in sorted(dist.rglob("*")):
            if path.is_file():
                print(f"  {path.relative_to(ROOT)}")
    else:
        print("  NOT FOUND")

    print("\nPotential declaration-generation configuration:")
    needles = (
        "declaration",
        "emitDeclarationOnly",
        "declarationDir",
        "vite-plugin-dts",
        "rollup-plugin-dts",
        "dts:",
        "tsc",
    )

    for base in (ROOT / "packages/ui", ROOT / "scripts"):
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in (".json", ".ts", ".js", ".mjs", ".cjs"):
                continue
            if "node_modules" in path.parts or "dist" in path.parts:
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except Exception:
                continue

            matches = [
                (i, line.strip())
                for i, line in enumerate(lines, 1)
                if any(needle in line for needle in needles)
            ]
            if matches:
                print(f"\n{path.relative_to(ROOT)}")
                for line_no, line in matches:
                    print(f"  {line_no}: {line}")

if __name__ == "__main__":
    main()