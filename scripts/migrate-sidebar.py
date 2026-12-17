from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "shadcn-admin-main/src/components/ui/sidebar.tsx"
TARGET = ROOT / "packages/ui/src/components/sidebar.tsx"

REPLACEMENTS = {
    "import { cn } from '@/lib/utils'":
        "import { cn } from '../lib/utils'",
    "import { useIsMobile } from '@/hooks/use-mobile'":
        "import { useIsMobile } from '../hooks/use-mobile'",
    "import { Button } from '@/components/ui/button'":
        "import { Button } from './button'",
    "import { Input } from '@/components/ui/input'":
        "import { Input } from './input'",
    "import { Separator } from '@/components/ui/separator'":
        "import { Separator } from './separator'",
    "} from '@/components/ui/sheet'":
        "} from './sheet'",
    "import { Skeleton } from '@/components/ui/skeleton'":
        "import { Skeleton } from './skeleton'",
    "} from '@/components/ui/tooltip'":
        "} from './tooltip'",
}

def main():
    if not SOURCE.is_file():
        sys.exit(f"Source not found: {SOURCE}")

    if TARGET.exists():
        sys.exit(f"Target already exists, refusing to overwrite: {TARGET}")

    content = SOURCE.read_text(encoding="utf-8")

    for old, new in REPLACEMENTS.items():
        if old not in content:
            sys.exit(f"Expected import not found: {old}")
        content = content.replace(old, new)

    # Guard browser-only cookie access for SSR environments.
    old_cookie = (
        "document.cookie = "
        "`${SIDEBAR_COOKIE_NAME}=${openState}; path=/; "
        "max-age=${SIDEBAR_COOKIE_MAX_AGE}`"
    )
    new_cookie = (
        "if (typeof document !== 'undefined') {\n"
        "        document.cookie = "
        "`${SIDEBAR_COOKIE_NAME}=${openState}; path=/; "
        "max-age=${SIDEBAR_COOKIE_MAX_AGE}`\n"
        "      }"
    )

    if old_cookie not in content:
        sys.exit("Expected sidebar cookie assignment not found")

    content = content.replace(old_cookie, new_cookie)

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(content, encoding="utf-8")

    print(f"Created: {TARGET.relative_to(ROOT)}")
    print("Next: export Sidebar primitives from the package entry points.")

if __name__ == "__main__":
    main()