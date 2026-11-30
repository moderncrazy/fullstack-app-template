import assert from 'node:assert/strict'
import test from 'node:test'
import { safeStack } from '../src/infrastructure/logging/requestLog.server.ts'

test('server exception logging retains stack locations and discards multiline exception text', () => {
  const error = new Error('failure')
  error.stack = 'Error: internal-password\nsecond-secret\n    at render (/app/server.mjs:17:2)'
  assert.deepEqual(safeStack(error), ['server.mjs:17:2'])
})
