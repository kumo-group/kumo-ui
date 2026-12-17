    # Kumo UI / shadcn-admin migration audit

- Kumo root: `/Users/cyclone/github/kumo-group/kumo-ui`
- Upstream directory: `/Users/cyclone/github/kumo-group/kumo-ui/shadcn-admin-main`
- Scanned TypeScript files: **84**
- Mode: **read-only**; no source/config files were changed.

## 1. Configuration files found

- `apps/web/components.json`
- `apps/web/package.json`
- `apps/web/tsconfig.app.json`
- `apps/web/tsconfig.json`
- `apps/web/vite.config.ts`
- `package.json`
- `packages/theme/package.json`
- `packages/ui/package.json`
- `packages/ui/tsconfig.json`
- `pnpm-workspace.yaml`
- `registry.json`
- `tsconfig.json`
- `turbo.json`

## 2. Existing implementation comparisons

| Upstream | Kumo target | Both exist | Identical | Upstream lines | Kumo lines |
|---|---|---:|---:|---:|---:|
| `shadcn-admin-main/src/components/ui/button.tsx` | `packages/ui/src/components/button.tsx` | True | False | 58 | 66 |
| `shadcn-admin-main/src/styles/index.css` | `packages/ui/src/styles/globals.css` | True | False | 87 | 11 |
| `shadcn-admin-main/src/styles/theme.css` | `packages/theme/src/theme.css` | True | False | 102 | 0 |

## 3. External dependency inventory

| Package | Upstream range | In Kumo manifests | Kumo range(s) | Files importing |
|---|---|---:|---|---:|
| `@eslint/js` | `^10.0.1` | True | apps/web/package.json: ^10, packages/ui/package.json: ^10 | 0 |
| `@faker-js/faker` | `^10.5.0` | False | — | 0 |
| `@hookform/resolvers` | `^5.2.2` | False | — | 0 |
| `@radix-ui/react-alert-dialog` | `^1.1.15` | False | — | 1 |
| `@radix-ui/react-avatar` | `^1.1.11` | False | — | 1 |
| `@radix-ui/react-checkbox` | `^1.3.3` | False | — | 1 |
| `@radix-ui/react-collapsible` | `^1.1.12` | False | — | 1 |
| `@radix-ui/react-dialog` | `^1.1.15` | False | — | 2 |
| `@radix-ui/react-direction` | `^1.1.1` | False | — | 1 |
| `@radix-ui/react-dropdown-menu` | `^2.1.16` | False | — | 2 |
| `@radix-ui/react-icons` | `^1.3.2` | False | — | 5 |
| `@radix-ui/react-label` | `^2.1.8` | False | — | 2 |
| `@radix-ui/react-popover` | `^1.1.15` | False | — | 1 |
| `@radix-ui/react-radio-group` | `^1.3.8` | False | — | 2 |
| `@radix-ui/react-scroll-area` | `^1.2.10` | False | — | 1 |
| `@radix-ui/react-select` | `^2.2.6` | False | — | 1 |
| `@radix-ui/react-separator` | `^1.1.8` | False | — | 1 |
| `@radix-ui/react-slot` | `^1.2.4` | False | — | 4 |
| `@radix-ui/react-switch` | `^1.2.6` | False | — | 1 |
| `@radix-ui/react-tabs` | `^1.1.13` | False | — | 1 |
| `@radix-ui/react-tooltip` | `^1.2.8` | False | — | 1 |
| `@tailwindcss/vite` | `^4.2.2` | True | apps/web/package.json: ^4, packages/ui/package.json: ^4 | 0 |
| `@tanstack/eslint-plugin-query` | `^5.99.0` | False | — | 0 |
| `@tanstack/react-query` | `^5.99.0` | False | — | 0 |
| `@tanstack/react-query-devtools` | `^5.99.0` | False | — | 0 |
| `@tanstack/react-router` | `^1.168.22` | False | — | 12 |
| `@tanstack/react-router-devtools` | `^1.166.13` | False | — | 0 |
| `@tanstack/react-table` | `^8.21.3` | False | — | 7 |
| `@tanstack/router-plugin` | `^1.167.22` | False | — | 0 |
| `@trivago/prettier-plugin-sort-imports` | `^6.0.2` | False | — | 0 |
| `@types/node` | `^25.6.0` | True | apps/web/package.json: ^24, packages/ui/package.json: ^24 | 0 |
| `@types/react` | `^19.2.14` | True | apps/web/package.json: ^19, packages/ui/package.json: ^19 | 0 |
| `@types/react-dom` | `^19.2.3` | True | apps/web/package.json: ^19, packages/ui/package.json: ^19 | 0 |
| `@vitejs/plugin-react` | `^6.0.1` | True | apps/web/package.json: ^6 | 0 |
| `@vitest/browser-playwright` | `^4.1.4` | False | — | 0 |
| `@vitest/coverage-v8` | `^4.1.4` | False | — | 0 |
| `@vitest/ui` | `^4.1.4` | False | — | 0 |
| `axios` | `^1.20.0` | False | — | 2 |
| `class-variance-authority` | `^0.7.1` | True | apps/web/package.json: ^0.7.1, packages/ui/package.json: ^0.7.1 | 4 |
| `clsx` | `^2.1.1` | True | apps/web/package.json: ^2.1.1 | 1 |
| `cmdk` | `1.1.1` | False | — | 1 |
| `date-fns` | `^4.1.0` | False | — | 1 |
| `eslint` | `^10.2.1` | True | apps/web/package.json: ^10, packages/ui/package.json: ^10 | 0 |
| `eslint-plugin-react-hooks` | `7.1.1` | True | apps/web/package.json: ^7.1.1, packages/ui/package.json: ^7.1.1 | 0 |
| `eslint-plugin-react-refresh` | `^0.5.2` | True | apps/web/package.json: ^0.5.8, packages/ui/package.json: ^0.5.8 | 0 |
| `globals` | `^17.5.0` | True | apps/web/package.json: ^17, packages/ui/package.json: ^17 | 0 |
| `input-otp` | `^1.4.2` | False | — | 1 |
| `knip` | `^6.4.1` | False | — | 0 |
| `lucide-react` | `^1.8.0` | True | apps/web/package.json: ^1.92.0, packages/ui/package.json: ^1.92.0 | 26 |
| `playwright` | `1.65.1` | False | — | 0 |
| `prettier` | `^3.8.3` | True | package.json: ^3.10.2 | 0 |
| `prettier-plugin-tailwindcss` | `^0.7.2` | True | package.json: ^0.8.1 | 0 |
| `react` | `^19.2.5` | True | apps/web/package.json: ^19.3.1, packages/ui/package.json: ^19.3.1 | 47 |
| `react-day-picker` | `9.14.0` | False | — | 1 |
| `react-dom` | `^19.2.5` | True | apps/web/package.json: ^19.3.1, packages/ui/package.json: ^19.3.1 | 0 |
| `react-hook-form` | `^7.72.1` | False | — | 2 |
| `react-top-loading-bar` | `^3.0.2` | False | — | 1 |
| `recharts` | `^3.8.1` | False | — | 0 |
| `sonner` | `^2.0.7` | False | — | 3 |
| `tailwind-merge` | `^3.5.0` | True | apps/web/package.json: ^3.7.3 | 1 |
| `tailwindcss` | `^4.2.2` | True | packages/ui/package.json: ^4 | 0 |
| `tw-animate-css` | `^1.4.0` | True | packages/ui/package.json: ^1.5.0 | 0 |
| `typescript` | `~6.0.3` | True | package.json: ~6.0.2, apps/web/package.json: ~6.0.2, packages/ui/package.json: ~6.0.2 | 0 |
| `typescript-eslint` | `^8.58.2` | True | apps/web/package.json: ^8, packages/ui/package.json: ^8 | 0 |
| `vite` | `^8.1.6` | True | apps/web/package.json: ^8 | 0 |
| `vitest` | `^4.1.4` | False | — | 9 |
| `vitest-browser-react` | `^2.2.0` | False | — | 6 |
| `zod` | `^4.3.6` | True | packages/ui/package.json: ^4.6.7 | 0 |
| `zustand` | `^5.0.12` | False | — | 0 |

## 4. Upstream `@/` alias usage

- `@/assets/...`: 1 files
- `@/components/...`: 31 files
- `@/config/...`: 1 files
- `@/context/...`: 9 files
- `@/hooks/...`: 4 files
- `@/lib/...`: 49 files
- `@/stores/...`: 1 files
- `@/test-utils/...`: 2 files

## 5. Unresolved relative / alias imports

- None detected by the lightweight resolver

## 6. Source file inventory

- `shadcn-admin-main/src/components/coming-soon.tsx`
- `shadcn-admin-main/src/components/command-menu.tsx`
- `shadcn-admin-main/src/components/config-drawer.test.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx`
- `shadcn-admin-main/src/components/confirm-dialog.test.tsx`
- `shadcn-admin-main/src/components/confirm-dialog.tsx`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx`
- `shadcn-admin-main/src/components/data-table/column-header.tsx`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx`
- `shadcn-admin-main/src/components/data-table/index.ts`
- `shadcn-admin-main/src/components/data-table/pagination.tsx`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx`
- `shadcn-admin-main/src/components/data-table/view-options.tsx`
- `shadcn-admin-main/src/components/date-picker.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx`
- `shadcn-admin-main/src/components/layout/app-title.tsx`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx`
- `shadcn-admin-main/src/components/layout/data/sidebar-data.ts`
- `shadcn-admin-main/src/components/layout/header.tsx`
- `shadcn-admin-main/src/components/layout/main.tsx`
- `shadcn-admin-main/src/components/layout/nav-group.tsx`
- `shadcn-admin-main/src/components/layout/nav-user.tsx`
- `shadcn-admin-main/src/components/layout/sidebar-sponsors.tsx`
- `shadcn-admin-main/src/components/layout/team-switcher.tsx`
- `shadcn-admin-main/src/components/layout/top-nav.tsx`
- `shadcn-admin-main/src/components/layout/types.ts`
- `shadcn-admin-main/src/components/long-text.tsx`
- `shadcn-admin-main/src/components/navigation-progress.tsx`
- `shadcn-admin-main/src/components/password-input.test.tsx`
- `shadcn-admin-main/src/components/password-input.tsx`
- `shadcn-admin-main/src/components/profile-dropdown.tsx`
- `shadcn-admin-main/src/components/search.tsx`
- `shadcn-admin-main/src/components/select-dropdown.tsx`
- `shadcn-admin-main/src/components/sign-out-dialog.test.tsx`
- `shadcn-admin-main/src/components/sign-out-dialog.tsx`
- `shadcn-admin-main/src/components/skip-to-main.tsx`
- `shadcn-admin-main/src/components/theme-switch.tsx`
- `shadcn-admin-main/src/components/ui/alert-dialog.tsx`
- `shadcn-admin-main/src/components/ui/alert.tsx`
- `shadcn-admin-main/src/components/ui/avatar.tsx`
- `shadcn-admin-main/src/components/ui/badge.tsx`
- `shadcn-admin-main/src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/ui/calendar.tsx`
- `shadcn-admin-main/src/components/ui/card.tsx`
- `shadcn-admin-main/src/components/ui/checkbox.tsx`
- `shadcn-admin-main/src/components/ui/collapsible.tsx`
- `shadcn-admin-main/src/components/ui/command.tsx`
- `shadcn-admin-main/src/components/ui/dialog.tsx`
- `shadcn-admin-main/src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/ui/form.tsx`
- `shadcn-admin-main/src/components/ui/input-otp.tsx`
- `shadcn-admin-main/src/components/ui/input.tsx`
- `shadcn-admin-main/src/components/ui/label.tsx`
- `shadcn-admin-main/src/components/ui/popover.tsx`
- `shadcn-admin-main/src/components/ui/radio-group.tsx`
- `shadcn-admin-main/src/components/ui/scroll-area.tsx`
- `shadcn-admin-main/src/components/ui/select.tsx`
- `shadcn-admin-main/src/components/ui/separator.tsx`
- `shadcn-admin-main/src/components/ui/sheet.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/ui/skeleton.tsx`
- `shadcn-admin-main/src/components/ui/sonner.tsx`
- `shadcn-admin-main/src/components/ui/switch.tsx`
- `shadcn-admin-main/src/components/ui/table.tsx`
- `shadcn-admin-main/src/components/ui/tabs.tsx`
- `shadcn-admin-main/src/components/ui/textarea.tsx`
- `shadcn-admin-main/src/components/ui/tooltip.tsx`
- `shadcn-admin-main/src/context/direction-provider.tsx`
- `shadcn-admin-main/src/context/font-provider.tsx`
- `shadcn-admin-main/src/context/layout-provider.tsx`
- `shadcn-admin-main/src/context/search-provider.test.tsx`
- `shadcn-admin-main/src/context/search-provider.tsx`
- `shadcn-admin-main/src/context/theme-provider.tsx`
- `shadcn-admin-main/src/hooks/use-dialog-state.tsx`
- `shadcn-admin-main/src/hooks/use-mobile.tsx`
- `shadcn-admin-main/src/hooks/use-table-url-state.test.ts`
- `shadcn-admin-main/src/hooks/use-table-url-state.ts`
- `shadcn-admin-main/src/lib/cookies.test.ts`
- `shadcn-admin-main/src/lib/cookies.ts`
- `shadcn-admin-main/src/lib/handle-server-error.test.ts`
- `shadcn-admin-main/src/lib/handle-server-error.ts`
- `shadcn-admin-main/src/lib/show-submitted-data.tsx`
- `shadcn-admin-main/src/lib/utils.test.ts`
- `shadcn-admin-main/src/lib/utils.ts`

## 7. Full import graph

- `shadcn-admin-main/src/components/coming-soon.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `react`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `@/context/search-provider` → `src/context/search-provider.tsx`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `@/context/theme-provider` → `src/context/theme-provider.tsx`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `@/components/ui/command` → `src/components/ui/command.tsx`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `./layout/data/sidebar-data` → `src/components/layout/data/sidebar-data.ts`
- `shadcn-admin-main/src/components/command-menu.tsx` imports `./ui/scroll-area` → `src/components/ui/scroll-area.tsx`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `@/test-utils/cookies` → `src/test-utils/cookies.ts`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `vitest`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `vitest-browser-react`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `vitest/browser`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `@/lib/cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `@/context/direction-provider` → `src/context/direction-provider.tsx`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `@/context/layout-provider` → `src/context/layout-provider.tsx`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `@/context/theme-provider` → `src/context/theme-provider.tsx`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/config-drawer.test.tsx` imports `./config-drawer` → `src/components/config-drawer.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `react`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@radix-ui/react-radio-group`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-dir` → `src/assets/custom/icon-dir.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-layout-compact` → `src/assets/custom/icon-layout-compact.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-layout-default` → `src/assets/custom/icon-layout-default.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-layout-full` → `src/assets/custom/icon-layout-full.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-sidebar-floating` → `src/assets/custom/icon-sidebar-floating.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-sidebar-inset` → `src/assets/custom/icon-sidebar-inset.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-sidebar-sidebar` → `src/assets/custom/icon-sidebar-sidebar.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-theme-dark` → `src/assets/custom/icon-theme-dark.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-theme-light` → `src/assets/custom/icon-theme-light.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/assets/custom/icon-theme-system` → `src/assets/custom/icon-theme-system.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/context/direction-provider` → `src/context/direction-provider.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/context/layout-provider` → `src/context/layout-provider.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/context/theme-provider` → `src/context/theme-provider.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `@/components/ui/sheet` → `src/components/ui/sheet.tsx`
- `shadcn-admin-main/src/components/config-drawer.tsx` imports `./ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/confirm-dialog.test.tsx` imports `react`
- `shadcn-admin-main/src/components/confirm-dialog.test.tsx` imports `vitest`
- `shadcn-admin-main/src/components/confirm-dialog.test.tsx` imports `vitest-browser-react`
- `shadcn-admin-main/src/components/confirm-dialog.test.tsx` imports `vitest/browser`
- `shadcn-admin-main/src/components/confirm-dialog.test.tsx` imports `./confirm-dialog` → `src/components/confirm-dialog.tsx`
- `shadcn-admin-main/src/components/confirm-dialog.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/confirm-dialog.tsx` imports `@/components/ui/alert-dialog` → `src/components/ui/alert-dialog.tsx`
- `shadcn-admin-main/src/components/confirm-dialog.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `react`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `@tanstack/react-table`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `@/components/ui/badge` → `src/components/ui/badge.tsx`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `@/components/ui/separator` → `src/components/ui/separator.tsx`
- `shadcn-admin-main/src/components/data-table/bulk-actions.tsx` imports `@/components/ui/tooltip` → `src/components/ui/tooltip.tsx`
- `shadcn-admin-main/src/components/data-table/column-header.tsx` imports `@radix-ui/react-icons`
- `shadcn-admin-main/src/components/data-table/column-header.tsx` imports `@tanstack/react-table`
- `shadcn-admin-main/src/components/data-table/column-header.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/data-table/column-header.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/column-header.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `react`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@radix-ui/react-icons`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@tanstack/react-table`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@/components/ui/badge` → `src/components/ui/badge.tsx`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@/components/ui/command` → `src/components/ui/command.tsx`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@/components/ui/popover` → `src/components/ui/popover.tsx`
- `shadcn-admin-main/src/components/data-table/faceted-filter.tsx` imports `@/components/ui/separator` → `src/components/ui/separator.tsx`
- `shadcn-admin-main/src/components/data-table/index.ts` imports `./pagination` → `src/components/data-table/pagination.tsx`
- `shadcn-admin-main/src/components/data-table/index.ts` imports `./column-header` → `src/components/data-table/column-header.tsx`
- `shadcn-admin-main/src/components/data-table/index.ts` imports `./toolbar` → `src/components/data-table/toolbar.tsx`
- `shadcn-admin-main/src/components/data-table/index.ts` imports `./bulk-actions` → `src/components/data-table/bulk-actions.tsx`
- `shadcn-admin-main/src/components/data-table/pagination.tsx` imports `@radix-ui/react-icons`
- `shadcn-admin-main/src/components/data-table/pagination.tsx` imports `@tanstack/react-table`
- `shadcn-admin-main/src/components/data-table/pagination.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/data-table/pagination.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/pagination.tsx` imports `@/components/ui/select` → `src/components/ui/select.tsx`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx` imports `@radix-ui/react-icons`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx` imports `@tanstack/react-table`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx` imports `@/components/ui/input` → `src/components/ui/input.tsx`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx` imports `./faceted-filter` → `src/components/data-table/faceted-filter.tsx`
- `shadcn-admin-main/src/components/data-table/toolbar.tsx` imports `./view-options` → `src/components/data-table/view-options.tsx`
- `shadcn-admin-main/src/components/data-table/view-options.tsx` imports `@radix-ui/react-dropdown-menu`
- `shadcn-admin-main/src/components/data-table/view-options.tsx` imports `@radix-ui/react-icons`
- `shadcn-admin-main/src/components/data-table/view-options.tsx` imports `@tanstack/react-table`
- `shadcn-admin-main/src/components/data-table/view-options.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/data-table/view-options.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/date-picker.tsx` imports `date-fns`
- `shadcn-admin-main/src/components/date-picker.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/date-picker.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/date-picker.tsx` imports `@/components/ui/calendar` → `src/components/ui/calendar.tsx`
- `shadcn-admin-main/src/components/date-picker.tsx` imports `@/components/ui/popover` → `src/components/ui/popover.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `@/context/layout-provider` → `src/context/layout-provider.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `./app-title` → `src/components/layout/app-title.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `./data/sidebar-data` → `src/components/layout/data/sidebar-data.ts`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `./nav-group` → `src/components/layout/nav-group.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `./nav-user` → `src/components/layout/nav-user.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `./sidebar-sponsors` → `src/components/layout/sidebar-sponsors.tsx`
- `shadcn-admin-main/src/components/layout/app-sidebar.tsx` imports `./team-switcher` → `src/components/layout/team-switcher.tsx`
- `shadcn-admin-main/src/components/layout/app-title.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/layout/app-title.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/app-title.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/layout/app-title.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/app-title.tsx` imports `../ui/button` → `src/components/layout/../ui/button.tsx`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/lib/cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/context/layout-provider` → `src/context/layout-provider.tsx`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/context/search-provider` → `src/context/search-provider.tsx`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/components/layout/app-sidebar` → `src/components/layout/app-sidebar.tsx`
- `shadcn-admin-main/src/components/layout/authenticated-layout.tsx` imports `@/components/skip-to-main` → `src/components/skip-to-main.tsx`
- `shadcn-admin-main/src/components/layout/data/sidebar-data.ts` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/data/sidebar-data.ts` imports `../types` → `src/components/layout/data/../types.ts`
- `shadcn-admin-main/src/components/layout/header.tsx` imports `react`
- `shadcn-admin-main/src/components/layout/header.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/layout/header.tsx` imports `@/components/ui/separator` → `src/components/ui/separator.tsx`
- `shadcn-admin-main/src/components/layout/header.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/main.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `react`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `@/components/ui/collapsible` → `src/components/ui/collapsible.tsx`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `../ui/badge` → `src/components/layout/../ui/badge.tsx`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `../ui/dropdown-menu` → `src/components/layout/../ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/layout/nav-group.tsx` imports `./types` → `src/components/layout/types.ts`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `@/hooks/use-dialog-state` → `src/hooks/use-dialog-state.tsx`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `@/components/ui/avatar` → `src/components/ui/avatar.tsx`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/nav-user.tsx` imports `@/components/sign-out-dialog` → `src/components/sign-out-dialog.tsx`
- `shadcn-admin-main/src/components/layout/sidebar-sponsors.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/team-switcher.tsx` imports `react`
- `shadcn-admin-main/src/components/layout/team-switcher.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/team-switcher.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/layout/team-switcher.tsx` imports `@/components/ui/sidebar` → `src/components/ui/sidebar.tsx`
- `shadcn-admin-main/src/components/layout/top-nav.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/layout/top-nav.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/layout/top-nav.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/layout/top-nav.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/layout/top-nav.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/layout/types.ts` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/long-text.tsx` imports `react`
- `shadcn-admin-main/src/components/long-text.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/long-text.tsx` imports `@/components/ui/popover` → `src/components/ui/popover.tsx`
- `shadcn-admin-main/src/components/long-text.tsx` imports `@/components/ui/tooltip` → `src/components/ui/tooltip.tsx`
- `shadcn-admin-main/src/components/navigation-progress.tsx` imports `react`
- `shadcn-admin-main/src/components/navigation-progress.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/navigation-progress.tsx` imports `react-top-loading-bar`
- `shadcn-admin-main/src/components/password-input.test.tsx` imports `react-hook-form`
- `shadcn-admin-main/src/components/password-input.test.tsx` imports `vitest`
- `shadcn-admin-main/src/components/password-input.test.tsx` imports `vitest-browser-react`
- `shadcn-admin-main/src/components/password-input.test.tsx` imports `vitest/browser`
- `shadcn-admin-main/src/components/password-input.test.tsx` imports `@/components/ui/form` → `src/components/ui/form.tsx`
- `shadcn-admin-main/src/components/password-input.test.tsx` imports `./password-input` → `src/components/password-input.tsx`
- `shadcn-admin-main/src/components/password-input.tsx` imports `react`
- `shadcn-admin-main/src/components/password-input.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/password-input.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/password-input.tsx` imports `./ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/profile-dropdown.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/profile-dropdown.tsx` imports `@/hooks/use-dialog-state` → `src/hooks/use-dialog-state.tsx`
- `shadcn-admin-main/src/components/profile-dropdown.tsx` imports `@/components/ui/avatar` → `src/components/ui/avatar.tsx`
- `shadcn-admin-main/src/components/profile-dropdown.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/profile-dropdown.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/profile-dropdown.tsx` imports `@/components/sign-out-dialog` → `src/components/sign-out-dialog.tsx`
- `shadcn-admin-main/src/components/search.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/search.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/search.tsx` imports `@/context/search-provider` → `src/context/search-provider.tsx`
- `shadcn-admin-main/src/components/search.tsx` imports `./ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/select-dropdown.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/select-dropdown.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/select-dropdown.tsx` imports `@/components/ui/form` → `src/components/ui/form.tsx`
- `shadcn-admin-main/src/components/select-dropdown.tsx` imports `@/components/ui/select` → `src/components/ui/select.tsx`
- `shadcn-admin-main/src/components/sign-out-dialog.test.tsx` imports `vitest`
- `shadcn-admin-main/src/components/sign-out-dialog.test.tsx` imports `vitest-browser-react`
- `shadcn-admin-main/src/components/sign-out-dialog.test.tsx` imports `vitest/browser`
- `shadcn-admin-main/src/components/sign-out-dialog.test.tsx` imports `./sign-out-dialog` → `src/components/sign-out-dialog.tsx`
- `shadcn-admin-main/src/components/sign-out-dialog.test.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/sign-out-dialog.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/components/sign-out-dialog.tsx` imports `@/stores/auth-store` → `src/stores/auth-store.ts`
- `shadcn-admin-main/src/components/sign-out-dialog.tsx` imports `@/components/confirm-dialog` → `src/components/confirm-dialog.tsx`
- `shadcn-admin-main/src/components/theme-switch.tsx` imports `react`
- `shadcn-admin-main/src/components/theme-switch.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/theme-switch.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/theme-switch.tsx` imports `@/context/theme-provider` → `src/context/theme-provider.tsx`
- `shadcn-admin-main/src/components/theme-switch.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/theme-switch.tsx` imports `@/components/ui/dropdown-menu` → `src/components/ui/dropdown-menu.tsx`
- `shadcn-admin-main/src/components/ui/alert-dialog.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/alert-dialog.tsx` imports `@radix-ui/react-alert-dialog`
- `shadcn-admin-main/src/components/ui/alert-dialog.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/alert-dialog.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/ui/alert.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/alert.tsx` imports `class-variance-authority`
- `shadcn-admin-main/src/components/ui/alert.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/avatar.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/avatar.tsx` imports `@radix-ui/react-avatar`
- `shadcn-admin-main/src/components/ui/avatar.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/badge.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/badge.tsx` imports `@radix-ui/react-slot`
- `shadcn-admin-main/src/components/ui/badge.tsx` imports `class-variance-authority`
- `shadcn-admin-main/src/components/ui/badge.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/button.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/button.tsx` imports `@radix-ui/react-slot`
- `shadcn-admin-main/src/components/ui/button.tsx` imports `class-variance-authority`
- `shadcn-admin-main/src/components/ui/button.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/calendar.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/calendar.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/calendar.tsx` imports `react-day-picker`
- `shadcn-admin-main/src/components/ui/calendar.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/calendar.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/ui/card.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/card.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/checkbox.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/checkbox.tsx` imports `@radix-ui/react-checkbox`
- `shadcn-admin-main/src/components/ui/checkbox.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/checkbox.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/collapsible.tsx` imports `@radix-ui/react-collapsible`
- `shadcn-admin-main/src/components/ui/command.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/command.tsx` imports `cmdk`
- `shadcn-admin-main/src/components/ui/command.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/command.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/command.tsx` imports `@/components/ui/dialog` → `src/components/ui/dialog.tsx`
- `shadcn-admin-main/src/components/ui/dialog.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/dialog.tsx` imports `@radix-ui/react-dialog`
- `shadcn-admin-main/src/components/ui/dialog.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/dialog.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/dropdown-menu.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/dropdown-menu.tsx` imports `@radix-ui/react-dropdown-menu`
- `shadcn-admin-main/src/components/ui/dropdown-menu.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/dropdown-menu.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/form.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/form.tsx` imports `react-hook-form`
- `shadcn-admin-main/src/components/ui/form.tsx` imports `@radix-ui/react-label`
- `shadcn-admin-main/src/components/ui/form.tsx` imports `@radix-ui/react-slot`
- `shadcn-admin-main/src/components/ui/form.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/form.tsx` imports `@/components/ui/label` → `src/components/ui/label.tsx`
- `shadcn-admin-main/src/components/ui/input-otp.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/input-otp.tsx` imports `input-otp`
- `shadcn-admin-main/src/components/ui/input-otp.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/input-otp.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/input.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/input.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/label.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/label.tsx` imports `@radix-ui/react-label`
- `shadcn-admin-main/src/components/ui/label.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/popover.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/popover.tsx` imports `@radix-ui/react-popover`
- `shadcn-admin-main/src/components/ui/popover.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/radio-group.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/radio-group.tsx` imports `@radix-ui/react-radio-group`
- `shadcn-admin-main/src/components/ui/radio-group.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/radio-group.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/scroll-area.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/scroll-area.tsx` imports `@radix-ui/react-scroll-area`
- `shadcn-admin-main/src/components/ui/scroll-area.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/select.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/select.tsx` imports `@radix-ui/react-select`
- `shadcn-admin-main/src/components/ui/select.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/select.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/separator.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/separator.tsx` imports `@radix-ui/react-separator`
- `shadcn-admin-main/src/components/ui/separator.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/sheet.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/sheet.tsx` imports `@radix-ui/react-dialog`
- `shadcn-admin-main/src/components/ui/sheet.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/sheet.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@radix-ui/react-slot`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `class-variance-authority`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `lucide-react`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/hooks/use-mobile` → `src/hooks/use-mobile.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/components/ui/button` → `src/components/ui/button.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/components/ui/input` → `src/components/ui/input.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/components/ui/separator` → `src/components/ui/separator.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/components/ui/sheet` → `src/components/ui/sheet.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/components/ui/skeleton` → `src/components/ui/skeleton.tsx`
- `shadcn-admin-main/src/components/ui/sidebar.tsx` imports `@/components/ui/tooltip` → `src/components/ui/tooltip.tsx`
- `shadcn-admin-main/src/components/ui/skeleton.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/sonner.tsx` imports `sonner`
- `shadcn-admin-main/src/components/ui/sonner.tsx` imports `@/context/theme-provider` → `src/context/theme-provider.tsx`
- `shadcn-admin-main/src/components/ui/switch.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/switch.tsx` imports `@radix-ui/react-switch`
- `shadcn-admin-main/src/components/ui/switch.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/table.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/table.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/tabs.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/tabs.tsx` imports `@radix-ui/react-tabs`
- `shadcn-admin-main/src/components/ui/tabs.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/textarea.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/textarea.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/components/ui/tooltip.tsx` imports `react`
- `shadcn-admin-main/src/components/ui/tooltip.tsx` imports `@radix-ui/react-tooltip`
- `shadcn-admin-main/src/components/ui/tooltip.tsx` imports `@/lib/utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/context/direction-provider.tsx` imports `react`
- `shadcn-admin-main/src/context/direction-provider.tsx` imports `@radix-ui/react-direction`
- `shadcn-admin-main/src/context/direction-provider.tsx` imports `@/lib/cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/context/font-provider.tsx` imports `react`
- `shadcn-admin-main/src/context/font-provider.tsx` imports `@/config/fonts` → `src/config/fonts.ts`
- `shadcn-admin-main/src/context/font-provider.tsx` imports `@/lib/cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/context/layout-provider.tsx` imports `react`
- `shadcn-admin-main/src/context/layout-provider.tsx` imports `@/lib/cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/context/search-provider.test.tsx` imports `vitest`
- `shadcn-admin-main/src/context/search-provider.test.tsx` imports `vitest-browser-react`
- `shadcn-admin-main/src/context/search-provider.test.tsx` imports `vitest/browser`
- `shadcn-admin-main/src/context/search-provider.test.tsx` imports `@/context/search-provider` → `src/context/search-provider.tsx`
- `shadcn-admin-main/src/context/search-provider.test.tsx` imports `@tanstack/react-router`
- `shadcn-admin-main/src/context/search-provider.tsx` imports `react`
- `shadcn-admin-main/src/context/search-provider.tsx` imports `@/components/command-menu` → `src/components/command-menu.tsx`
- `shadcn-admin-main/src/context/theme-provider.tsx` imports `react`
- `shadcn-admin-main/src/context/theme-provider.tsx` imports `@/lib/cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/hooks/use-dialog-state.tsx` imports `react`
- `shadcn-admin-main/src/hooks/use-mobile.tsx` imports `react`
- `shadcn-admin-main/src/hooks/use-table-url-state.test.ts` imports `vitest`
- `shadcn-admin-main/src/hooks/use-table-url-state.test.ts` imports `vitest-browser-react`
- `shadcn-admin-main/src/hooks/use-table-url-state.test.ts` imports `@/hooks/use-table-url-state` → `src/hooks/use-table-url-state.ts`
- `shadcn-admin-main/src/hooks/use-table-url-state.ts` imports `react`
- `shadcn-admin-main/src/hooks/use-table-url-state.ts` imports `@tanstack/react-table`
- `shadcn-admin-main/src/lib/cookies.test.ts` imports `@/test-utils/cookies` → `src/test-utils/cookies.ts`
- `shadcn-admin-main/src/lib/cookies.test.ts` imports `vitest`
- `shadcn-admin-main/src/lib/cookies.test.ts` imports `./cookies` → `src/lib/cookies.ts`
- `shadcn-admin-main/src/lib/handle-server-error.test.ts` imports `axios`
- `shadcn-admin-main/src/lib/handle-server-error.test.ts` imports `vitest`
- `shadcn-admin-main/src/lib/handle-server-error.test.ts` imports `./handle-server-error` → `src/lib/handle-server-error.ts`
- `shadcn-admin-main/src/lib/handle-server-error.ts` imports `axios`
- `shadcn-admin-main/src/lib/handle-server-error.ts` imports `sonner`
- `shadcn-admin-main/src/lib/show-submitted-data.tsx` imports `sonner`
- `shadcn-admin-main/src/lib/utils.test.ts` imports `vitest`
- `shadcn-admin-main/src/lib/utils.test.ts` imports `./utils` → `src/lib/utils.ts`
- `shadcn-admin-main/src/lib/utils.ts` imports `clsx`
- `shadcn-admin-main/src/lib/utils.ts` imports `tailwind-merge`

## 8. Notes

- This audit compares files at the paths listed above; it does not overwrite or normalize them.
- External package presence is checked across the four Kumo package manifests listed in the JSON report.
- The import resolver is intentionally lightweight; inspect unusual extension aliases and package exports before copying.
- `shadcn-admin-main/` is not deleted.
