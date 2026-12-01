import assert from 'node:assert/strict'
import test from 'node:test'
import { spawnSync } from 'node:child_process'

function diagnostics(source: string): unknown {
  const path = new URL('../../scripts/checks/ts_test_rules.mjs', import.meta.url).href
  const command = 'import {inspectSource} from ' + JSON.stringify(path) +
    '; console.log(JSON.stringify(inspectSource(' + JSON.stringify(source) + ')))'
  const result = spawnSync(process.execPath, ['--input-type=module', '-e', command], { encoding: 'utf8' })
  assert.equal(result.status, 0, result.stderr)
  return JSON.parse(result.stdout)
}

function assertRule(rule: string, source: string) {
  const output = diagnostics(source)
  assert.ok(Array.isArray(output), JSON.stringify(output))
  assert.ok(output.some((item) => item.message.startsWith(rule + ':') && item.line > 0),
    JSON.stringify(output))
}

test('test quality gate rejects empty recognized test callbacks', () => {
  for (const source of [
    "import test from 'node:test'; test('empty', () => {})",
    "import { it as check } from 'vitest'; check('empty', async () => { /* comment */ })",
    "import { test } from '@playwright/test'; test('empty', () => { return; })",
  ]) assertRule('TEST001', source)
})

test('test quality gate rejects obvious constant assertions', () => {
  for (const source of [
    "import test from 'node:test'; import assert from 'node:assert/strict'; test('x', () => { assert.ok(true) })",
    "import { test, expect } from 'vitest'; test('x', () => { expect(true).toBe(true) })",
    "import { test, expect } from '@playwright/test'; test('x', () => { expect(2).toEqual(2) })",
  ]) assertRule('TEST002', source)
})

test('test quality gate rejects trivial self comparisons', () => {
  for (const source of [
    "import test from 'node:test'; import { equal as same } from 'node:assert/strict'; test('x', () => { same(result, result) })",
    "import { it, expect as verify } from 'vitest'; it('x', () => { verify(result).toBe(result) })",
  ]) assertRule('TEST003', source)
})

test('test quality gate rejects unconditional disabled tests and expected failures', () => {
  for (const source of [
    "import test from 'node:test'; test.skip('x', () => verify())",
    "import { describe as suite } from 'vitest'; suite.skip('x', () => verify())",
    "import { test } from 'vitest'; test.fails('x', () => verify())",
    "import { test } from '@playwright/test'; test('x', () => { test.skip(true, 'disabled'); verify() })",
    "import test from 'node:test'; test('x', { skip: true }, () => verify())",
    "import { it } from 'vitest'; it.todo('unfinished')",
  ]) assertRule('TEST006', source)
})

test('test quality gate rejects exclusive execution including aliased suites', () => {
  for (const source of [
    "import { test } from 'vitest'; test.only('x', () => verify())",
    "import { describe as suite } from 'vitest'; suite.only('x', () => verify())",
    "import { test } from '@playwright/test'; test.describe.only('x', () => verify())",
    "import test from 'node:test'; test('x', { only: true }, () => verify())",
  ]) assertRule('TEST007', source)
})

test('test quality gate permits meaningful tests and unrelated calls', () => {
  const source = `
    import { test, expect } from 'vitest'
    import { test as browser } from '@playwright/test'
    import { test as nodeTest } from 'node:test'
    function helper() {}
    const custom = { only: () => verify() }
    custom.only()
    test('behavior', async () => {
      expect(result).toBeDefined()
      expect(actual()).toEqual(expected())
      await verifyContract()
    })
    test.each([1, 2])('parameter', (value) => { expect(actual(value)).toBe(value) })
    browser('environment', () => {
      browser.skip(false, 'Environment is supported')
      browser.skip(!supported(), 'Requires a supported environment')
      verifyContract()
    })
    nodeTest('environment', { skip: supported() ? false : 'Requires environment' }, () => verify())
  `
  assert.deepEqual(diagnostics(source), [])
})
