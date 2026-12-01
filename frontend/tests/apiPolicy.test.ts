import assert from 'node:assert/strict'
import test from 'node:test'
import { inspectApiSource } from '../../scripts/checks/api_frontend.mjs'

test('pages, hooks and API wrappers cannot bypass the typed HTTP client', () => {
  for (const path of ['features/order/pages/OrderPage.tsx', 'features/order/hooks/useOrders.ts',
    'features/order/api/orderApi.ts']) {
    const issues = inspectApiSource(path, 'export function load() { return fetch("/api/v1/order/list") }')
    assert.ok(issues.some((issue) => issue.message.startsWith('API020')))
  }
  const raw = inspectApiSource('features/order/api/orderApi.ts',
    'import { requestHttp } from "../../../infrastructure/http/client"; export function load() { return requestHttp("/api", {}, 100) }')
  assert.ok(raw.some((issue) => issue.message.startsWith('API020')))
})

test('feature API directory may use the contract client; page must not directly call it', () => {
  const source = 'import { callApi } from "../../../infrastructure/http/contractClient"; export function load() { return callApi("/health","get",{},decode) }'
  assert.deepEqual(inspectApiSource('features/order/api/orderApi.ts', source), [])
  assert.ok(inspectApiSource('features/order/pages/OrderPage.tsx', source).length)
})

test('technical BFF transport is an explicit exception, not a feature-wide bypass', () => {
  const source = 'import { requestHttp } from "../../../infrastructure/http/client"; export function load() { return requestHttp("/api/status", {}, 100) }'
  assert.deepEqual(inspectApiSource('features/system/api/readReadiness.ts', source), [])
  assert.ok(inspectApiSource('features/system/api/other.ts', source).length)
})
