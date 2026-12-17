
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "registry/registry.json"

components = {
    "header": {
        "path": "registry/components/header/header.tsx",
        "content": '''import * as React from "react"
import { cn } from "@kumo-group/ui/lib/utils"
import { Separator } from "@kumo-group/ui/components/separator"
import { SidebarTrigger } from "@kumo-group/ui/components/sidebar"

export type HeaderProps = React.ComponentProps<"header"> & {
  fixed?: boolean
  showSidebarTrigger?: boolean
}

export function Header({
  className,
  fixed = false,
  showSidebarTrigger = true,
  children,
  ...props
}: HeaderProps) {
  const [offset, setOffset] = React.useState(0)

  React.useEffect(() => {
    const onScroll = () => setOffset(window.scrollY)
    onScroll()
    window.addEventListener("scroll", onScroll, { passive: true })
    return () => window.removeEventListener("scroll", onScroll)
  }, [])

  const elevated = fixed && offset > 10

  return (
    <header
      data-slot="header"
      className={cn(
        "z-50 h-16",
        fixed && "sticky top-0 w-full",
        elevated ? "shadow" : "shadow-none",
        className
      )}
      {...props}
    >
      <div
        className={cn(
          "relative flex h-full items-center gap-3 p-4 sm:gap-4",
          elevated &&
            "after:absolute after:inset-0 after:-z-10 after:bg-background/20 after:backdrop-blur-lg"
        )}
      >
        {showSidebarTrigger && (
          <>
            <SidebarTrigger
              variant="outline"
              className="max-md:scale-125"
            />
            <Separator orientation="vertical" className="h-6" />
          </>
        )}
        {children}
      </div>
    </header>
  )
}
''',
        "item": {
            "name": "header",
            "type": "registry:ui",
            "title": "Header",
            "description": "Page header with optional sidebar trigger and sticky scroll styling.",
            "dependencies": ["@kumo-group/ui"],
            "files": [{
                "path": "registry/components/header/header.tsx",
                "type": "registry:ui",
                "target": "components/layout/header.tsx"
            }]
        }
    },
    "top-nav": {
        "path": "registry/components/top-nav/top-nav.tsx",
        "content": '''import * as React from "react"
import { Menu } from "lucide-react"
import { cn } from "@kumo-group/ui/lib/utils"
import { Button } from "@kumo-group/ui/components/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@kumo-group/ui/components/dropdown-menu"

export type TopNavLink = {
  title: string
  href: string
  isActive?: boolean
  disabled?: boolean
}

export type TopNavProps = React.ComponentProps<"nav"> & {
  links: TopNavLink[]
  onNavigate?: (link: TopNavLink) => void
}

export function TopNav({
  className,
  links,
  onNavigate,
  ...props
}: TopNavProps) {
  const handleNavigate = (
    event: React.MouseEvent<HTMLAnchorElement>,
    link: TopNavLink
  ) => {
    if (link.disabled) {
      event.preventDefault()
      return
    }

    if (onNavigate) {
      event.preventDefault()
      onNavigate(link)
    }
  }

  return (
    <>
      <DropdownMenu modal={false}>
        <DropdownMenuTrigger asChild>
          <Button
            size="icon"
            variant="outline"
            className="md:size-7 lg:hidden"
            aria-label="Toggle navigation menu"
          >
            <Menu />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent side="bottom" align="start">
          {links.map((link) => (
            <DropdownMenuItem
              key={`${link.title}-${link.href}`}
              disabled={link.disabled}
              onSelect={(event) => {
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
              </a>
            </DropdownMenuItem>
          ))}
        </DropdownMenuContent>
      </DropdownMenu>

      <nav
        className={cn(
          "hidden items-center space-x-4 lg:flex xl:space-x-6",
          className
        )}
        {...props}
      >
        {links.map((link) => (
          <a
            key={`${link.title}-${link.href}`}
            href={link.href}
            aria-current={link.isActive ? "page" : undefined}
            aria-disabled={link.disabled || undefined}
            onClick={(event) => handleNavigate(event, link)}
            className={cn(
              "text-sm font-medium transition-colors hover:text-primary",
              !link.isActive && "text-muted-foreground",
              link.disabled && "pointer-events-none opacity-50"
            )}
          >
            {link.title}
          </a>
        ))}
      </nav>
    </>
  )
}
'''
        ,
        "item": {
            "name": "top-nav",
            "type": "registry:ui",
            "title": "Top Navigation",
            "description": "Responsive top navigation with mobile dropdown and optional navigation callback.",
            "dependencies": ["@kumo-group/ui", "lucide-react"],
            "files": [{
                "path": "registry/components/top-nav/top-nav.tsx",
                "type": "registry:ui",
                "target": "components/layout/top-nav.tsx"
            }]
        }
    }
}

# Validate all inputs before writing anything.
if not REGISTRY.is_file():
    raise SystemExit(f"Registry not found: {REGISTRY}")

registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
items = registry.get("items")
if not isinstance(items, list):
    raise SystemExit("Invalid registry: 'items' must be an array")

existing_names = {item.get("name") for item in items}
conflicts = existing_names.intersection(components)
if conflicts:
    raise SystemExit(f"Registry items already exist: {sorted(conflicts)}")

for component in components.values():
    target = ROOT / component["path"]
    if target.exists():
        raise SystemExit(f"Target file already exists: {target}")

# Commit the changes only after every validation has passed.
for component in components.values():
    target = ROOT / component["path"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(component["content"], encoding="utf-8")

registry["items"].extend(
    component["item"] for component in components.values()
)
REGISTRY.write_text(
    json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)

print("Created:")
for component in components.values():
    print(f"  {component['path']}")
print("Updated: registry/registry.json")
