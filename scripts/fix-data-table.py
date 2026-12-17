
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "packages/ui"
SRC = UI / "src"

ICON_FILES = {
    "column-header.tsx": {
        "imports": {
            "ArrowDownIcon": "ArrowDown",
            "ArrowUpIcon": "ArrowUp",
            "CaretSortIcon": "ArrowUpDown",
            "EyeNoneIcon": "EyeOff",
        },
    },
    "faceted-filter.tsx": {
        "imports": {
            "CheckIcon": "Check",
            "PlusCircledIcon": "CirclePlus",
        },
    },
    "pagination.tsx": {
        "imports": {
            "ChevronLeftIcon": "ChevronLeft",
            "ChevronRightIcon": "ChevronRight",
            "DoubleArrowLeftIcon": "ChevronsLeft",
            "DoubleArrowRightIcon": "ChevronsRight",
        },
    },
    "toolbar.tsx": {
        "imports": {
            "Cross2Icon": "X",
        },
    },
    "view-options.tsx": {
        "imports": {
            "MixerHorizontalIcon": "SlidersHorizontal",
        },
    },
}

def replace_icon_imports():
    for filename, config in ICON_FILES.items():
        path = SRC / "components/data-table" / filename
        content = path.read_text(encoding="utf-8")

        # Match only the import declaration from @radix-ui/react-icons.
        # Do not allow the expression to cross another import statement.
        match = re.search(
            r"(?m)^import\s*\{([^}]*)\}\s*from\s*['\"]@radix-ui/react-icons['\"]\s*;?",
            content,
        )
        if not match:
            # Already migrated by a previous partial execution.
            if re.search(
                r"(?m)^import\s*\{[^}]*\}\s*from\s*['\"]lucide-react['\"]",
                content,
            ):
                continue

            raise RuntimeError(
                f"Expected Radix or Lucide icon import not found: {path}"
            )

        old_names = [
            name.strip()
            for name in match.group(1).split(",")
            if name.strip()
        ]

        mapping = config["imports"]
        missing = set(old_names) - set(mapping)
        if missing:
            raise RuntimeError(
                f"Unmapped icons in {filename}: {sorted(missing)}"
            )

        new_import = "import {\n  " + ",\n  ".join(
            mapping[name] for name in old_names
        ) + ",\n} from 'lucide-react'"

        content = content[:match.start()] + new_import + content[match.end():]

        for old_name, new_name in mapping.items():
            content = re.sub(
                rf"\b{re.escape(old_name)}\b",
                new_name,
                content,
            )

        path.write_text(content, encoding="utf-8")
        print(f"Updated icons: {path.relative_to(ROOT)}")


def replace_page_numbers():
    path = SRC / "lib/utils.ts"
    content = path.read_text(encoding="utf-8")

    pattern = re.compile(
        r"export function getPageNumbers\(currentPage: number, totalPages: number\) \{"
        r"[\s\S]*?\n\}",
    )

    replacement = '''export function getPageNumbers(
  currentPage: number,
  totalPages: number
): (number | string)[] {
  const pageCount = Number.isFinite(totalPages)
    ? Math.max(0, Math.floor(totalPages))
    : 0

  if (pageCount === 0) {
    return []
  }

  const page = Number.isFinite(currentPage)
    ? Math.min(pageCount, Math.max(1, Math.floor(currentPage)))
    : 1

  const maxVisiblePages = 5
  const pages: (number | string)[] = []

  if (pageCount <= maxVisiblePages) {
    for (let i = 1; i <= pageCount; i++) {
      pages.push(i)
    }
    return pages
  }

  pages.push(1)

  if (page <= 3) {
    pages.push(2, 3, 4, "...", pageCount)
  } else if (page >= pageCount - 2) {
    pages.push("...")
    for (let i = pageCount - 3; i <= pageCount; i++) {
      pages.push(i)
    }
  } else {
    pages.push("...", page - 1, page, page + 1, "...", pageCount)
  }

  return pages
}'''

    updated, count = pattern.subn(replacement, content, count=1)
    if count != 1:
        raise RuntimeError("Could not uniquely locate getPageNumbers().")

    path.write_text(updated, encoding="utf-8")
    print("Updated getPageNumbers()")


def update_url_state():
    path = SRC / "hooks/use-table-url-state.ts"
    content = path.read_text(encoding="utf-8")

    old_pagination = '''  const pagination: PaginationState = useMemo(() => {
    const rawPage = (search as SearchRecord)[pageKey]
    const rawPageSize = (search as SearchRecord)[pageSizeKey]
    const pageNum = typeof rawPage === 'number' ? rawPage : defaultPage
    const pageSizeNum =
      typeof rawPageSize === 'number' ? rawPageSize : defaultPageSize
    return { pageIndex: Math.max(0, pageNum - 1), pageSize: pageSizeNum }
  }, [search, pageKey, pageSizeKey, defaultPage, defaultPageSize])'''

    new_pagination = '''  const pagination: PaginationState = useMemo(() => {
    const rawPage = (search as SearchRecord)[pageKey]
    const rawPageSize = (search as SearchRecord)[pageSizeKey]

    const pageNum =
      typeof rawPage === 'number' &&
      Number.isSafeInteger(rawPage) &&
      rawPage >= 1
        ? rawPage
        : defaultPage

    const pageSizeNum =
      typeof rawPageSize === 'number' &&
      Number.isSafeInteger(rawPageSize) &&
      rawPageSize >= 1
        ? rawPageSize
        : defaultPageSize

    return {
      pageIndex: pageNum - 1,
      pageSize: pageSizeNum,
    }
  }, [search, pageKey, pageSizeKey, defaultPage, defaultPageSize])'''

    if old_pagination not in content:
        raise RuntimeError(
            "Could not locate the expected pagination state implementation."
        )

    content = content.replace(old_pagination, new_pagination, 1)

    old_range = '''    const currentPage = (search as SearchRecord)[pageKey]
    const pageNum = typeof currentPage === 'number' ? currentPage : defaultPage
    if (pageCount > 0 && pageNum > pageCount) {'''

    new_range = '''    const currentPage = (search as SearchRecord)[pageKey]
    const pageNum =
      typeof currentPage === 'number' &&
      Number.isSafeInteger(currentPage) &&
      currentPage >= 1
        ? currentPage
        : defaultPage

    if (
      Number.isSafeInteger(pageCount) &&
      pageCount > 0 &&
      pageNum > pageCount
    ) {'''

    if old_range not in content:
        raise RuntimeError(
            "Could not locate the expected ensurePageInRange implementation."
        )

    content = content.replace(old_range, new_range, 1)

    path.write_text(content, encoding="utf-8")
    print("Updated useTableUrlState()")


def remove_radix_icons_dependency():
    package_path = UI / "package.json"
    package = json.loads(package_path.read_text(encoding="utf-8"))

    # Do not remove the dependency if another source file still uses it.
    remaining = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in {"node_modules", ".git", "dist"} for part in path.parts):
            continue
        if path.suffix not in {".ts", ".tsx", ".js", ".jsx", ".json"}:
            continue
        if path == package_path:
            continue

        try:
            if "@radix-ui/react-icons" in path.read_text(
                encoding="utf-8", errors="replace"
            ):
                remaining.append(path)
        except OSError:
            pass

    if remaining:
        print("Dependency retained; references still exist:")
        for path in remaining:
            print(f"  {path.relative_to(ROOT)}")
        return

    dependencies = package.get("dependencies", {})
    if dependencies.pop("@radix-ui/react-icons", None) is not None:
        package_path.write_text(
            json.dumps(package, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print("Removed @radix-ui/react-icons from packages/ui/package.json")
    else:
        print("Radix icons dependency already absent.")


def main():
    # Validate all target files before making changes.
    required = [
        SRC / "lib/utils.ts",
        SRC / "hooks/use-table-url-state.ts",
        UI / "package.json",
    ]
    required += [
        SRC / "components/data-table" / filename
        for filename in ICON_FILES
    ]

    missing = [path for path in required if not path.is_file()]
    if missing:
        raise SystemExit(
            "Missing required files:\n" +
            "\n".join(str(path) for path in missing)
        )

    replace_icon_imports()
    replace_page_numbers()
    update_url_state()
    remove_radix_icons_dependency()

    print("\nDataTable corrections completed.")


if __name__ == "__main__":
    main()
