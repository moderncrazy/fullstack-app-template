/** Deterministic test diagnostics for recognized test framework imports. */
import { join, relative } from 'node:path'
import { pathToFileURL } from 'node:url'
import { ROOT, ts, parseSource, sourcePaths, walk, lineOf } from './ts_sources.mjs'
import { importBindings, frameworkTest, reference, literal } from './ts_test_bindings.mjs'
import { assertionRule } from './ts_test_assertions.mjs'

const DISABLED = new Set(['skip', 'todo', 'fails', 'fixme', 'fail'])
const DISABLED_MESSAGE = 'TEST006: unconditional disabled test or expected failure is not allowed'
const ONLY_MESSAGE = 'TEST007: exclusive test execution is not allowed'

function testCallback(call) {
  const callback = call.arguments.at(-1)
  if (callback && (ts.isArrowFunction(callback) || ts.isFunctionExpression(callback))) return callback
  return null
}

function emptyStatement(node) {
  if (ts.isEmptyStatement(node)) return true
  if (ts.isExpressionStatement(node)) return literal(node.expression).known
  if (ts.isReturnStatement(node)) return !node.expression || literal(node.expression).known
  return false
}

function emptyCallback(callback) {
  if (!callback) return false
  if (!ts.isBlock(callback.body)) return literal(callback.body).known
  return callback.body.statements.every(emptyStatement)
}

function conditionalPlaywright(call, role) {
  if (!role.startsWith('@playwright/test.')) return false
  if (!/\.(skip|fixme|fail)$/.test(role)) return false
  const condition = call.arguments[0]
  const reason = literal(call.arguments[1])
  if (!condition) return false
  const value = literal(condition)
  if (value.known) return value.value === false
  return reason.known && typeof reason.value === 'string' && reason.value.trim().length > 0
}

function conditionalModifier(call, role) {
  if (!/\.(skipIf|runIf)$/.test(role)) return ''
  const condition = literal(call.arguments[0])
  if (!condition.known) return ''
  if (role.endsWith('.skipIf') && condition.value) return DISABLED_MESSAGE
  if (role.endsWith('.runIf') && !condition.value) return DISABLED_MESSAGE
  return ''
}

function modifierRule(call, role) {
  const modifiers = role.split('.').slice(2)
  if (modifiers.includes('only')) return ONLY_MESSAGE
  for (const modifier of modifiers) {
    if (DISABLED.has(modifier) && !conditionalPlaywright(call, role)) return DISABLED_MESSAGE
  }
  return conditionalModifier(call, role)
}

function optionRule(property) {
  if (!ts.isPropertyAssignment(property)) return ''
  const name = property.name.getText().replace(/^['"]|['"]$/g, '')
  const option = literal(property.initializer)
  if (name === 'only' && (!option.known || option.value)) return ONLY_MESSAGE
  if (!['skip', 'todo'].includes(name)) return ''
  if (option.known && option.value) return DISABLED_MESSAGE
  return ''
}

function nodeOptions(call, role) {
  if (!role.startsWith('node:test.')) return ''
  for (const argument of call.arguments) {
    if (!ts.isObjectLiteralExpression(argument)) continue
    for (const property of argument.properties) {
      const message = optionRule(property)
      if (message) return message
    }
  }
  return ''
}

function testRule(call, role) {
  if (!frameworkTest(role)) return ''
  const modifier = modifierRule(call, role) || nodeOptions(call, role)
  if (modifier) return modifier
  if (emptyCallback(testCallback(call))) return 'TEST001: empty test callback'
  return ''
}

export function inspectSource(text, path = 'fixture.test.ts') {
  const source = parseSource(path, text)
  const bindings = importBindings(source)
  const diagnostics = []
  for (const node of walk(source)) {
    if (!ts.isCallExpression(node)) continue
    const role = reference(node.expression, bindings)
    const message = testRule(node, role) || assertionRule(node, bindings)
    if (message) diagnostics.push({ line: lineOf(node, source), message })
  }
  return diagnostics
}

export function main() {
  let failed = false
  for (const path of sourcePaths(join(ROOT, 'frontend/tests'))) {
    if (!/\.(test|spec)\.[cm]?[jt]sx?$/.test(path)) continue
    const source = parseSource(path)
    for (const diagnostic of inspectSource(source.text, path)) {
      console.error(relative(ROOT, path) + ':' + diagnostic.line + ': ' + diagnostic.message)
      failed = true
    }
  }
  if (failed) process.exitCode = 1
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) main()
