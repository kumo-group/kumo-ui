
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP_FILE = ROOT / "apps/web/src/App.tsx"
SHOWCASE_FILE = ROOT / "apps/web/src/components/ui-primitives-showcase.tsx"

showcase = r'''import { useState } from "react"
import {
  Alert,
  AlertDescription,
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
  AlertTitle,
  Avatar,
  AvatarFallback,
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
  Checkbox,
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
  RadioGroup,
  RadioGroupItem,
  ScrollArea,
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
  Skeleton,
  Switch,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui-primitives"

function Section({
  title,
  description,
  children,
}: {
  title: string
  description?: string
  children: React.ReactNode
}) {
  return (
    <section className="space-y-4">
      <div className="space-y-1">
        <h2 className="text-lg font-semibold">{title}</h2>
        {description && (
          <p className="text-sm text-muted-foreground">{description}</p>
        )}
      </div>
      {children}
    </section>
  )
}

const buttonClass =
  "inline-flex items-center justify-center rounded-md border bg-background px-3 py-2 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground"

export function UIPrimitivesShowcase() {
  const [checked, setChecked] = useState(true)
  const [enabled, setEnabled] = useState(true)
  const [radio, setRadio] = useState("comfortable")
  const [collapsed, setCollapsed] = useState(false)

  return (
    <div className="space-y-10">
      <section className="space-y-2">
        <h1 className="text-2xl font-semibold">UI Primitives</h1>
        <p className="text-sm text-muted-foreground">
          Interactive showcase for the components registered in Kumo UI.
        </p>
      </section>

      <Section title="Alert" description="Default and destructive variants.">
        <div className="grid gap-4 md:grid-cols-2">
          <Alert>
            <AlertTitle>Heads up</AlertTitle>
            <AlertDescription>
              This is a default alert component.
            </AlertDescription>
          </Alert>
          <Alert variant="destructive">
            <AlertTitle>Error</AlertTitle>
            <AlertDescription>
              This is a destructive alert component.
            </AlertDescription>
          </Alert>
        </div>
      </Section>

      <Section title="Alert Dialog" description="Confirmation dialog with action and cancel controls.">
        <AlertDialog>
          <AlertDialogTrigger className={buttonClass}>
            Open confirmation
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Are you sure?</AlertDialogTitle>
              <AlertDialogDescription>
                This action is only a demonstration. No data will be changed.
              </AlertDialogDescription>
            </AlertDialogHeader>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancel</AlertDialogCancel>
              <AlertDialogAction>Continue</AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </Section>

      <Section title="Avatar" description="Avatar fallback rendering.">
        <div className="flex items-center gap-4">
          <Avatar>
            <AvatarFallback>KU</AvatarFallback>
          </Avatar>
          <Avatar>
            <AvatarFallback>UI</AvatarFallback>
          </Avatar>
          <Avatar>
            <AvatarFallback>JD</AvatarFallback>
          </Avatar>
        </div>
      </Section>

      <Section title="Card" description="Composable card layout.">
        <Card className="max-w-md">
          <CardHeader>
            <CardTitle>Workspace</CardTitle>
            <CardDescription>
              A card composed from the exported card primitives.
            </CardDescription>
            <CardAction>
              <span className="text-xs text-muted-foreground">Demo</span>
            </CardAction>
          </CardHeader>
          <CardContent>
            <p className="text-sm">
              Card content goes here. Header, content and footer are separate
              composition slots.
            </p>
          </CardContent>
          <CardFooter className="border-t">
            <span className="text-sm text-muted-foreground">
              Kumo UI components
            </span>
          </CardFooter>
        </Card>
      </Section>

      <Section title="Checkbox" description="Controlled checkbox state.">
        <div className="flex items-center gap-3">
          <Checkbox
            id="showcase-checkbox"
            checked={checked}
            onCheckedChange={(value) => setChecked(value === true)}
          />
          <label htmlFor="showcase-checkbox" className="text-sm">
            Accept the example setting
          </label>
          <span className="text-xs text-muted-foreground">
            {checked ? "Checked" : "Unchecked"}
          </span>
        </div>
      </Section>

      <Section title="Collapsible" description="Expand and collapse content.">
        <Collapsible
          open={collapsed}
          onOpenChange={setCollapsed}
          className="max-w-lg space-y-2 rounded-lg border p-4"
        >
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium">Advanced settings</span>
            <CollapsibleTrigger className={buttonClass}>
              {collapsed ? "Close" : "Expand"}
            </CollapsibleTrigger>
          </div>
          <CollapsibleContent className="rounded-md bg-muted p-3 text-sm">
            This content is shown when the collapsible component is expanded.
          </CollapsibleContent>
        </Collapsible>
      </Section>

      <Section title="Radio Group" description="Select one option.">
        <RadioGroup value={radio} onValueChange={setRadio}>
          <label className="flex items-center gap-2 text-sm">
            <RadioGroupItem value="compact" />
            Compact
          </label>
          <label className="flex items-center gap-2 text-sm">
            <RadioGroupItem value="comfortable" />
            Comfortable
          </label>
          <label className="flex items-center gap-2 text-sm">
            <RadioGroupItem value="spacious" />
            Spacious
          </label>
        </RadioGroup>
        <p className="text-xs text-muted-foreground">
          Selected: {radio}
        </p>
      </Section>

      <Section title="Scroll Area" description="A constrained vertical scroll viewport.">
        <ScrollArea className="h-40 max-w-lg rounded-md border p-4">
          <div className="space-y-3">
            {Array.from({ length: 12 }, (_, index) => (
              <div
                key={index}
                className="border-b pb-2 text-sm last:border-0"
              >
                Scroll item {index + 1}
              </div>
            ))}
          </div>
        </ScrollArea>
      </Section>

      <Section title="Sheet" description="Side panel dialog.">
        <Sheet>
          <SheetTrigger className={buttonClass}>
            Open sheet
          </SheetTrigger>
          <SheetContent side="right">
            <SheetHeader>
              <SheetTitle>Sheet panel</SheetTitle>
              <SheetDescription>
                This panel is rendered through the Sheet portal.
              </SheetDescription>
            </SheetHeader>
            <div className="px-4 text-sm">
              Sheet content goes here.
            </div>
            <SheetFooter>
              <p className="text-xs text-muted-foreground">
                Close using the X button or Escape.
              </p>
            </SheetFooter>
          </SheetContent>
        </Sheet>
      </Section>

      <Section title="Skeleton" description="Loading placeholders.">
        <div className="flex max-w-md items-center gap-4">
          <Skeleton className="size-12 rounded-full" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-4 w-1/2" />
          </div>
        </div>
      </Section>

      <Section title="Switch" description="Controlled switch state.">
        <div className="flex items-center gap-3">
          <Switch checked={enabled} onCheckedChange={setEnabled} />
          <span className="text-sm">
            Notifications {enabled ? "enabled" : "disabled"}
          </span>
        </div>
      </Section>

      <Section title="Tabs" description="Switch between tab panels.">
        <Tabs defaultValue="overview" className="max-w-lg">
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="details">Details</TabsTrigger>
            <TabsTrigger value="settings">Settings</TabsTrigger>
          </TabsList>
          <TabsContent value="overview" className="rounded-md border p-4 text-sm">
            Overview tab content.
          </TabsContent>
          <TabsContent value="details" className="rounded-md border p-4 text-sm">
            Details tab content.
          </TabsContent>
          <TabsContent value="settings" className="rounded-md border p-4 text-sm">
            Settings tab content.
          </TabsContent>
        </Tabs>
      </Section>
    </div>
  )
}
'''

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one match, found {count}. "
            "No App.tsx changes have been written."
        )
    return source.replace(old, new, 1)


def main():
    if not APP_FILE.exists():
        raise FileNotFoundError(APP_FILE)

    app = APP_FILE.read_text()

    if "UIPrimitivesShowcase" in app:
        raise RuntimeError("Showcase integration already exists in App.tsx.")

    if SHOWCASE_FILE.exists():
        raise RuntimeError(f"Refusing to overwrite existing file: {SHOWCASE_FILE}")

    updated = app

    updated = replace_once(
        updated,
        'import { SearchProvider } from "@/components/search-provider"',
        'import { SearchProvider } from "@/components/search-provider"\n'
        'import { UIPrimitivesShowcase } from "@/components/ui-primitives-showcase"',
        "Showcase import",
    )

    updated = replace_once(
        updated,
        '  Calendar,\n  Home,',
        '  Blocks,\n  Calendar,\n  Home,',
        "Blocks icon import",
    )

    updated = replace_once(
        updated,
        '  { title: "Settings", icon: Settings },\n]',
        '  { title: "Settings", icon: Settings },\n'
        '  { title: "UI Primitives", icon: Blocks },\n]',
        "Navigation item",
    )

    main_open = '      <main className="flex flex-col gap-6 p-6">\n'
    main_close = '      </main>'

    updated = replace_once(
        updated,
        main_open,
        main_open
        + '        {active === "UI Primitives" ? (\n'
        + '          <UIPrimitivesShowcase />\n'
        + '        ) : (\n'
        + '          <>\n',
        "Main content opening",
    )

    updated = replace_once(
        updated,
        main_close,
        '          </>\n'
        '        )}\n'
        + main_close,
        "Main content closing",
    )

    # Write only after all expected App.tsx anchors have been validated.
    SHOWCASE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SHOWCASE_FILE.write_text(showcase)
    APP_FILE.write_text(updated)

    print(f"Created: {SHOWCASE_FILE.relative_to(ROOT)}")
    print(f"Updated: {APP_FILE.relative_to(ROOT)}")
    print("Added UI Primitives to the shared sidebar, top navigation, and command menu.")
    print("Registered showcase sections: 12.")
    print("No component source files or registry definitions were changed.")


if __name__ == "__main__":
    main()
