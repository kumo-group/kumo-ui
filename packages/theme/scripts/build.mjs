
import { cp, mkdir, rm } from "node:fs/promises";

await rm("dist", { recursive: true, force: true });
await mkdir("dist", { recursive: true });

for (const file of ["index.css", "tokens.css", "theme.css"]) {
  await cp(`src/${file}`, `dist/${file}`);
}

console.log("@kumo-group/theme: CSS files copied to dist/");
