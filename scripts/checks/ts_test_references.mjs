/** Extract only adjacent JSDoc from recognized TypeScript test declarations. */
import { join, relative } from 'node:path'
import { ROOT, ts, parseSource, sourcePaths, walk } from './ts_sources.mjs'
import { importBindings, frameworkTest, reference } from './ts_test_bindings.mjs'

function declaration(node, bindings) {
  if (!ts.isExpressionStatement(node) || !ts.isCallExpression(node.expression)) return false
  const call = node.expression
  const role = reference(call.expression, bindings)
  if (!frameworkTest(role)) return false
  if (/\.(describe|suite)(\.|$)/.test(role)) return false
  const callback = call.arguments.at(-1)
  return Boolean(callback && (ts.isArrowFunction(callback) || ts.isFunctionExpression(callback) ||
    ts.isIdentifier(callback)))
}

function* commentMarkers(source, range) {
  const raw = source.text.slice(range.pos, range.end)
  if (!raw.startsWith('/**')) return
  const start = source.getLineAndCharacterOfPosition(range.pos).line + 1
  const lines = raw.slice(3, -2).split(/\r?\n/)
  for (const [offset, line] of lines.entries()) {
    const normalized = line.trim().replace(/^\*\s*/, '')
    const match = normalized.match(/^@ac\b(.*)$/)
    if (match) yield { line: start + offset, value: match[1].trim() }
  }
}

function* markers(source, node) {
  const ranges = ts.getLeadingCommentRanges(source.text, node.getFullStart()) || []
  const last = ranges.at(-1)
  if (!last) return
  if (source.text.slice(last.end, node.getStart(source)).trim()) return
  yield* commentMarkers(source, last)
}

export function* testMarkers(root) {
  for (const path of sourcePaths(join(root, 'frontend/tests'))) {
    if (!/\.(test|spec)\.[cm]?[jt]sx?$/.test(path)) continue
    const source = parseSource(path)
    const bindings = importBindings(source)
    for (const node of walk(source)) {
      if (!declaration(node, bindings)) continue
      for (const marker of markers(source, node)) {
        yield { path: relative(root, path), ...marker }
      }
    }
  }
}

const root = process.argv[2] || ROOT
console.log(JSON.stringify([...testMarkers(root)]))
