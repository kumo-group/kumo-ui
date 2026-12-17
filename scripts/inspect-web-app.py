
#!/usr/bin/env python3

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "apps/web/src"

SKIP = {"node_modules", "dist", "build", ".git"}

KEYWORDS = (
    "ThemeProvider",
    "SearchProvider",
    "useTheme",
    "setTheme",
    "createBrowserRouter",
    "BrowserRouter",
    "RouterProvider",
    "SidebarProvider",
    "CommandMenu",
    "Search",
)

def main():
    if not SRC.is_dir():
        raise SystemExit(f"Source directory not found: {SRC}")

    files = sorted(
        p for p in SRC.rglob("*")
        if p.is_file()
        and p.suffix in {".ts", ".tsx", ".js", ".jsx", ".json", ".css"}
        and not any(x in SKIP for x in p.relative_to(SRC).parts)
    )

    print("=== SOURCE TREE ===")
    for p in files:
        print(p.relative_to(ROOT))

    print("\n=== APPLICATION ENTRY AND PROVIDERS ===")

    selected = []
    for p in files:
        name = p.name.lower()
        if (
            name in {
                "main.tsx", "app.tsx", "index.tsx",
                "providers.tsx", "theme-provider.tsx",
                "sidebar.tsx", "layout.tsx",
            }
            or any(x in name for x in ("provider", "layout", "router", "search"))
        ):
            selected.append(p)

    for p in selected:
        print("\n" + "=" * 80)
        print(f"FILE: {p.relative_to(ROOT)}")
        print("=" * 80)
        print(p.read_text(errors="replace"))

    print("\n=== RELATED REFERENCES ===")
    for p in files:
        if p.suffix not in {".ts", ".tsx"}:
            continue
        try:
            lines = p.read_text(errors="replace").splitlines()
        except OSError:
            continue

        for i, line in enumerate(lines, 1):
            if any(word in line for word in KEYWORDS):
                print(f"{p.relative_to(ROOT)}:{i}: {line.strip()}")

if __name__ == "__main__":
    main()
