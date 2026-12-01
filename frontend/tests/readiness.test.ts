import assert from 'node:assert/strict'
import test from 'node:test'
import { readReadiness } from '../src/features/system/api/readReadiness.ts'

test('readiness retains the request ID when the response cannot be decoded', async (context) => {
  context.mock.method(globalThis, 'fetch', async () => new Response('bad JSON', {
    status: 502, headers: { 'X-Request-ID': 'test-request' },
  }))
  const state = await readReadiness(new AbortController().signal, 4000)
  assert.deepEqual(state, {
    state: 'failed', requestId: 'test-request', message: '状态服务返回了无法识别的响应',
  })
})

test('readiness displays the service failure response', async (context) => {
  context.mock.method(globalThis, 'fetch', async () => Response.json({
    code: 100010, data: null, error: { type: 'SERVICE_UNAVAILABLE', fields: null }, message: '数据库未就绪',
  }, { status: 503, headers: { 'X-Request-ID': 'db-request' } }))
  const state = await readReadiness(new AbortController().signal, 4000)
  assert.deepEqual(state, { state: 'failed', requestId: 'db-request', message: '数据库未就绪' })
})
