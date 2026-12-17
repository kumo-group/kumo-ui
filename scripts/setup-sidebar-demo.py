
#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "apps/web/src/App.tsx"

APP = r'''import { useState } from "react"
import {
  Calendar,
  Home,
  Inbox,
  Search,
  Settings,
} from "lucide-react"

import {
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
} from "@kumo-group/ui/components/sidebar"

function readSidebarState() {
  const match = document.cookie.match(
    /(?:^|;\s*)sidebar_state=(true|false)(?:;|$)/
  )

  return match ? match[1] === "true" : true
}

const navigation = [
  { title: "Overview", icon: Home },
  { title: "Inbox", icon: Inbox },
  { title: "Calendar", icon: Calendar },
  { title: "Search", icon: Search },
  { title: "Settings", icon: Settings },
]

function SidebarNavigation({
  active,
  onSelect,
}: {
  active: string
  onSelect: (value: string) => void
}) {
  const { isMobile, setOpenMobile } = useSidebar()

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <div className="flex h-8 items-center gap-2 px-2 font-semibold">
          <div className="flex size-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
            K
          </div>
          <span>Kumo UI</span>
        </div>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Workspace</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {navigation.map((item) => (
                <SidebarMenuItem key={item.title}>
                  <SidebarMenuButton
                    isActive={active === item.title}
                    tooltip={item.title}
                    onClick={() => {
                      onSelect(item.title)
                      if (isMobile) setOpenMobile(false)
                    }}
                  >
                    <item.icon />
                    <span>{item.title}</span>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter>
        <div className="px-2 py-2 text-xs text-muted-foreground">
          Sidebar interaction test
        </div>
      </SidebarFooter>
    </Sidebar>
  )
}

function DemoContent() {
  const [active, setActive] = useState("Overview")

  return (
    <SidebarInset>
      <header className="flex h-14 items-center gap-3 border-b px-4">
        <SidebarTrigger />
        <div className="font-medium">{active}</div>
        <div className="ml-auto text-xs text-muted-foreground">
          Press Ctrl/Cmd + B
        </div>
      </header>

      <main className="flex flex-col gap-6 p-6">
        <section className="space-y-2">
          <h1 className="text-2xl font-semibold">Sidebar validation</h1>
          <p className="text-sm text-muted-foreground">
            Test sidebar behavior on desktop and mobile.
          </p>
        </section>

        <section className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-lg border p-4">
            <h2 className="mb-2 font-medium">Keyboard shortcut</h2>
            <p className="text-sm text-muted-foreground">
              Use Ctrl+B or Cmd+B outside editable fields.
            </p>
          </div>

          <div className="rounded-lg border p-4">
            <h2 className="mb-2 font-medium">Cookie persistence</h2>
            <p className="text-sm text-muted-foreground">
              Collapse or expand the sidebar, then refresh the page.
            </p>
            <p className="mt-2 break-all font-mono text-xs">
              {document.cookie.split(";").find((item) =>
                item.trim().startsWith("sidebar_state=")
              ) ?? "sidebar_state not written yet"}
            </p>
          </div>
        </section>

        <section className="space-y-3 rounded-lg border p-4">
          <h2 className="font-medium">Shortcut exclusion tests</h2>

          <div className="space-y-1">
            <label htmlFor="shortcut-input" className="text-sm">
              Input
            </label>
            <input
              id="shortcut-input"
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              placeholder="Focus here and press Ctrl/Cmd + B"
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="shortcut-textarea" className="text-sm">
              Textarea
            </label>
            <textarea
              id="shortcut-textarea"
              className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              placeholder="Focus here and press Ctrl/Cmd + B"
            />
          </div>

          <div className="space-y-1">
            <div className="text-sm">Contenteditable</div>
            <div
              contentEditable="plaintext-only"
              suppressContentEditableWarning
              className="min-h-20 rounded-md border bg-background p-3 text-sm"
            >
              Focus here and press Ctrl/Cmd + B
            </div>
          </div>
        </section>

        <section className="rounded-lg border p-4">
          <h2 className="mb-2 font-medium">Current selection</h2>
          <p className="text-sm text-muted-foreground">{active}</p>
        </section>
      </main>
    </SidebarInset>
  )
}

export function App() {
  const [active, setActive] = useState("Overview")

  return (
    <SidebarProvider defaultOpen={readSidebarState()}>
      <SidebarNavigation active={active} onSelect={setActive} />
      <DemoContent />
    </SidebarProvider>
  )
}
'''

if not TARGET.exists():
    raise SystemExit(f"Target not found: {TARGET}")

original = TARGET.read_text(encoding="utf-8")

if "Project ready!" not in original:
    raise SystemExit(
        "App.tsx is not the expected starter page. "
        "No files were changed."
    )

TARGET.write_text(APP, encoding="utf-8")

print(f"Updated: {TARGET.relative_to(ROOT)}")
