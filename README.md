# Kumo UI

Kumo UI is a React component library and shadcn-compatible component registry for building modern web applications.

The project provides reusable UI primitives, composable components, docs-shared hooks, and application-level building blocks. It is designed to support both package-based integration and source-level customization through the shadcn registry.

## Project Architecture

Kumo UI has three distinct layers:

| Layer | Location | Responsibility |
| --- | --- | --- |
| UI package | `packages/ui` | Reusable components, hooks, utilities, and docs-shared styles |
| Theme package | `packages/theme` | Theme tokens and CSS variables |
| Component registry | `registry` | Distributable components for shadcn CLI |
| Web application | `apps/web` | Application-specific pages, layouts, and business logic |
| Registry consumer | `apps/registry-test` | Independent consumer integration and build verification |

### Package and Registry

The NPM package and the shadcn registry serve different purposes.

- **NPM package** provides the docs-shared implementation of foundational components and utilities.
- **Registry** distributes composable components into consumer projects, where their source can be customized.
- **Application code** belongs in the consuming application, not in the docs-shared UI package.

Avoid duplicating package implementations in registry source files. Registry entries should reference the package when a component is intended to remain centrally maintained.

## Installation

Install the UI package:

```bash
pnpm add @kumo-group/ui
```

The package requires React 19 and React DOM 19.

For DataTable functionality, install its peer dependency:

```bash
pnpm add @tanstack/react-table
```

## Setup

Import the Kumo UI stylesheet once in your application entry point:

```tsx
import "@kumo-group/ui/globals.css";
```

This stylesheet provides the Tailwind CSS layers, component styling utilities, Geist variable font, and Kumo theme integration.

Use Tailwind CSS 4 in projects consuming the stylesheet.

Do not import the global stylesheet repeatedly from individual components or pages.

## Usage

Components are imported through explicit package subpaths.

### Button

```tsx
import { Button } from "@kumo-group/ui/components/button";

export function Example() {
  return (
    <Button onClick={() => console.log("Clicked")}>
      Click me
    </Button>
  );
}
```

### Sidebar

The sidebar is a collection of composable primitives. The consuming application controls its navigation structure and content.

```tsx
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarTrigger,
} from "@kumo-group/ui/components/sidebar";

export function AppLayout() {
  return (
    <SidebarProvider>
      <Sidebar>
        <SidebarHeader>
          Application
        </SidebarHeader>

        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupLabel>Navigation</SidebarGroupLabel>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton>Dashboard</SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroup>
        </SidebarContent>
      </Sidebar>

      <SidebarInset>
        <header>
          <SidebarTrigger />
        </header>
        <main>Application content</main>
      </SidebarInset>
    </SidebarProvider>
  );
}
```

### CommandMenu

CommandMenu provides a controlled command palette with grouped commands.

```tsx
import { useState } from "react";
import { CommandMenu } from "@kumo-group/ui/components/command-menu";

export function CommandMenuExample() {
  const [open, setOpen] = useState(false);

  const groups = [
    {
      id: "workspace",
      heading: "Workspace",
      items: [
        {
          id: "new-project",
          label: "New project",
          keywords: ["create", "project"],
          shortcut: "⌘ N",
          onSelect: () => console.log("New project"),
        },
      ],
    },
  ];

  return (
    <>
      <button onClick={() => setOpen(true)}>
        Open commands
      </button>

      <CommandMenu
        open={open}
        onOpenChange={setOpen}
        groups={groups}
        placeholder="Search commands..."
      />
    </>
  );
}
```

### ConfigDrawer

ConfigDrawer provides an appearance and layout settings panel. Its configuration values are controlled by the consumer.

```tsx
import { useState } from "react";
import { ConfigDrawer } from "@kumo-group/ui/components/config-drawer";

export function ConfigExample() {
  const [theme, setTheme] = useState<"light" | "dark" | "system">("light");
  const [variant, setVariant] = useState<"sidebar" | "floating" | "inset">("sidebar");
  const [collapsible, setCollapsible] = useState<"offcanvas" | "icon" | "none">("icon");
  const [layout, setLayout] = useState<"default" | "compact" | "full">("default");

  const resetAll = () => {
    setTheme("light");
    setVariant("sidebar");
    setCollapsible("icon");
    setLayout("default");
  };

  return (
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
  );
}
```

### DataTable

DataTable provides composable table building blocks based on TanStack Table.

```tsx
import {
  DataTable,
  DataTablePagination,
  DataTableToolbar,
  DataTableColumnHeader,
} from "@kumo-group/ui/components/data-table";
```

The table state and data model are owned by the consuming application. Use TanStack Table to define columns, row models, sorting, filtering, selection, and pagination.

The package also provides a URL state hook:

```tsx
import { useTableUrlState } from "@kumo-group/ui/hooks/use-table-url-state";
```

Check the hook's TypeScript definition for its supported options and return type.

## Component Registry

Kumo UI maintains a shadcn-compatible registry under `registry/`.

Registry source files describe distributable components and their dependencies. The root `registry.json` includes the component registry configuration.

Current registry entries include:

- `utils`
- `button`
- `command-menu`
- `header`
- `top-nav`
- `data-table`
- `ui-primitives`
- `sidebar`
- `config-drawer`

Registry items are intended to be installed into consumer applications and customized there.

The generated registry artifacts are located in `public/r/`. Keep generated artifacts synchronized with registry source definitions when changing registry entries.

To install a registry item, use the shadcn CLI with the registry item's published URL:

```bash
pnpm dlx shadcn@latest add <registry-item-url>
```

The actual URL depends on where the registry is hosted.

## Development

### Requirements

- Node.js `>=20.19.0`
- pnpm `11.25.0`
- React 19
- Tailwind CSS 4

### Install dependencies

```bash
pnpm install
```

### Build

```bash
pnpm build
```

### Type check

```bash
pnpm typecheck
```

### Lint

```bash
pnpm lint
```

### Run applications

```bash
pnpm dev
```

### Independent registry consumer

The `apps/registry-test` application verifies that published package artifacts can be consumed outside the workspace.

```bash
pnpm --filter registry-test dev
```

Build the independent consumer with:

```bash
pnpm --filter registry-test build
```

## Repository Structure

```text
.
├── apps/
│   ├── web/                  # Main application
│   └── registry-test/        # Independent package consumer
├── packages/
│   ├── ui/                   # React UI component package
│   └── theme/                # Theme styles and tokens
├── registry/
│   ├── components/           # Registry component sources
│   ├── lib/                  # Registry utilities
│   └── registry.json         # Registry definitions
├── public/
│   └── r/                    # Generated registry artifacts
├── scripts/                  # Repository maintenance scripts
├── registry.json             # Root shadcn registry configuration
└── README.md
```

## Design Principles

- Keep foundational components reusable and application-agnostic.
- Prefer composition over large, tightly coupled components.
- Keep business logic and application navigation in consuming applications.
- Keep package imports explicit and stable.
- Treat the NPM package as the source of truth for docs-shared primitives.
- Use the registry for components that consumers should be able to customize.
- Keep generated distribution artifacts synchronized with their source definitions.
- Validate package consumers independently of the monorepo.

## License

See [LICENSE](./LICENSE).
