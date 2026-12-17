from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = Path("/tmp/kumo-ui-registry-build")

FILES = [
    "apps/web/package.json",
    "apps/web/components.json",
    "apps/web/tsconfig.json",
    "apps/web/src/App.tsx",
    "packages/ui/package.json",
    "registry/registry.json",
]

def show_file(relative):
    path = ROOT / relative
    print(f"\n{'=' * 80}\n{relative}\n{'=' * 80}")

    if not path.is_file():
        print("[NOT FOUND]")
        return

    content = path.read_text(encoding="utf-8", errors="replace")
    print(content[:12000])
    if len(content) > 12000:
        print(f"\n... truncated ({len(content)} chars total)")


def show_tree(path, max_depth=4):
    print(f"\n{'=' * 80}\nBUILD OUTPUT: {path}\n{'=' * 80}")

    if not path.exists():
        print("[BUILD OUTPUT NOT FOUND]")
        return

    for item in sorted(path.rglob("*")):
        relative = item.relative_to(path)
        if len(relative.parts) > max_depth:
            continue
        if item.is_file():
            print(f"FILE {relative} ({item.stat().st_size} bytes)")
        elif item.is_dir():
            print(f"DIR  {relative}/")


def show_registry_item():
    path = BUILD_DIR / "ui-primitives.json"
    if not path.is_file():
        candidates = list(BUILD_DIR.rglob("ui-primitives.json"))
        if not candidates:
            print("\n[ui-primitives.json NOT FOUND]")
            return
        path = candidates[0]

    print(f"\n{'=' * 80}\nGENERATED REGISTRY ITEM: {path}\n{'=' * 80}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        print(json.dumps(data, indent=2, ensure_ascii=False)[:20000])
    except json.JSONDecodeError as exc:
        print(f"[INVALID JSON] {exc}")


def main():
    print(f"Repository: {ROOT}")

    for relative in FILES:
        show_file(relative)

    show_tree(BUILD_DIR)
    show_registry_item()

    print("\n" + "=" * 80)
    print("DEMO COMPONENT DIRECTORIES")
    print("=" * 80)

    for relative in [
        "apps/web/src/components",
        "apps/web/src/lib",
        "packages/ui/src/components",
    ]:
        path = ROOT / relative
        print(f"\n{relative}:")
        if not path.is_dir():
            print("  [NOT FOUND]")
            continue

        for item in sorted(path.iterdir()):
            print(f"  {'DIR ' if item.is_dir() else 'FILE'} {item.name}")


if __name__ == "__main__":
    main()