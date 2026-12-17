import type { LucideIcon } from "lucide-react"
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
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@kumo-group/ui/components/sidebar"

import { useLayout } from "@/components/layout-provider"

export type NavigationItem = {
  title: string
  icon: LucideIcon
}

export const navigation: NavigationItem[] = [
  { title: "Overview", icon: Home },
  { title: "Inbox", icon: Inbox },
  { title: "Calendar", icon: Calendar },
  { title: "Search", icon: Search },
  { title: "Settings", icon: Settings },
  { title: "UI Primitives", icon: Blocks },
]

export type AppSidebarProps = {
  active: string
  onSelect: (value: string) => void
}

export function AppSidebar({ active, onSelect }: AppSidebarProps) {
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
