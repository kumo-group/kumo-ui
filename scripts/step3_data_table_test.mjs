import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(
  new URL('../packages/ui/package.json', import.meta.url)
)
const { createElement } = require('react')
const { renderToStaticMarkup } = require('react-dom/server')

const { useTableUrlState } = await import(
  '../packages/ui/dist/hooks/use-table-url-state.js'
)

function renderHook(params) {
  let result

  function Probe() {
    result = useTableUrlState(params)
    return null
  }

  renderToStaticMarkup(createElement(Probe))
  return result
}

function applyNavigation(navigation, previous) {
  assert.ok(navigation)
  assert.equal(typeof navigation.search, 'function')
  return navigation.search(previous)
}

// 1. URL pagination parsing and defaults.
{
  const result = renderHook({
    search: { page: 3, pageSize: 20 },
    navigate() {},
  })

  assert.deepEqual(result.pagination, {
    pageIndex: 2,
    pageSize: 20,
  })
}

// 2. Invalid URL pagination values fall back to defaults.
{
  const result = renderHook({
    search: { page: -1, pageSize: 0 },
    navigate() {},
  })

  assert.deepEqual(result.pagination, {
    pageIndex: 0,
    pageSize: 10,
  })
}

// 3. Global filter reads URL state and writes trimmed values.
{
  let navigation

  const result = renderHook({
    search: { page: 4, filter: 'steel' },
    navigate(value) {
      navigation = value
    },
  })

  assert.equal(result.globalFilter, 'steel')

  result.onGlobalFilterChange('  kumo  ')

  const next = applyNavigation(navigation, {
    page: 4,
    filter: 'steel',
  })

  assert.equal(next.page, undefined)
  assert.equal(next.filter, 'kumo')
}

// 4. Pagination updates URL and removes default values.
{
  let navigation

  const result = renderHook({
    search: { page: 2, pageSize: 20 },
    navigate(value) {
      navigation = value
    },
  })

  result.onPaginationChange({
    pageIndex: 0,
    pageSize: 10,
  })

  const next = applyNavigation(navigation, {
    page: 2,
    pageSize: 20,
  })

  assert.equal(next.page, undefined)
  assert.equal(next.pageSize, undefined)
}

// 5. Column filters deserialize URL values.
{
  const result = renderHook({
    search: {
      status: ['active', 'pending'],
      username: 'alice',
    },
    navigate() {},
    columnFilters: [
      {
        columnId: 'status',
        searchKey: 'status',
        type: 'array',
      },
      {
        columnId: 'username',
        searchKey: 'username',
        type: 'string',
      },
    ],
  })

  assert.deepEqual(result.columnFilters, [
    { id: 'status', value: ['active', 'pending'] },
    { id: 'username', value: 'alice' },
  ])
}

// 6. Column filter updates serialize values and reset pagination.
{
  let navigation

  const result = renderHook({
    search: {
      page: 5,
      status: ['active'],
      username: 'alice',
    },
    navigate(value) {
      navigation = value
    },
    columnFilters: [
      {
        columnId: 'status',
        searchKey: 'status',
        type: 'array',
      },
      {
        columnId: 'username',
        searchKey: 'username',
        type: 'string',
      },
    ],
  })

  result.onColumnFiltersChange([
    { id: 'status', value: ['pending'] },
    { id: 'username', value: 'bob' },
  ])

  const next = applyNavigation(navigation, {
    page: 5,
    status: ['active'],
    username: 'alice',
  })

  assert.equal(next.page, undefined)
  assert.deepEqual(next.status, ['pending'])
  assert.equal(next.username, 'bob')
}

// 7. Out-of-range pages use replace navigation.
{
  let navigation

  const result = renderHook({
    search: { page: 8 },
    navigate(value) {
      navigation = value
    },
  })

  result.ensurePageInRange(3)

  assert.equal(navigation.replace, true)

  const next = applyNavigation(navigation, { page: 8 })
  assert.equal(next.page, undefined)
}

// 8. Explicit last-page correction.
{
  let navigation

  const result = renderHook({
    search: { page: 8 },
    navigate(value) {
      navigation = value
    },
  })

  result.ensurePageInRange(3, { resetTo: 'last' })

  const next = applyNavigation(navigation, { page: 8 })
  assert.equal(next.page, 3)
}

// 9. Simulate browser back/forward by rendering with another URL state.
{
  const first = renderHook({
    search: { page: 2, pageSize: 20, filter: 'first' },
    navigate() {},
  })

  const restored = renderHook({
    search: { page: 1, pageSize: 10, filter: 'restored' },
    navigate() {},
  })

  assert.equal(first.globalFilter, 'first')
  assert.equal(restored.globalFilter, 'restored')
  assert.equal(restored.pagination.pageIndex, 0)
  assert.equal(restored.pagination.pageSize, 10)
}

console.log('URL Hook tests passed (9 groups).')
