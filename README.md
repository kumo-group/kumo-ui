# shadcn/ui monorepo template

This is a Vite monorepo template with shadcn/ui.

## Adding components

To add components to your app, run the following command at the root of your `web` app:

```bash
pnpm dlx shadcn@latest add button -c apps/web
```

This will place the ui components in the `packages/ui/src/components` directory.

## Using components

To use the components in your app, import them from the `ui` package.

```tsx
import { Button } from "@kumo-group/ui/components/button";
```

顺序	工作	完成标准
1	补齐 Sidebar 基础组件	packages/ui 可独立导入使用
2	补齐基础辅助组件	完成缺失组件筛选和迁移
3	完善 DataTable	核对 URL Hook 行为，形成完整通用组合
4	迁移 CommandMenu	搜索、快捷键、路由跳转正常
5	迁移 AppSidebar	折叠、移动端、导航、用户菜单正常
6	迁移 ConfigDrawer	主题、布局、方向配置正常
7	完善 Registry	四个复合组件能够通过 shadcn add 安装
8	接入 apps/web	使用 Kumo 组件和布局形成完整应用壳
9	页面和交互验收	对迁移范围内的页面、布局和交互逐项验收
