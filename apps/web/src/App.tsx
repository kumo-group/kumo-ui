import { useState } from "react"
import { SearchProvider } from "@/components/search-provider"
import { UIPrimitivesShowcase } from "@/components/ui-primitives-showcase"
import { Search as SearchButton } from "@/components/search"
import { useTheme } from "@/components/theme-provider"
import type { CommandMenuGroup } from "@kumo-group/ui/components/command-menu"
import {
  Blocks,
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
  useSidebar,
} from "@kumo-group/ui/components/sidebar"
import { Header } from "@/components/layout/header"
import { TopNav } from "@/components/layout/top-nav"
import { LayoutProvider, useLayout } from "@/components/layout-provider"
import { ConfigDrawer } from "@/components/config-drawer"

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
  { title: "UI Primitives", icon: Blocks },
]

function SidebarNavigation({
  active,
  onSelect,
}: {
  active: string
  onSelect: (value: string) => void
}) {
  const { isMobile, setOpenMobile } = useSidebar()
  const { variant, collapsible } = useLayout()

  return (
    <Sidebar variant={variant} collapsible={collapsible}>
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

function DemoContent({
  active,
  onSelect,
}: {
  active: string
  onSelect: (value: string) => void
}) {
  const { layout } = useLayout()

  const contentClassName = {
    default: "w-full p-6",
    compact: "mx-auto w-full max-w-5xl p-4",
    full: "w-full max-w-none p-6",
  }[layout]

  return (
    <SidebarInset>
      <Header className="border-b">
        <div className="font-medium">{active}</div>
        <TopNav
          className="ml-4"
          links={navigation.map((item) => ({
            title: item.title,
            href: "#",
            isActive: active === item.title,
          }))}
          onNavigate={(link) => onSelect(link.title)}
        />
        <div className="ml-auto flex items-center gap-1">
          <SearchButton />
          <ConfigDrawer />
        </div>
      </Header>

      <main className={`flex flex-col gap-6 ${contentClassName}`}>
        {active === "UI Primitives" ? (
          <UIPrimitivesShowcase />
        ) : (
          <>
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
          </>
        )}
      </main>
    </SidebarInset>
  )
}

export function App() {
  const [active, setActive] = useState("Overview")
  const { setTheme } = useTheme()

  const commandGroups: CommandMenuGroup[] = [
    {
      id: "navigation",
      heading: "Navigation",
      items: navigation.map((item) => ({
        id: `navigate-${item.title.toLowerCase()}`,
        label: item.title,
        keywords: [item.title, "navigation"],
        icon: <item.icon className="size-4" />,
        onSelect: () => setActive(item.title),
      })),
    },
    {
      id: "appearance",
      heading: "Appearance",
      items: [
        {
          id: "theme-light",
          label: "Light theme",
          keywords: ["theme", "appearance", "light"],
          onSelect: () => setTheme("light"),
        },
        {
          id: "theme-dark",
          label: "Dark theme",
          keywords: ["theme", "appearance", "dark"],
          onSelect: () => setTheme("dark"),
        },
        {
          id: "theme-system",
          label: "System theme",
          keywords: ["theme", "appearance", "system"],
          onSelect: () => setTheme("system"),
        },
      ],
    },
  ]

  return (
    <SearchProvider groups={commandGroups}>
      <LayoutProvider>
        <SidebarProvider defaultOpen={readSidebarState()}>
          <SidebarNavigation active={active} onSelect={setActive} />
          <DemoContent active={active} onSelect={setActive} />
        </SidebarProvider>
      </LayoutProvider>
    </SearchProvider>
  )
}
