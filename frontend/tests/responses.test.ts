import assert from 'node:assert/strict'
import test from 'node:test'
import { unexpectedErrorResponse } from '../src/infrastructure/http/responses.ts'

test('unexpected API errors retain the common four-field envelope', async () => {
  const response = unexpectedErrorResponse('/api/status')
  assert.equal(response.status, 500)
  assert.match(response.headers.get('content-type') ?? '', /application\/json/)
  assert.deepEqual(await response.json(), {
    code: 100009, data: null, error: { type: 'INTERNAL_ERROR', fields: null }, message: '服务内部错误',
  })
})

test('SSR failure is not forced into a JSON API envelope', async () => {
  const response = unexpectedErrorResponse('/')
  assert.equal(response.status, 500)
  assert.equal(await response.text(), '服务内部错误')
})
