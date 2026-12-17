
#!/usr/bin/env python3
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "1.txt"

COMPONENT = ROOT / "packages/ui/src/components/command-menu.tsx"
BUILD_CHECK = ROOT / "packages/ui/scripts/finish-build.mjs"
SEARCH_PROVIDER = ROOT / "apps/web/src/components/search-provider.tsx"
APP = ROOT / "apps/web/src/App.tsx"
OLD_COMPONENT = ROOT / "apps/web/src/components/command-menu.tsx"

SOURCE = '''import * as React from 'react'
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
  CommandShortcut,
} from './command'

export type CommandMenuItem = {
  id: string
  label: string
  value?: string
  keywords?: string[]
  disabled?: boolean
  icon?: React.ReactNode
  shortcut?: string
  onSelect: () => void
}

export type CommandMenuGroup = {
  id: string
  heading: string
  items: CommandMenuItem[]
}

export type CommandMenuProps = {
  open: boolean
  onOpenChange: (open: boolean) => void
  groups: CommandMenuGroup[]
  placeholder?: string
  emptyMessage?: string
  title?: string
  description?: string
}

function CommandMenu({
  open,
  onOpenChange,
  groups,
  placeholder = 'Type a command or search...',
  emptyMessage = 'No results found.',
  title = 'Command Palette',
  description = 'Search for a command to run...',
}: CommandMenuProps) {
  const handleSelect = React.useCallback(
    (item: CommandMenuItem) => {
      onOpenChange(false)
      item.onSelect()
    },
    [onOpenChange]
  )

  return (
    <CommandDialog
      modal
      open={open}
      onOpenChange={onOpenChange}
      title={title}
      description={description}
    >
      <CommandInput placeholder={placeholder} />
      <CommandList>
        <CommandEmpty>{emptyMessage}</CommandEmpty>
        {groups.map((group, index) => (
          <React.Fragment key={group.id}>
            {index > 0 && <CommandSeparator />}
            <CommandGroup heading={group.heading}>
              {group.items.map((item) => (
                <CommandItem
                  key={item.id}
                  value={item.value ?? item.label}
                  keywords={item.keywords}
                  disabled={item.disabled}
                  onSelect={() => handleSelect(item)}
                >
                  {item.icon}
                  <span>{item.label}</span>
                  {item.shortcut && (
                    <CommandShortcut>{item.shortcut}</CommandShortcut>
                  )}
                </CommandItem>
              ))}
            </CommandGroup>
          </React.Fragment>
        ))}
      </CommandList>
    </CommandDialog>
  )
}

export { CommandMenu }
'''

def fail(message, details=None):
    lines = ["FAIL: " + message]
    if details:
        lines.extend(details)
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(1)

def run(command):
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode:
        fail("命令失败: " + " ".join(command),
             result.stdout.splitlines()[-35:])
    return result.stdout

def replace_once(path, old, new):
    content = path.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        fail(f"{path.relative_to(ROOT)}: 预期匹配一次，实际 {count} 次")
    path.write_text(content.replace(old, new), encoding="utf-8")

def main():
    required = [BUILD_CHECK, SEARCH_PROVIDER, APP, OLD_COMPONENT]
    for path in required:
        if not path.is_file():
            fail(f"缺少预期文件: {path.relative_to(ROOT)}")

    if COMPONENT.exists():
        fail("目标组件已存在，请先检查现有文件，不覆盖")

    if OLD_COMPONENT.read_text(encoding="utf-8").count("function CommandMenu") != 1:
        fail("应用层 CommandMenu 源码与预期不符")

    COMPONENT.write_text(SOURCE, encoding="utf-8")

    replace_once(
        SEARCH_PROVIDER,
        '''import {
  CommandMenu,
  type CommandMenuGroup,
} from "@/components/command-menu"''',
        '''import {
  CommandMenu,
  type CommandMenuGroup,
} from "@kumo-group/ui/components/command-menu"'''
    )

    replace_once(
        APP,
        'import type { CommandMenuGroup } from "@/components/command-menu"',
        'import type { CommandMenuGroup } from "@kumo-group/ui/components/command-menu"'
    )

    OLD_COMPONENT.unlink()

    build = BUILD_CHECK.read_text(encoding="utf-8")

    required_marker = '  "dist/components/sonner.d.ts",'
    if build.count(required_marker) != 1:
        fail("无法唯一定位 finish-build requiredFiles")

    build = build.replace(
        required_marker,
        required_marker + '''
  "dist/components/command-menu.js",
  "dist/components/command-menu.d.ts",''',
        1
    )

    marker = '  "DataTableViewOptions",'
    if build.count(marker) != 1:
        fail("无法唯一定位 finish-build exports")

    build = build.replace(
        marker,
        marker + '\n  "CommandMenu",',
        1
    )
    build = build.replace(
        'DataTable exports validated (6)',
        'DataTable exports validated (7); CommandMenu output validated'
    )
    BUILD_CHECK.write_text(build, encoding="utf-8")

    lines = [
        "PASS: CommandMenu 已迁入 packages/ui",
        "PASS: apps/web SearchProvider 已切换到 UI 包",
        "PASS: apps/web 类型引用已切换到 UI 包",
        "PASS: 应用层重复组件已删除",
        "PASS: 构建产物检查已加入 CommandMenu",
    ]

    run(["pnpm", "--filter", "@kumo-group/ui", "build"])
    lines.append("PASS: @kumo-group/ui build")

    run(["pnpm", "--filter", "@kumo-group/demo", "build"])
    lines.append("PASS: apps/web build")

    lines.append("PASS: CommandMenu migration complete")
    LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
