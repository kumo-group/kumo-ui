#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FD = ROOT / "fumadocs-dev"

def read_json(path):
    try:
        return json.loads(path.read_text())
    except Exception as e:
        return {"_error": str(e)}

def git(*args):
    try:
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, text=True,
            stderr=subprocess.STDOUT
        ).strip()
    except Exception as e:
        return str(e)

def manifest(path):
    data = read_json(path)
    return {
        "path": str(path.relative_to(ROOT)),
        "name": data.get("name"),
        "version": data.get("version"),
        "private": data.get("private", False),
        "engines": data.get("engines", {}),
        "packageManager": data.get("packageManager"),
        "dependencies": data.get("dependencies", {}),
        "devDependencies": data.get("devDependencies", {}),
        "peerDependencies": data.get("peerDependencies", {}),
        "scripts": data.get("scripts", {}),
        "exports": list(data.get("exports", {}).keys()),
    }

def main():
    print("=== GIT ===")
    print("branch:", git("branch", "--show-current"))
    print("commit:", git("rev-parse", "HEAD"))
    print("status:\n", git("status", "--short"))

    print("\n=== ROOT CONFIG ===")
    for name in (
        "package.json",
        "pnpm-workspace.yaml",
        "turbo.json",
        "fumadocs-dev/package.json",
        "fumadocs-dev/pnpm-workspace.yaml",
    ):
        p = ROOT / name
        if p.exists():
            print(f"\n--- {name} ---")
            print(p.read_text())

    print("\n=== WORKSPACE PACKAGES ===")
    files = sorted(FD.glob("packages/*/package.json"))
    files += sorted(FD.glob("apps/*/package.json"))
    files += sorted(FD.glob("examples/*/package.json"))

    packages = [manifest(p) for p in files]
    names = {
        p["name"]: p["path"]
        for p in packages if p["name"]
    }

    for p in packages:
        internal = {}
        for group in (
            "dependencies", "devDependencies", "peerDependencies"
        ):
            for name, version in p[group].items():
                if name in names or version.startswith("workspace:"):
                    internal[name] = {
                        "version": version,
                        "path": names.get(name),
                    }
        p["internalDependencies"] = internal
        print(json.dumps(p, ensure_ascii=False))

    print("\n=== PACKAGE SUMMARY ===")
    print("manifest count:", len(packages))
    print("named packages:", len(names))
    print("duplicate names:")
    seen = set()
    for p in packages:
        name = p["name"]
        if name in seen:
            print("  DUPLICATE:", name, p["path"])
        seen.add(name)

if __name__ == "__main__":
    main()