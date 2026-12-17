
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

files = {
    ROOT / "registry/components/header/header.tsx":
        ROOT / "apps/web/src/components/layout/header.tsx",
    ROOT / "registry/components/top-nav/top-nav.tsx":
        ROOT / "apps/web/src/components/layout/top-nav.tsx",
}

for source, target in files.items():
    if not source.is_file():
        raise SystemExit(f"Source file not found: {source}")

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Copied: {target.relative_to(ROOT)}")

# Fix mobile navigation click handling in both Registry and app copies.
for target in [
    ROOT / "registry/components/top-nav/top-nav.tsx",
    ROOT / "apps/web/src/components/layout/top-nav.tsx",
]:
    content = target.read_text(encoding="utf-8")

    old = '''              onSelect={(event) => {
                if (onNavigate && !link.disabled) {
                  event.preventDefault()
                  onNavigate(link)
                }
              }}
              asChild
            >
              <a
                href={link.href}
                aria-current={link.isActive ? "page" : undefined}
                className={cn(!link.isActive && "text-muted-foreground")}
              >
                {link.title}
              </a>'''

    new = '''              asChild
            >
              <a
                href={link.href}
                aria-current={link.isActive ? "page" : undefined}
                aria-disabled={link.disabled || undefined}
                className={cn(
                  !link.isActive && "text-muted-foreground",
                  link.disabled && "pointer-events-none opacity-50"
                )}
                onClick={(event) => handleNavigate(event, link)}
              >
                {link.title}
              </a>'''

    if old in content:
        content = content.replace(old, new, 1)
        target.write_text(content, encoding="utf-8")
        print(f"Fixed mobile navigation: {target.relative_to(ROOT)}")
    elif "onClick={(event) => handleNavigate(event, link)}" in content:
        print(f"Already fixed: {target.relative_to(ROOT)}")
    else:
        raise SystemExit(
            f"Unexpected TopNav structure; inspect manually: {target}"
        )

print("Header and TopNav integration files are ready.")
