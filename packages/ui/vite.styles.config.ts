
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
