
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP = ROOT / "apps/web/src/App.tsx"
TOP_NAV = ROOT / "registry/components/top-nav/top-nav.tsx"

if not APP.is_file() or not TOP_NAV.is_file():
    raise SystemExit("Required source files are missing.")

app = APP.read_text(encoding="utf-8")
top_nav = TOP_NAV.read_text(encoding="utf-8")

# Validate the expected original application structure.
old_import = '''import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarTrigger,
  useSidebar,
} from "@kumo-group/ui/components/sidebar"'''

new_import = '''import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  useSidebar,
} from "@kumo-group/ui/components/sidebar"
import { Header } from "@/components/layout/header"
import { TopNav } from "@/components/layout/top-nav"'''

old_header = '''      <header className="flex h-14 items-center gap-3 border-b px-4">
        <SidebarTrigger />
        <div className="font-medium">{active}</div>
        <div className="ml-auto"><SearchButton /></div>
      </header>'''

new_header = '''      <Header className="border-b">
        <div className="font-medium">{active}</div>
        <TopNav
          className="ml-4"
          links={navigation.map((item) => ({
            title: item.title,
            href: "#",
            isActive: active === item.title,
          }))}
          onNavigate={(link) => setActive(link.title)}
        />
        <div className="ml-auto">
          <SearchButton />
        </div>
      </Header>'''

checks = [
    (old_import in app, "Could not find the expected Sidebar import block."),
    (old_header in app, "Could not find the original DemoContent header."),
    ('import { Header } from "@/components/layout/header"' not in app,
     "Header import already exists; refusing duplicate integration."),
    ('import { TopNav } from "@/components/layout/top-nav"' not in app,
     "TopNav import already exists; refusing duplicate integration."),
    ('onClick={(event) => {' not in top_nav,
     "TopNav already appears to have a mobile click handler; inspect manually."),
]

for passed, message in checks:
    if not passed:
        raise SystemExit(message)

# Fix mobile navigation: intercept the anchor click, invoke the callback,
# and let Radix close the dropdown through its normal selection behavior.
old_mobile_item = '''              onSelect={(event) => {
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

new_mobile_item = '''              asChild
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

if old_mobile_item not in top_nav:
    raise SystemExit("Could not find the expected mobile TopNav item block.")

# Apply changes in memory first; only write after all checks pass.
updated_app = app.replace(old_import, new_import, 1)
updated_app = updated_app.replace(old_header, new_header, 1)
updated_top_nav = top_nav.replace(old_mobile_item, new_mobile_item, 1)

TOP_NAV.write_text(updated_top_nav, encoding="utf-8")
APP.write_text(updated_app, encoding="utf-8")

print("Updated:")
print("  registry/components/top-nav/top-nav.tsx")
print("  apps/web/src/App.tsx")
