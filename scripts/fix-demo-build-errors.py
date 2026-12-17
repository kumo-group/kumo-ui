from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP = ROOT / "apps/web/src/App.tsx"
SIDEBAR = ROOT / "packages/ui/src/components/sidebar.tsx"


def replace_exact(path: Path, old: str, new: str, description: str):
    content = path.read_text(encoding="utf-8")
    count = content.count(old)

    if count != 1:
        raise RuntimeError(
            f"{description}: expected exactly 1 match, found {count} "
            f"in {path.relative_to(ROOT)}"
        )

    path.write_text(content.replace(old, new, 1), encoding="utf-8")
    print(f"Fixed: {description}")


def main():
    replace_exact(
        APP,
        'function DemoContent({ active }: { active: string }) {',
        '''function DemoContent({
  active,
  onSelect,
}: {
  active: string
  onSelect: (value: string) => void
}) {''',
        "Pass navigation callback into DemoContent",
    )

    replace_exact(
        APP,
        'onNavigate={(link) => setActive(link.title)}',
        'onNavigate={(link) => onSelect(link.title)}',
        "Fix TopNav navigation callback scope",
    )

    replace_exact(
        APP,
        '<DemoContent active={active} />',
        '<DemoContent active={active} onSelect={setActive} />',
        "Connect DemoContent to App state",
    )

    replace_exact(
        SIDEBAR,
        "import { VariantProps, cva } from 'class-variance-authority'",
        "import { cva } from 'class-variance-authority'\n"
        "import type { VariantProps } from 'class-variance-authority'",
        "Use type-only import for VariantProps",
    )

    print("\nAll fixes applied.")


if __name__ == "__main__":
    main()