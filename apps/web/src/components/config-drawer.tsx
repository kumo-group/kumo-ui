import { ConfigDrawer as ConfigDrawerView } from "@kumo-group/ui/components/config-drawer"
import { useTheme } from "@/components/theme-provider"
import { useLayout } from "@/components/layout-provider"
import { useSidebar } from "@kumo-group/ui/components/sidebar"

export function ConfigDrawer() {
  const { theme, setTheme } = useTheme()
  const {
    variant,
    collapsible,
    layout,
    setVariant,
    setCollapsible,
    setLayout,
    resetLayout,
  } = useLayout()
  const { setOpen: setSidebarOpen } = useSidebar()

  function resetAll() {
    setTheme("system")
    setSidebarOpen(true)
    resetLayout()
  }

  return (
    <ConfigDrawerView
      theme={theme}
      onThemeChange={setTheme}
      variant={variant}
      onVariantChange={setVariant}
      collapsible={collapsible}
      onCollapsibleChange={setCollapsible}
      layout={layout}
      onLayoutChange={setLayout}
      onResetAll={resetAll}
    />
  )
}
