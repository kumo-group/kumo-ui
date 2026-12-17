set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

PACK_DIR="$(mktemp -d)"
trap 'rm -rf "$PACK_DIR"' EXIT

echo "=== 1. Pack npm package ==="
pnpm --filter @kumo-group/ui pack --pack-destination "$PACK_DIR"

TARBALL="$(find "$PACK_DIR" -maxdepth 1 -name '*.tgz' -print -quit)"
test -n "$TARBALL"

echo
echo "=== 2. Extract package ==="
mkdir "$PACK_DIR/extracted"
tar -xzf "$TARBALL" -C "$PACK_DIR/extracted"

PKG="$PACK_DIR/extracted/package"

echo
echo "=== 3. Verify package metadata ==="
node - "$PKG/package.json" <<'NODE'
const fs = require("fs");
const pkg = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

console.log("name:", pkg.name);
console.log("version:", pkg.version);
console.log("files:", pkg.files ?? "(no files whitelist)");

for (const section of ["dependencies", "peerDependencies"]) {
  console.log(`\n[${section}]`);
  for (const [name, version] of Object.entries(pkg[section] ?? {})) {
    console.log(`${name}: ${version}`);
  }
}

console.log("\nSuspicious dependencies:");
for (const name of ["cn", "@kumo-group/theme"]) {
  if (pkg.dependencies?.[name]) {
    console.log(`${name}: ${pkg.dependencies[name]}`);
  }
}
NODE

echo
echo "=== 4. Verify packed files ==="
for file in \
  dist/components/command.js \
  dist/components/data-table/index.js \
  dist/hooks/use-table-url-state.js \
  dist/components/sidebar.js \
  dist/lib/utils.js \
  dist/globals.css
do
  if test -f "$PKG/$file"; then
    echo "OK $file"
  else
    echo "MISSING $file"
    exit 1
  fi
done

echo
echo "=== 5. Package contents ==="
tar -tzf "$TARBALL" | head -80

echo
echo "=== Package verification passed ==="
