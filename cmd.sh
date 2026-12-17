
#!/usr/bin/env bash


echo "===== package dependency ====="
node -e "const p=require('./packages/ui/package.json'); console.log(p.dependencies['@tanstack/react-table'])"

echo
echo "===== installed version ====="
pnpm --filter @kumo/ui list @tanstack/react-table

echo
echo "===== existing hook imports ====="
grep -n -E 'Table|Column|@tanstack/react-table' packages/ui/src/hooks/use-table-url-state.ts

echo
echo "===== all package TanStack usages ====="
grep -R -n -E 'Table<|Column<|getCanSort|getIsSorted|getFacetedUniqueValues' packages/ui/src

echo
echo "===== upstream TanStack version ====="
grep -n -A3 -B3 '"@tanstack/react-table"' shadcn-admin-main/package.json