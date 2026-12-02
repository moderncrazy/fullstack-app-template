import assert from 'node:assert/strict'
import test from 'node:test'
import { loadServerSettings } from '../src/infrastructure/config/settings.server.ts'
import { captureBody, redact, redactUrl } from '../src/infrastructure/logging/parameters.server.ts'

const logging = loadServerSettings({ env: { BACKEND_URL: 'http://localhost:8000', TELEMETRY_ENABLED: 'false' } }).logging

test('redacts sensitive query values while retaining duplicate ordinary parameters', () => {
  const result = redactUrl(new URL('http://example.invalid/?page=1&token=secret&page=2'), logging)
  assert.deepEqual({ ...result.params }, { page: ['1', '2'], token: ['***'] })
  assert.equal(result.url, '/?page=1&token=***&page=2')
})

test('captures body without changing the bytes delivered to the application', async () => {
  const body = { name: 'order', details: { password: 'secret' }, tags: ['one'] }
  const input = new Request('http://example.invalid/api/v1/order', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
  })
  const captured = captureBody(input, {}, logging)
  assert.deepEqual(await captured.request.json(), body)
  const logged = JSON.parse(JSON.stringify(captured.parameters()))
  assert.deepEqual(logged, { query: {}, body: { name: 'order', details: { password: '***' }, tags: ['one'] } })
})

test('oversized JSON does not enter the log or prevent delivery', async () => {
  const body = JSON.stringify({ note: 'x'.repeat(70000) })
  const input = new Request('http://example.invalid/api/v1/order', {
    method: 'PUT', headers: { 'content-type': 'application/json' }, body,
  })
  const captured = captureBody(input, {}, logging)
  assert.equal(await captured.request.text(), body)
  assert.deepEqual(captured.parameters(), { query: {}, body: { _body: '[OMITTED: size limit]' } })
})

test('telemetry payload is not duplicated into application request logs', async () => {
  const request = new Request('http://example.invalid/faro', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: '{"trace":"payload"}',
  })
  const capture = captureBody(request, {}, logging)
  assert.deepEqual(await capture.request.json(), { trace: 'payload' })
  assert.deepEqual(capture.parameters(), { query: {}, body: { _body: '[OMITTED: telemetry]' } })
})


test('partial and full masking preserve structure and Unicode short-value boundaries', () => {
  const source = {
    PHONE: ['', '1', '12', '123', '1234', '12345', '123456', '1234567', '12345678', null, '测试字符甲乙丙丁'],
    nested: { password: ['', null, '1', { value: 'private-value' }], ordinary: 'unchanged' },
    email: { token: 'private-value', value: 'abcdefgh' },
  }
  const protectedLogging = loadServerSettings({ env: {
    CFG__LOGGING__SENSITIVE_FIELDS__PARTIAL: '["phone","email","token"]',
    CFG__LOGGING__SENSITIVE_FIELDS__FULL: '[]',
  } }).logging
  const logged = JSON.parse(JSON.stringify(redact(source, protectedLogging)))
  assert.deepEqual(logged, {
    PHONE: ['', '1***', '12***', '123***', '123***4', '123***45', '123***456',
      '123***567', '123***678', null, '测试字***乙丙丁'],
    nested: { password: ['', null, '***', { value: '***' }], ordinary: 'unchanged' },
    email: { token: '***', value: 'abc***fgh' },
  })
})

test('PATCH logs both query and JSON body while preserving request input', async () => {
  const payload = { phone: '12345678', token: 'private-value', name: 'order' }
  const url = new URL('http://example.invalid/api/v1/order?phone=1234567&token=private-value')
  const request = new Request(url, {
    method: 'PATCH', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload),
  })
  const metadata = redactUrl(url, logging)
  const capture = captureBody(request, metadata.params, logging)
  assert.deepEqual(await capture.request.json(), payload)
  assert.deepEqual(JSON.parse(JSON.stringify(capture.parameters())), {
    query: { phone: ['123***567'], token: ['***'] },
    body: { phone: '123***678', token: '***', name: 'order' },
  })
  assert.ok(!metadata.url.includes('private-value'))
})
