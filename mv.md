这次迁移按一个原则执行：**以&#x20;**`shadcn-admin-main`**&#x20;为上游实现，Kumo 负责组织、封装和分发，不重新发明已有组件。**

迁移分成两条线：

- `packages/ui`：workspace 内部开发和复用的组件实现。
- `registry`：面向外部项目分发的独立源码，不能依赖 `@kumo/ui`。

两条线共用同一套组件设计，但不能简单地把内部包的文件原样复制到 Registry。之前 Registry 的构建和安装验证已经完成，不重新做一遍。&#x20;

## **一、迁移范围**

先把上游内容分成四类，避免把整个后台模板搬进 Kumo。

| 类型         | 上游目录                           | 处理方式        |
| ---------- | ------------------------------ | ----------- |
| Theme / 样式 | `src/styles/`                  | 尽量原样复用      |
| 基础 UI      | `src/components/ui/`           | 优先原样迁移      |
| 复合组件       | `src/components/data-table/` 等 | 迁移实现，解耦业务依赖 |
| 后台业务页面     | `src/features/` 等              | 不迁移         |

不迁移 Dashboard、Users、Tasks 等业务页面，也不迁移它们的业务数据和路由。

## **二、分阶段实施**

1. **阶段 0：迁移前核对**
    - 对照 Kumo 当前目录和上游目录。
    - 检查 `package.json`、`tsconfig`、Tailwind 配置、组件别名。
    - 扫描上游组件的 import，建立依赖清单。
    - 对已有 Button、globals.css 等文件做差异比较。

   产出：迁移清单和依赖关系，不改动现有实现。
2. **阶段 1：Theme 和全局样式**

   主要来源：
    - `src/styles/theme.css`
    - `src/styles/index.css`

   目标：
    - `packages/theme/src/theme.css`
    - `packages/ui/src/styles/globals.css`

   以 shadcn-admin 的 OKLCH 色彩变量、暗色主题、Sidebar tokens、基础样式为视觉基准。

   不额外设计 Kumo 自己的主题引擎，也不提前扩展主题配置体系。

   验收：Demo 的亮色、暗色主题正常，基础视觉与上游保持一致。
3. **阶段 2：基础 UI 组件**

   来源：`src/components/ui/`

   第一批包括：
    - Button、Input、Textarea、Label
    - Card、Badge、Alert、Skeleton
    - Dialog、AlertDialog、Sheet、Popover
    - DropdownMenu、Select、Checkbox、RadioGroup、Switch
    - Tabs、Tooltip、Separator、ScrollArea
    - Avatar、Calendar、Table、Sidebar 等

   迁移时保留上游组件的 API、样式和交互实现。已有组件先比较，不盲目覆盖。

   验收：组件能从 `@kumo/ui` 使用，Demo 能完成构建和类型检查。
4. **阶段 3：基础 Provider 和独立组件**

   来源：
    - `src/context/theme-provider.tsx`
    - `src/components/theme-switch.tsx`
    - `src/components/password-input.tsx`
    - `src/components/confirm-dialog.tsx`
    - `src/components/date-picker.tsx`
    - `src/components/select-dropdown.tsx`
    - `src/components/long-text.tsx`

   Provider 先迁移，再迁移依赖它们的组件。保留成熟实现，不为了统一形式重写。
5. **阶段 4：DataTable**

   来源：`src/components/data-table/`

   迁移：
    - `bulk-actions.tsx`
    - `column-header.tsx`
    - `faceted-filter.tsx`
    - `pagination.tsx`
    - `toolbar.tsx`
    - `view-options.tsx`
    - `index.ts`

   这是第一个重点复合组件。依赖 TanStack Table，迁移前核对依赖版本和 Kumo 当前包配置。

   验收：排序、筛选、分页、列显示、批量操作均可工作。
6. **阶段 5：CommandMenu**

   来源：
    - `src/components/command-menu.tsx`
    - `src/context/search-provider.tsx`

   保留快捷键、搜索面板和交互实现；路由跳转、菜单数据由使用方提供，不绑定 shadcn-admin 的业务路由。
7. **阶段 6：AppSidebar 和 ConfigDrawer**

   AppSidebar：
    - `app-sidebar.tsx`
    - `nav-group.tsx`
    - `nav-user.tsx`
    - `team-switcher.tsx`
    - `types.ts`

   ConfigDrawer：
    - `config-drawer.tsx`
    - `layout-provider.tsx`

   侧栏导航数据改为外部传入。保留原有布局和交互，不搬上游业务菜单、用户信息和品牌资源。

   ConfigDrawer 暂不引入 RTL 方向 Provider，避免扩大迁移范围。
8. **阶段 7：Registry 同步**

   将已经验证的组件实现转换为消费者可安装的源码。
    - 内部包使用 `@kumo/ui` 的 workspace 组织方式。
    - Registry 使用消费者项目的 `@/lib/utils`、`@/components/ui/*` 等路径。
    - 每个组件声明自己的依赖。
    - 不能让安装后的组件继续引用 Kumo workspace 包。

   按批次生成 Registry 项目，不一次性搬入全部组件。
9. **阶段 8：完整验收和清理**
    - Workspace 全量构建。
    - TypeScript 类型检查。
    - Demo 实际交互验证。
    - Registry 构建。
    - 从 Registry 安装组件到独立测试项目。
    - 检查是否还有对上游目录的运行时引用。

   全部通过后，才删除 `shadcn-admin-main/`。

## **三、目录组织目标**

迁移完成后，内部包大致按下面的方式组织：

```
packages/
├── theme/
│   └── src/
│       └── theme.css
│
└── ui/
    └── src/
        ├── components/
        │   ├── ui/
        │   ├── data-table/
        │   ├── app-sidebar/
        │   ├── command-menu/
        │   ├── config-drawer/
        │   └── ...
        ├── providers/
        ├── hooks/
        ├── lib/
        └── styles/
            └── globals.css

registry/
├── components/
├── hooks/
├── lib/
└── registry.json
```

这里的 `components/ui/` 是基础组件集合，`data-table/`、`app-sidebar/` 等是建立在基础组件上的复合组件。不会为了每个文件都建立一个目录。

## **四、迁移规则**

有几条规则贯穿所有阶段：

1. **上游优先**：能直接复用的实现不重写。
2. **先依赖、后组件**：不允许迁移一个组件，却把它依赖的 hook、provider 或基础组件漏掉。
3. **不覆盖现有实现**：有差异先比较，确认后再替换。
4. **不混入业务逻辑**：路由、菜单数据、用户数据由使用方提供。
5. **每阶段独立验收**：不把多个阶段的错误堆到最后解决。
6. **内部包和 Registry 分开维护**：不能为了方便让外部安装代码依赖内部 workspace。

## **五、实际执行顺序**

我建议按下面的顺序逐批提交：

| 批次 | 内容                  | 优先级 |
| -- | ------------------- | --- |
| 1  | Theme / globals.css | 最高  |
| 2  | 基础 UI               | 最高  |
| 3  | Provider / 独立组件     | 高   |
| 4  | DataTable           | 高   |
| 5  | CommandMenu         | 中   |
| 6  | AppSidebar          | 中   |
| 7  | ConfigDrawer        | 中   |
| 8  | Registry 全量同步       | 最后  |

**现在先执行阶段 0。** 我们先核对当前 Kumo 和 `shadcn-admin-main` 的实际文件、依赖和 import，再生成第一批迁移脚本。不要现在就复制整个 `src/components`，也不要动 Registry 的已完成部分。

上次上传的构建记录显示 Demo 已经成功完成生产构建，这个现有基线要保留，后续每一批迁移都以它作为回归检查。

粘贴的 Markdown (1)(20261216-231951).md



`shadcn-admin-main/` 暂时不动，等阶段 8 验收后再删除。