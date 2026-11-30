import assert from 'node:assert/strict'
import test from 'node:test'
import { loadServerSettings } from '../src/infrastructure/config/settings.server.ts'
import { captureBody, redactUrl } from '../src/infrastructure/logging/parameters.server.ts'

const logging = loadServerSettings({ env: { BACKEND_URL: 'http://localhost:8000', TELEMETRY_ENABLED: 'false' } }).logging

test('redacts sensitive query values while retaining duplicate ordinary parameters', () => {
  const result = redactUrl(new URL('http://example.invalid/?page=1&token=secret&page=2'), logging)
  assert.deepEqual({ ...result.params }, { page: ['1', '2'], token: ['[REDACTED]'] })
  assert.equal(result.url, '/?page=1&token=%5BREDACTED%5D&page=2')
})

test('captures body without changing the bytes delivered to the application', async () => {
  const body = { name: 'order', details: { password: 'secret' }, tags: ['one'] }
  const input = new Request('http://example.invalid/api/v1/order', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  })
  const captured = captureBody(input, {}, logging)
  assert.deepEqual(await captured.request.json(), body)
  const logged = JSON.parse(JSON.stringify(captured.parameters()))
  assert.deepEqual(logged, { name: 'order', details: { password: '[REDACTED]' }, tags: ['one'] })
})

test('oversized JSON does not enter the log or prevent delivery', async () => {
  const body = JSON.stringify({ note: 'x'.repeat(70000) })
  const input = new Request('http://example.invalid/api/v1/order', {
    method: 'PUT', headers: { 'content-type': 'application/json' }, body,
  })
  const captured = captureBody(input, {}, logging)
  assert.equal(await captured.request.text(), body)
  assert.deepEqual(captured.parameters(), { _body: '[OMITTED: size limit]' })
})

test('telemetry payload is not duplicated into application request logs', async () => {
  const request = new Request('http://example.invalid/faro', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: '{"trace":"payload"}',
  })
  const capture = captureBody(request, {}, logging)
  assert.deepEqual(await capture.request.json(), { trace: 'payload' })
  assert.deepEqual(capture.parameters(), { _body: '[OMITTED: telemetry]' })
})
