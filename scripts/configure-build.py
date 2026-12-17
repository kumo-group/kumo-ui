
#!/usr/bin/env python3
"""Configure publishable builds for @kumo/theme and @kumo/ui."""

from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return (ROOT / path).read_text()


def write(path, content):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content.rstrip() + "\n")
    print(f"updated: {path}")


def read_json(path):
    return json.loads(read(path))


def write_json(path, data):
    write(path, json.dumps(data, ensure_ascii=False, indent=2))


def remove_ui_path_mapping(data):
    compiler_options = data.get("compilerOptions", {})
    paths = compiler_options.get("paths", {})
    paths.pop("@kumo/ui/*", None)
    if paths:
        compiler_options["paths"] = paths
    else:
        compiler_options.pop("paths", None)
    return data


def main():
    if not (ROOT / "pnpm-workspace.yaml").exists():
        sys.exit("错误：当前目录不是 kumo-ui 仓库根目录")

    # ---------------------------------------------------------
    # @kumo/theme
    # ---------------------------------------------------------
    theme = read_json("packages/theme/package.json")
    theme.pop("private", None)
    theme["files"] = ["dist"]
    theme["scripts"] = {
        **theme.get("scripts", {}),
        "build": "node ./scripts/build.mjs",
    }
    theme["exports"] = {
        "./index.css": "./dist/index.css",
        "./tokens.css": "./dist/tokens.css",
        "./theme.css": "./dist/theme.css",
    }
    write_json("packages/theme/package.json", theme)

    write(
        "packages/theme/scripts/build.mjs",
        """
import { cp, mkdir, rm } from "node:fs/promises";

await rm("dist", { recursive: true, force: true });
await mkdir("dist", { recursive: true });

for (const file of ["index.css", "tokens.css", "theme.css"]) {
  await cp(`src/${file}`, `dist/${file}`);
}

console.log("@kumo/theme: CSS files copied to dist/");
""",
    )

    # ---------------------------------------------------------
    # @kumo/ui package
    # ---------------------------------------------------------
    ui = read_json("packages/ui/package.json")
    ui.pop("private", None)
    ui["files"] = ["dist"]

    dependencies = ui.get("dependencies", {})
    peer_dependencies = ui.setdefault("peerDependencies", {})

    for name in ("react", "react-dom"):
        if name in dependencies:
            peer_dependencies[name] = dependencies.pop(name)

    ui["dependencies"] = dependencies

    ui.setdefault("devDependencies", {})
    ui["devDependencies"].setdefault("vite", "^8")
    ui["devDependencies"].setdefault("@vitejs/plugin-react", "^6")
    ui["devDependencies"].setdefault("@types/react", "^19")
    ui["devDependencies"].setdefault("@types/react-dom", "^19")

    ui["scripts"] = {
        **ui.get("scripts", {}),
        "build": "vite build && vite build --config vite.styles.config.ts && tsc -p tsconfig.build.json && node ./scripts/finish-build.mjs",
        "typecheck": "tsc --noEmit",
    }

    ui["exports"] = {
        "./globals.css": "./dist/globals.css",
        "./lib/*": {
            "types": "./dist/lib/*.d.ts",
            "import": "./dist/lib/*.js",
        },
        "./hooks/*": {
            "types": "./dist/hooks/*.d.ts",
            "import": "./dist/hooks/*.js",
        },
        "./components/data-table": {
            "types": "./dist/components/data-table/index.d.ts",
            "import": "./dist/components/data-table/index.js",
        },
        "./components/data-table/*": {
            "types": "./dist/components/data-table/*.d.ts",
            "import": "./dist/components/data-table/*.js",
        },
        "./components/*": {
            "types": "./dist/components/*.d.ts",
            "import": "./dist/components/*.js",
        },
    }

    write_json("packages/ui/package.json", ui)

    # ---------------------------------------------------------
    # UI Tailwind CSS
    #
    # No preflight here. The consuming application owns preflight.
    # UI CSS owns its theme and UI component utilities.
    # ---------------------------------------------------------
    css_path = "packages/ui/src/styles/globals.css"
    css = read(css_path)

    css = css.replace(
        '@import "tailwindcss";',
        '@import "tailwindcss/theme" layer(theme);\n'
        '@import "tailwindcss/utilities" layer(utilities);',
        1,
    )

    # The old paths were resolved relative to src/styles.
    # Keep only the UI source scan in the published package.
    css = re.sub(
        r'^\s*@source\s+"../../../apps/[^"]+";\s*$',
        "",
        css,
        flags=re.MULTILINE,
    )
    css = re.sub(
        r'^\s*@source\s+"../../../components/[^"]+";\s*$',
        "",
        css,
        flags=re.MULTILINE,
    )
    css = re.sub(
        r'^\s*@source\s+"\.\./\*\*/\*\.\{ts,tsx\}";\s*$',
        "",
        css,
        flags=re.MULTILINE,
    )
    css = css.rstrip() + '\n\n@source "../**/*.{ts,tsx}";\n'
    write(css_path, css)

    # ---------------------------------------------------------
    # Vite library build
    # ---------------------------------------------------------
    write(
        "packages/ui/vite.config.ts",
        r"""
import { resolve } from "node:path";
import { globSync } from "node:fs";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const root = resolve(import.meta.dirname, "src");

const entries = Object.fromEntries(
  globSync("**/*.{ts,tsx}", { cwd: root })
    .filter((file) => !file.endsWith(".d.ts"))
    .map((file) => [
      file.replace(/\.(tsx?|jsx?)$/, ""),
      resolve(root, file),
    ]),
);

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    emptyOutDir: true,
    lib: {
      entry: entries,
      formats: ["es"],
      fileName: (_format, entryName) => `${entryName}.js`,
    },
    rollupOptions: {
      external: (id) =>
        !id.startsWith(".") &&
        !id.startsWith("/") &&
        !id.startsWith("\0"),
      output: {
        preserveModules: true,
        preserveModulesRoot: "src",
      },
    },
  },
});
""",
    )

    # ---------------------------------------------------------
    # CSS build entry
    # ---------------------------------------------------------
    write(
        "packages/ui/src/styles/build.ts",
        'import "./globals.css";\n',
    )

    write(
        "packages/ui/vite.styles.config.ts",
        """
import { resolve } from "node:path";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss()],
  build: {
    outDir: "dist",
    emptyOutDir: false,
    lib: {
      entry: resolve(import.meta.dirname, "src/styles/build.ts"),
      formats: ["es"],
      fileName: "styles",
      cssFileName: "globals",
    },
    rollupOptions: {
      external: [],
    },
  },
});
""",
    )

    # ---------------------------------------------------------
    # Declaration build
    # ---------------------------------------------------------
    write_json(
        "packages/ui/tsconfig.build.json",
        {
            "extends": "./tsconfig.json",
            "compilerOptions": {
                "noEmit": False,
                "declaration": True,
                "emitDeclarationOnly": True,
                "declarationMap": False,
                "outDir": "./dist",
                "rootDir": "./src",
                "paths": {},
            },
            "include": ["src/**/*.ts", "src/**/*.tsx"],
            "exclude": ["node_modules", "dist"],
        },
    )

    # ---------------------------------------------------------
    # Build cleanup / validation
    # ---------------------------------------------------------
    write(
        "packages/ui/scripts/finish-build.mjs",
        """
import { rm, access } from "node:fs/promises";

await rm("dist/styles.js", { force: true });
await rm("dist/styles.js.map", { force: true });

for (const file of [
  "dist/globals.css",
  "dist/components/button.js",
  "dist/components/button.d.ts",
  "dist/components/data-table/index.js",
  "dist/components/data-table/index.d.ts",
]) {
  try {
    await access(file);
  } catch {
    throw new Error(`Missing build output: ${file}`);
  }
}

console.log("@kumo/ui: build output validated");
""",
    )

    # ---------------------------------------------------------
    # Application CSS entry
    # ---------------------------------------------------------
    app_css = """
@import "tailwindcss";
@import "@kumo/ui/globals.css";

@source "./**/*.{ts,tsx}";
"""
    write("apps/web/src/styles.css", app_css)

    # main.tsx: replace old CSS import
    main_path = ROOT / "apps/web/src/main.tsx"
    main = main_path.read_text()

    old_import = re.compile(
        r'^\s*import\s+["\']@kumo/ui/globals\.css["\'];?\s*$',
        re.MULTILINE,
    )

    if old_import.search(main):
        main = old_import.sub('import "./styles.css";', main)
    elif 'import "./styles.css";' not in main:
        main = 'import "./styles.css";\n' + main

    write("apps/web/src/main.tsx", main)

    # ---------------------------------------------------------
    # Remove source aliases from application tsconfigs
    # ---------------------------------------------------------
    for config_path in (
        "apps/web/tsconfig.json",
        "apps/web/tsconfig.app.json",
    ):
        content = read(config_path)
        content = re.sub(
            r'(?m)^[ \\t]*"@kumo/ui/\\*"\\s*:\\s*\\[[^\\]]*\\],?\\s*\\n',
            "",
            content,
        )
        write(config_path, content)

    # UI's own tsconfig should also resolve package exports normally.
    ui_tsconfig = read_json("packages/ui/tsconfig.json")
    ui_tsconfig.get("compilerOptions", {}).pop("paths", None)
    write_json("packages/ui/tsconfig.json", ui_tsconfig)

    # ---------------------------------------------------------
    # Ensure theme build runs before UI build.
    # Turbo already has dependsOn: ["^build"].
    # ---------------------------------------------------------
    print()
    print("配置改造完成。")
    print("下一步执行：")
    print("  pnpm install")
    print("  pnpm --filter @kumo/ui build")
    print("  pnpm --filter @kumo/demo build")


if __name__ == "__main__":
    main()
