建议把当前阶段的收尾工作定为一个独立 Milestone：

# **Milestone：Kumo UI 第一阶段收尾**

目标：完成现有组件迁移、公共 API、包构建与独立消费验证。**不引入新功能，不开始 Fumadocs，不提前做组件融合。**

## **一、组件迁移收尾**

迁移代码已落盘

- 基础组件迁移：Button、Input、Label、Textarea 等。
- Table 基础组件迁移。
- DataTable 辅助组件迁移：
    - `bulk-actions`
    - `column-header`
    - `faceted-filter`
    - `pagination`
    - `toolbar`
    - `view-options`
- DataTable 公共导出调整。
- TasksTable、UsersTable 业务表格迁移。
- shadcn-admin 对应导出调整。

这里特别说明：以上是代码迁移状态，不代表消费者构建已经全部验收。

## **二、构建与测试验收**

- `@kumo-group/ui` TypeScript 检查。
- `@kumo-group/ui` Build。
- URL Hook 9 组测试。
- 检查 shadcn-admin 的 DataTable 消费链路。
- 验证 `@kumo-group/ui/components/data-table` 能被消费者正确解析。
- 解决并验证消费者侧的类型问题，包括回调参数隐式 `any`。
- 对迁移后的业务表格进行实际页面验证。

## **三、Theme 与 Registry**

- `@kumo-group/theme` 包结构及发布。
- `@kumo-group/ui` 包结构及发布。
- UI、Theme 首批 npm 包发布。
- Registry 首批七项生成。
- Registry 依赖和 exports 检查。
- Tarball 内容检查。
- 独立消费者安装及类型验证。
- 最终核对 UI、Theme、Registry 三者的版本和依赖关系。
- 确认 Registry 不依赖运行时 `@kumo/ui`，保持独立源码。

## **四、Monorepo 与工程收尾**

- 核对 workspace 包之间的依赖关系。
- 核对各包 `package.json` 的 exports、types、files。
- 核对构建产物是否包含必要文件。
- 检查是否存在迁移遗留的旧包名、旧导入路径。
- 确认根目录构建、类型检查、Lint 命令可用。

## **五、Milestone 归档**

- 汇总实际迁移的组件清单。
- 汇总各包当前版本。
- 记录已通过的测试和构建结果。
- 记录未解决问题，不把未验证事项标记为完成。
- 整理本阶段变更记录，形成 Milestone 完成记录。

## **最终边界**

| 工作               | 本 Milestone |
| ---------------- | ----------- |
| 现有 UI 组件迁移       | 收尾          |
| DataTable        | 完成消费者验收     |
| Theme            | 核对          |
| Registry         | 核对          |
| npm 包            | 核对          |
| Fumadocs 整体迁移    | 不做          |
| Radix/Base UI 融合 | 不做          |
| Kumo Docs 自有组件重构 | 不做          |
| 新增业务组件           | 不做          |

**我建议把真正需要执行的工作压缩为三件事：**

1. 完成 DataTable 消费者验收。
2. 完成 UI、Theme、Registry 的最终一致性检查。
3. 执行完整工程验证并归档。

其余已经通过的工作不再重复做。

这就是当前阶段的收尾范围。Fumadocs 单独作为下一个 Milestone，按照我们刚才确定的 V1 整体迁入原则执行。