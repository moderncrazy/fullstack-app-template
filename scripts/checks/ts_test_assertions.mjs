import { ts } from './ts_sources.mjs'
import { literal, reference, unwrap } from './ts_test_bindings.mjs'

const EQUALITY = new Set(['equal', 'strictEqual', 'deepEqual', 'deepStrictEqual', 'toBe', 'toEqual', 'toStrictEqual'])

function equalityRule(left, right) {
  left = unwrap(left)
  right = unwrap(right)
  if (!left || !right) return ''
  const a = literal(left)
  const b = literal(right)
  if (a.known && b.known && Object.is(a.value, b.value)) return 'TEST002: literal equality is always true'
  if (ts.isIdentifier(left) && ts.isIdentifier(right) && left.text === right.text) {
    return 'TEST003: assertion compares a value with itself'
  }
  return ''
}

function truthRule(node) {
  const value = literal(node)
  if (value.known && Boolean(value.value)) return 'TEST002: constant assertion is always true'
  node = unwrap(node)
  if (!node || !ts.isBinaryExpression(node)) return ''
  if ([ts.SyntaxKind.EqualsEqualsToken, ts.SyntaxKind.EqualsEqualsEqualsToken].includes(node.operatorToken.kind)) {
    return equalityRule(node.left, node.right)
  }
  return ''
}

function nodeAssertion(call, role) {
  if (role === 'assert' || role === 'assert.ok') return truthRule(call.arguments[0])
  if (!role.startsWith('assert.')) return ''
  if (EQUALITY.has(role.slice(7))) return equalityRule(call.arguments[0], call.arguments[1])
  return ''
}

function expectAssertion(call, bindings) {
  const callee = call.expression
  if (!ts.isPropertyAccessExpression(callee)) return ''
  const receiver = unwrap(callee.expression)
  if (!ts.isCallExpression(receiver)) return ''
  if (!/^(vitest|@playwright\/test)\.expect$/.test(reference(receiver.expression, bindings))) return ''
  if (EQUALITY.has(callee.name.text)) return equalityRule(receiver.arguments[0], call.arguments[0])
  if (callee.name.text === 'toBeTruthy') return truthRule(receiver.arguments[0])
  return ''
}

export function assertionRule(call, bindings) {
  return nodeAssertion(call, reference(call.expression, bindings)) || expectAssertion(call, bindings)
}
