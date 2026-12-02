import assert from 'node:assert/strict'
import test from 'node:test'
import { ApiError, ApiTransportError, parseEnvelope } from '../src/infrastructure/http/apiErrors.ts'
import { serializeQuery } from '../src/infrastructure/http/query.ts'
import { callApi, requestContract } from '../src/infrastructure/http/contractClient.ts'
import type { ApiData } from '../src/infrastructure/http/contractTypes'

function statusData(value: unknown): ApiData<'/ready', 'get'> {
  if (typeof value !== 'object' || value === null || !('status' in value)) throw new Error('invalid status')
  if (value.status === 'healthy' || value.status === 'ready') return { status: value.status }
  throw new Error('invalid status')
}

test('query arrays are repeated and null is omitted', () => {
  assert.equal(serializeQuery({ ids: ['1','2'], active: false, count: 0, empty: '', omitted: null }).toString(),
    'ids=1&ids=2&active=false&count=0&empty=')
})

test('standard success unwraps and validates data', async (context) => {
  const fetcher = context.mock.method(globalThis, 'fetch', async () => Response.json({
    code: 0, data: { status: 'ready' }, error: null, message: '成功',
  }, { headers: { 'x-request-id': 'request-1' } }))
  const result = await callApi('/ready', 'get', { baseUrl: 'http://localhost:8000', timeoutMs: 1000 }, statusData)
  assert.deepEqual(result, { status: 'ready' })
  assert.equal(fetcher.mock.calls.length, 1)
})

test('HTTP error carries code, status, detail and request id', async () => {
  const response = Response.json({ code: 100010, data: null, error: { type: 'SERVICE_UNAVAILABLE', fields: null },
    message: '数据库未就绪' }, { status: 503, headers: { 'x-request-id': 'request-2' } })
  await assert.rejects(parseEnvelope(response), function check(error: unknown): boolean {
    return error instanceof ApiError && error.httpStatus === 503 && error.code === 100010 &&
      error.requestId === 'request-2' && error.detail.type === 'SERVICE_UNAVAILABLE'
  })
})

test('status/code mismatch and non JSON gateway are distinct', async () => {
  await assert.rejects(parseEnvelope(Response.json({ code: 100009, data: null,
    error: { type: 'INTERNAL_ERROR', fields: null }, message: '失败' })), function check(error: unknown): boolean {
    return error instanceof ApiTransportError && error.kind === 'contract'
  })
  await assert.rejects(parseEnvelope(new Response('upstream broken', { status: 502 })), function check(error: unknown): boolean {
    return error instanceof ApiTransportError && error.kind === 'http'
  })
})

test('cancelled contract request reports cancellation', async (context) => {
  context.mock.method(globalThis, 'fetch', async (_url: string | URL, options: RequestInit) => {
    if (options.signal?.aborted) throw options.signal.reason
    throw new Error('fixture expects an aborted signal')
  })
  const controller = new AbortController()
  controller.abort()
  await assert.rejects(requestContract('/health', 'get', {
    baseUrl: 'http://localhost:8000', timeoutMs: 1000, signal: controller.signal,
  }), function check(error: unknown): boolean {
    return error instanceof ApiTransportError && error.kind === 'cancelled'
  })
})


test('stream response verifies media before consumption', async () => {
  const { verifyStreamResponse } = await import('../src/infrastructure/http/streaming.ts')
  const response = new Response('event: done\ndata: {}\n\n', {
    headers: { 'content-type': 'text/event-stream', 'cache-control': 'no-cache', 'x-request-id': 'stream' },
  })
  const checked = await verifyStreamResponse(response, 'text/event-stream')
  assert.equal(await checked.text(), 'event: done\ndata: {}\n\n')
  await assert.rejects(verifyStreamResponse(new Response('not a file', {
    headers: { 'content-type': 'text/plain' },
  }), 'application/octet-stream'), function check(error: unknown): boolean {
    return error instanceof ApiTransportError && error.kind === 'contract'
  })
})

test('multipart serialization preserves fields, arrays and file data', async () => {
  const { serializeMultipart } = await import('../src/infrastructure/http/multipart.ts')
  const body = serializeMultipart({ file: new File(['hello'], 'example.txt'), labels: ['a','b'], count: 0, omitted: null })
  assert.equal(body.get('count'), '0')
  assert.deepEqual(body.getAll('labels'), ['a', 'b'])
  const file = body.get('file')
  assert.ok(file instanceof File)
  assert.equal(file.name, 'example.txt')
  assert.equal(await file.text(), 'hello')
  assert.equal(body.has('omitted'), false)
})

test('redirect is not accepted as a standard API failure', async () => {
  await assert.rejects(parseEnvelope(Response.json({
    code: 100009, data: null, error: { type: 'INTERNAL_ERROR', fields: null }, message: 'failure',
  }, { status: 302 })), function check(error: unknown): boolean {
    return error instanceof ApiTransportError && error.kind === 'contract'
  })
})
