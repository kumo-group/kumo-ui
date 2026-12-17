# AI Agent Guide

This document defines repository-specific rules for AI coding agents working in Kumo UI.

## 1. Project Scope

Kumo UI is a React component library and shadcn-compatible registry.

It is not an application scaffold and must not become a copy of the complete shadcn-admin application.

The repository has three architectural layers:

1. `packages/ui`: docs-shared component implementations, hooks, utilities, and styles.
2. `registry`: shadcn-compatible distribution definitions and source files.
3. `apps`: applications that consume and demonstrate the docs-shared package.

Keep these boundaries intact.

## 2. Source of Truth

### NPM package

`packages/ui` is the source of truth for docs-shared foundational components.

When changing a docs-shared primitive:

- Modify its implementation in `packages/ui/src`.
- Preserve the public package subpath where possible.
- Keep TypeScript declarations and build exports consistent.
- Do not create a second implementation in the registry.

### Theme package

`packages/theme` owns docs-shared theme tokens and CSS variables.

Do not scatter duplicate theme definitions across applications or components.

### Registry

`registry/` contains shadcn distribution definitions.

Registry components may either:

- Re-export or depend on a docs-shared NPM package component.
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

- The docs-shared stylesheet is exported as `@kumo-group/ui/globals.css`.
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
