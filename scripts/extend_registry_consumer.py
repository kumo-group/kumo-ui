
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "apps/registry-test/src/App.tsx"
LOG = ROOT / "1.txt"

IMPORT_OLD = """import { Button } from '@kumo-group/ui/components/button'
"""
IMPORT_NEW = """import { Button } from '@kumo-group/ui/components/button'
import { CommandMenu } from '@kumo-group/ui/components/command-menu'
import { ConfigDrawer } from '@kumo-group/ui/components/config-drawer'
"""

COMPONENT_MARKER = "function App() {"

COMPONENTS = r'''function CommandMenuDemo() {
  const [open, setOpen] = React.useState(false)
  const [lastCommand, setLastCommand] = React.useState('None')

  const groups = [
    {
      id: 'workspace',
      heading: 'Workspace',
      items: [
        {
          id: 'new-project',
          label: 'New project',
          keywords: ['create', 'project'],
          shortcut: '⌘ N',
          onSelect: () => setLastCommand('New project'),
        },
        {
          id: 'settings',
          label: 'Open settings',
          keywords: ['preferences', 'configuration'],
          shortcut: '⌘ ,',
          onSelect: () => setLastCommand('Open settings'),
        },
      ],
    },
    {
      id: 'account',
      heading: 'Account',
      items: [
        {
          id: 'profile',
          label: 'Open profile',
          keywords: ['user', 'account'],
          onSelect: () => setLastCommand('Open profile'),
        },
      ],
    },
  ]

  return (
    <section className="max-w-2xl space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Command Menu</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Search commands, select an item, and verify that the dialog closes.
        </p>
      </div>

      <Button onClick={() => setOpen(true)}>Open command menu</Button>
      <p className="text-sm text-muted-foreground">
        Last command: <strong>{lastCommand}</strong>
      </p>

      <CommandMenu
        open={open}
        onOpenChange={setOpen}
        groups={groups}
        placeholder="Search workspace commands..."
        emptyMessage="No matching commands."
        title="Workspace commands"
        description="Choose a command to run."
      />
    </section>
  )
}

function ConfigDrawerDemo() {
  const [theme, setTheme] = React.useState<'light' | 'dark' | 'system'>('light')
  const [variant, setVariant] = React.useState<'sidebar' | 'floating' | 'inset'>('sidebar')
  const [collapsible, setCollapsible] = React.useState<'offcanvas' | 'icon' | 'none'>('icon')
  const [layout, setLayout] = React.useState<'default' | 'compact' | 'full'>('default')

  const resetAll = () => {
    setTheme('light')
    setVariant('sidebar')
    setCollapsible('icon')
    setLayout('default')
  }

  return (
    <section className="max-w-2xl space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Config Drawer</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Change each setting and verify that values are controlled by the consumer.
        </p>
      </div>

      <ConfigDrawer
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

      <dl className="grid gap-2 rounded-lg border p-4 text-sm sm:grid-cols-2">
        <div><dt className="text-muted-foreground">Theme</dt><dd className="font-medium">{theme}</dd></div>
        <div><dt className="text-muted-foreground">Sidebar style</dt><dd className="font-medium">{variant}</dd></div>
        <div><dt className="text-muted-foreground">Sidebar behavior</dt><dd className="font-medium">{collapsible}</dd></div>
        <div><dt className="text-muted-foreground">Content layout</dt><dd className="font-medium">{layout}</dd></div>
      </dl>
    </section>
  )
}

'''

NAV_OLD = """              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={activeSection === 'datatable'}
                  onClick={() => setActiveSection('datatable')}
                >
                  Data Table
                </SidebarMenuButton>
              </SidebarMenuItem>
"""

NAV_NEW = NAV_OLD + """              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={activeSection === 'command-menu'}
                  onClick={() => setActiveSection('command-menu')}
                >
                  Command Menu
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem>
                <SidebarMenuButton
                  isActive={activeSection === 'config-drawer'}
                  onClick={() => setActiveSection('config-drawer')}
                >
                  Config Drawer
                </SidebarMenuButton>
              </SidebarMenuItem>
"""

BRANCH_OLD = """          ) : (
            <section className="space-y-5">
              <div>
                <h1 className="text-2xl font-bold">Data Table</h1>
                <p className="mt-1 text-sm text-muted-foreground">
                  Sorting, filtering, selection, column visibility and pagination.
                </p>
              </div>
              <DataTableDemo />
            </section>
          )}
"""

BRANCH_NEW = """          ) : activeSection === 'datatable' ? (
            <section className="space-y-5">
              <div>
                <h1 className="text-2xl font-bold">Data Table</h1>
                <p className="mt-1 text-sm text-muted-foreground">
                  Sorting, filtering, selection, column visibility and pagination.
                </p>
              </div>
              <DataTableDemo />
            </section>
          ) : activeSection === 'command-menu' ? (
            <CommandMenuDemo />
          ) : (
            <ConfigDrawerDemo />
          )}
"""


def replace_once(content: str, old: str, new: str, label: str) -> str:
    count = content.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one match, found {count}"
        )
    return content.replace(old, new, 1)


def main():
    logs = []

    if not TARGET.is_file():
        raise SystemExit(f"FAIL: missing file: {TARGET}")

    content = TARGET.read_text(encoding="utf-8")

    if (
        "function CommandMenuDemo()" in content
        and "function ConfigDrawerDemo()" in content
        and "activeSection === 'command-menu'" in content
        and "activeSection === 'config-drawer'" in content
    ):
        logs.append("PASS: Registry consumer demos already present")
    else:
        content = replace_once(
            content, IMPORT_OLD, IMPORT_NEW, "component imports"
        )
        logs.append("PASS: added CommandMenu and ConfigDrawer imports")

        content = replace_once(
            content, COMPONENT_MARKER,
            COMPONENTS + COMPONENT_MARKER,
            "demo components insertion"
        )
        logs.append("PASS: added interactive consumer demos")

        content = replace_once(
            content, NAV_OLD, NAV_NEW, "sidebar navigation"
        )
        logs.append("PASS: added consumer navigation entries")

        content = replace_once(
            content, BRANCH_OLD, BRANCH_NEW, "main content branches"
        )
        logs.append("PASS: added CommandMenu and ConfigDrawer pages")

        TARGET.write_text(content, encoding="utf-8")

    LOG.write_text("\n".join(logs) + "\n", encoding="utf-8")
    print("\n".join(logs))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        message = f"FAIL: {exc}"
        LOG.write_text(message + "\n", encoding="utf-8")
        print(message)
        raise SystemExit(1)
