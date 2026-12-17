import { useState } from "react"
import { RotateCcw, Settings2 } from "lucide-react"
import { Button } from "@kumo-group/ui/components/button"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@kumo-group/ui/components/sheet"
import {
  RadioGroup,
  RadioGroupItem,
} from "@kumo-group/ui/components/radio-group"
import { useTheme } from "@/components/theme-provider"
import { useLayout } from "@/components/layout-provider"
import { useSidebar } from "@kumo-group/ui/components/sidebar"

type Choice = {
  value: string
  label: string
  description?: string
}

function ChoiceGroup({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: Choice[]
  onChange: (value: string) => void
}) {
  return (
    <section className="space-y-3">
      <h3 className="text-sm font-medium">{label}</h3>
      <RadioGroup
        value={value}
        onValueChange={onChange}
        className="grid gap-2"
      >
        {options.map((option) => (
          <label
            key={option.value}
            className="flex cursor-pointer items-start gap-3 rounded-lg border p-3 transition-colors hover:bg-accent"
          >
            <RadioGroupItem value={option.value} className="mt-0.5" />
            <span className="grid gap-0.5">
              <span className="text-sm font-medium">{option.label}</span>
              {option.description && (
                <span className="text-xs text-muted-foreground">
                  {option.description}
                </span>
              )}
            </span>
          </label>
        ))}
      </RadioGroup>
    </section>
  )
}

export function ConfigDrawer() {
  const [open, setOpen] = useState(false)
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
    <>
      <Button
        variant="ghost"
        size="icon"
        aria-label="Open appearance settings"
        title="Appearance settings"
        onClick={() => setOpen(true)}
      >
        <Settings2 className="size-4" />
      </Button>

      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-md">
          <SheetHeader>
            <SheetTitle>Appearance</SheetTitle>
            <SheetDescription>
              Customize the appearance and layout of your workspace.
            </SheetDescription>
          </SheetHeader>

          <div className="space-y-7 px-4 pb-6">
            <ChoiceGroup
              label="Theme"
              value={theme}
              onChange={(value) => setTheme(value as "light" | "dark" | "system")}
              options={[
                { value: "system", label: "System", description: "Follow system preference" },
                { value: "light", label: "Light" },
                { value: "dark", label: "Dark" },
              ]}
            />

            <ChoiceGroup
              label="Sidebar style"
              value={variant}
              onChange={(value) => setVariant(value as typeof variant)}
              options={[
                { value: "sidebar", label: "Sidebar", description: "Standard sidebar appearance" },
                { value: "floating", label: "Floating", description: "Sidebar with spacing and rounded corners" },
                { value: "inset", label: "Inset", description: "Inset sidebar layout" },
              ]}
            />

            <ChoiceGroup
              label="Sidebar behavior"
              value={collapsible}
              onChange={(value) => setCollapsible(value as typeof collapsible)}
              options={[
                { value: "icon", label: "Icon", description: "Collapse to an icon rail" },
                { value: "offcanvas", label: "Offcanvas", description: "Hide the sidebar completely" },
                { value: "none", label: "None", description: "Keep the sidebar permanently expanded" },
              ]}
            />

            <ChoiceGroup
              label="Content layout"
              value={layout}
              onChange={(value) => setLayout(value as typeof layout)}
              options={[
                { value: "default", label: "Default", description: "Standard content spacing" },
                { value: "compact", label: "Compact", description: "Narrower content with tighter spacing" },
                { value: "full", label: "Full width", description: "Use the available content width" },
              ]}
            />

            <div className="flex items-center justify-between border-t pt-5">
              <Button variant="outline" onClick={resetAll}>
                <RotateCcw className="mr-2 size-4" />
                Reset all
              </Button>
              <Button variant="ghost" onClick={() => setOpen(false)}>
                Close
              </Button>
            </div>
          </div>
        </SheetContent>
      </Sheet>
    </>
  )
}
