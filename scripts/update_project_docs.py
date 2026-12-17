
from pathlib import Path
from datetime import datetime
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"
README = ROOT / "README.md"
AGENTS = ROOT / "AGENTS.md"

README_CONTENT = r'''# Kumo UI

Kumo UI is a React component library and shadcn-compatible component registry for building modern web applications.

The project provides reusable UI primitives, composable components, shared hooks, and application-level building blocks. It is designed to support both package-based integration and source-level customization through the shadcn registry.

## Project Architecture

Kumo UI has three distinct layers:

| Layer | Location | Responsibility |
| --- | --- | --- |
| UI package | `packages/ui` | Reusable components, hooks, utilities, and shared styles |
| Theme package | `packages/theme` | Theme tokens and CSS variables |
| Component registry | `registry` | Distributable components for shadcn CLI |
| Web application | `apps/web` | Application-specific pages, layouts, and business logic |
| Registry consumer | `apps/registry-test` | Independent consumer integration and build verification |

### Package and Registry

The NPM package and the shadcn registry serve different purposes.

- **NPM package** provides the shared implementation of foundational components and utilities.
- **Registry** distributes composable components into consumer projects, where their source can be customized.
- **Application code** belongs in the consuming application, not in the shared UI package.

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
- Treat the NPM package as the source of truth for shared primitives.
- Use the registry for components that consumers should be able to customize.
- Keep generated distribution artifacts synchronized with their source definitions.
- Validate package consumers independently of the monorepo.

## License

See [LICENSE](./LICENSE).
'''

AGENTS_CONTENT = r'''# AI Agent Guide

This document defines repository-specific rules for AI coding agents working in Kumo UI.

## 1. Project Scope

Kumo UI is a React component library and shadcn-compatible registry.

It is not an application scaffold and must not become a copy of the complete shadcn-admin application.

The repository has three architectural layers:

1. `packages/ui`: shared component implementations, hooks, utilities, and styles.
2. `registry`: shadcn-compatible distribution definitions and source files.
3. `apps`: applications that consume and demonstrate the shared package.

Keep these boundaries intact.

## 2. Source of Truth

### NPM package

`packages/ui` is the source of truth for shared foundational components.

When changing a shared primitive:

- Modify its implementation in `packages/ui/src`.
- Preserve the public package subpath where possible.
- Keep TypeScript declarations and build exports consistent.
- Do not create a second implementation in the registry.

### Theme package

`packages/theme` owns shared theme tokens and CSS variables.

Do not scatter duplicate theme definitions across applications or components.

### Registry

`registry/` contains shadcn distribution definitions.

Registry components may either:

- Re-export or depend on a shared NPM package component.
- Provide a composable component intended to be copied into a consumer project.

Choose the distribution model deliberately. Do not duplicate foundational package source without a clear reason.

Keep these files synchronized when registry definitions change:

- `registry/registry.json`
- Relevant files under `registry/components/` and `registry/lib/`
- Generated files under `public/r/`

### Applications

`apps/web` contains application-specific layout, routing, pages, and business logic.

`apps/registry-test` is an independent consumer used to validate package integration.

Do not move application-specific behavior into `packages/ui` merely to simplify imports.

## 3. Public API Rules

- Prefer explicit imports such as `@kumo-group/ui/components/button`.
- Preserve existing public exports unless a deliberate API change is required.
- Export public types when consumers need them.
- Keep component props typed and predictable.
- Prefer controlled state when the consuming application owns configuration.
- Avoid introducing hidden global state or application-specific assumptions.
- Do not expose internal implementation files as public APIs without a reason.

Before changing a public API, inspect its current consumers in both `apps/web` and `apps/registry-test`.

## 4. Component Design

- Prefer small composable primitives.
- Keep layout and navigation behavior configurable.
- Preserve keyboard accessibility and focus behavior.
- Use semantic HTML and accessible labels.
- Preserve Radix and cmdk interaction contracts.
- Keep responsive behavior inside the component where it is a component responsibility.
- Keep routing, permissions, business data, and application workflows in the consuming application.
- Avoid unnecessary wrapper layers and one-file-per-directory structures.

Do not make visual changes based only on assumptions. Inspect the relevant component implementation and styles first.

## 5. Styling

- The shared stylesheet is exported as `@kumo-group/ui/globals.css`.
- The project uses Tailwind CSS 4.
- Shared design tokens belong in `packages/theme`.
- Component styles should use the existing token system.
- Avoid introducing unrelated global selectors.
- Do not add duplicate CSS imports to individual pages.
- Keep class names and CSS behavior compatible with the package build.

## 6. Dependencies

- React and React DOM are peer dependencies.
- TanStack Table is a peer dependency for table consumers.
- Check `packages/ui/package.json` before adding dependencies.
- Avoid adding a dependency when an existing project dependency already provides the required capability.
- Keep package exports, runtime dependencies, peer dependencies, and generated declarations aligned.

Do not assume a dependency is available to consumers merely because it exists in the monorepo root.

## 7. Registry Rules

When adding or changing a registry item:

1. Inspect the source component and its imports.
2. Define the correct registry item type.
3. Declare external dependencies.
4. Declare registry dependencies where needed.
5. Use valid source paths and consumer target paths.
6. Regenerate the corresponding `public/r/` artifacts.
7. Verify the generated manifest and referenced files.
8. Verify installation or consumption through an independent consumer.

Do not claim that an item is installable until its generated artifact and hosted registry URL have been verified.

## 8. Validation

Use the narrowest relevant validation while developing.

Typical repository commands:

```bash
pnpm install
pnpm --filter @kumo-group/ui build
pnpm --filter @kumo-group/ui typecheck
pnpm --filter registry-test build
pnpm lint
pnpm build
```

Run commands only when relevant to the change. Avoid repeating validations that have already passed without intervening code changes.

For package or registry changes, prioritize the independent consumer:

```bash
pnpm --filter registry-test build
```

A successful workspace build alone does not prove that the published package can be consumed independently.

When a validation fails:

- Record the exact command.
- Capture the first meaningful error and relevant context.
- Distinguish code failures from environment or dependency failures.
- Do not report a check as passing unless it actually completed successfully.

## 9. Repository Workflow

- Inspect the current branch and working tree before making changes.
- Do not switch branches or modify unrelated branches.
- Do not overwrite user changes.
- Do not stage, commit, reset, or discard changes unless explicitly requested.
- Keep changes scoped to the requested task.
- Prefer reproducible scripts for repetitive repository modifications.
- Put repository execution scripts under `scripts/`.
- Repository scripts that produce execution logs must write them to the root `1.txt`.
- Treat `1.txt` as a temporary log. Do not delete it without explicit agreement during final cleanup.

## 10. Documentation

- Write project documentation in English unless explicitly requested otherwise.
- Document behavior that is verified in source code.
- Keep examples aligned with actual exported names and import paths.
- Do not invent APIs, registry URLs, configuration options, or supported environments.
- Update README examples when public APIs change.
- Keep this guide focused on durable repository rules rather than temporary migration tasks.

## 11. Change Completion

Before declaring a task complete:

- Review the final diff.
- Check for unrelated modifications.
- Verify public imports and type declarations when relevant.
- Verify registry artifacts when registry sources change.
- Run the relevant consumer or package validation.
- Report exactly what changed and what was or was not tested.
'''

def log(message):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")

def main():
    LOG.write_text(
        f"Documentation update\n{datetime.now().isoformat()}\n",
        encoding="utf-8",
    )

    try:
        branch = subprocess.check_output(
            ["git", "branch", "--show-current"],
            cwd=ROOT,
            text=True,
        ).strip()

        if branch != "feat/sidebar-primitives":
            raise RuntimeError(
                f"Expected feat/sidebar-primitives, found {branch!r}"
            )

        current_readme = README.read_text(encoding="utf-8") if README.exists() else ""

        if current_readme and not current_readme.startswith(
            "# shadcn/ui monorepo template"
        ):
            raise RuntimeError(
                "README.md has changed from the inspected version. "
                "Refusing to overwrite it."
            )

        if AGENTS.exists():
            raise RuntimeError(
                "AGENTS.md already exists. Refusing to overwrite it."
            )

        README.write_text(README_CONTENT, encoding="utf-8")
        log("PASS: README.md updated")

        AGENTS.write_text(AGENTS_CONTENT, encoding="utf-8")
        log("PASS: AGENTS.md created")

        for path in (README, AGENTS):
            content = path.read_text(encoding="utf-8")
            if not content.strip():
                raise RuntimeError(f"Empty documentation file: {path.name}")

        log("PASS: documentation files verified")
        log("FILES: README.md, AGENTS.md")

        print("PASS: README.md updated")
        print("PASS: AGENTS.md created")
        print("PASS: documentation files verified")
        print("LOG: 1.txt")

    except Exception as exc:
        log(f"FAIL: {exc}")
        print(f"FAIL: {exc}")
        sys.exit(1)

if __name__ == "__main__":
    main()
