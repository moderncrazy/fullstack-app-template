import assert from 'node:assert/strict'
import test from 'node:test'
import type { ApiData, ContractOptions, MethodFor, StreamMedia, OptionsFor, MediaFor } from '../src/infrastructure/http/contractTypes'
import { requestContract } from '../src/infrastructure/http/contractClient.ts'

type Fixture = {
  parameters: { query: { ids: string[]; enabled?: boolean } }
  requestBody: { content: { 'multipart/form-data': { file: string; title: string; labels?: string[] } } }
  responses: { 200: { content: { 'text/event-stream': string } }; 400: { content: { 'application/json': unknown } } }
}

const transport = { baseUrl: 'http://localhost', timeoutMs: 1000 }

function compileFixture(options: OptionsFor<Fixture>, media: MediaFor<Fixture>): void {
  void options
  void media
}

function typeRegressions(): void {
  const health: ContractOptions<'/health', 'get'> = transport
  const method: MethodFor<'/health'> = 'get'
  const result: ApiData<'/health', 'get'> = { status: 'ok' }
  void health
  void method
  void result
  // @ts-expect-error unknown route
  void requestContract('/unknown', 'get', transport)
  // @ts-expect-error undeclared method
  void requestContract('/health', 'post', transport)
  // @ts-expect-error GET health has no query parameters
  void requestContract('/health', 'get', { ...transport, query: { arbitrary: 1 } })
  // @ts-expect-error GET health has no body
  void requestContract('/health', 'get', { ...transport, body: { arbitrary: 1 } })
  // @ts-expect-error response is not a streaming operation
  const invalidMedia: StreamMedia<'/health', 'get'> = 'text/event-stream'
  void invalidMedia
  compileFixture({ ...transport, query: { ids: ['1'] }, mediaType: 'multipart/form-data',
    body: { file: new File(['x'], 'x.txt'), title: 'fixture' } }, 'text/event-stream')
  // @ts-expect-error multipart body must contain required title
  compileFixture({ ...transport, query: { ids: ['1'] }, mediaType: 'multipart/form-data',
    body: { file: new File(['x'], 'x.txt') } }, 'text/event-stream')
  // @ts-expect-error undeclared success media
  compileFixture({ ...transport, query: { ids: ['1'] }, mediaType: 'multipart/form-data',
    body: { file: 'x', title: 'fixture' } }, 'application/octet-stream')
}

test('contract type assertions compile without executing network requests', () => {
  assert.equal(typeof typeRegressions, 'function')
})
