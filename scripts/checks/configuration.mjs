import ts from '../../frontend/node_modules/typescript/lib/typescript.js'
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = fileURLToPath(new URL('../../', import.meta.url))

export function environmentViolations(source, filename = 'source.ts') {
  const ast = ts.createSourceFile(filename, source, ts.ScriptTarget.Latest, true)
  const lines = new Set()
  function mark(node) {
    lines.add(ast.getLineAndCharacterOfPosition(node.getStart(ast)).line + 1)
  }
  function visit(node) {
    if (ts.isPropertyAccessExpression(node) || ts.isElementAccessExpression(node)) {
      const expression = node.expression.getText(ast)
      let name = ''
      if (ts.isPropertyAccessExpression(node)) name = node.name.text
      if (ts.isElementAccessExpression(node) && ts.isStringLiteral(node.argumentExpression)) name = node.argumentExpression.text
      if (['process','globalThis.process','import.meta'].includes(expression) && name === 'env') mark(node)
    }
    if (ts.isImportDeclaration(node) && ts.isStringLiteral(node.moduleSpecifier) &&
        ['process','node:process'].includes(node.moduleSpecifier.text)) mark(node)
    if (ts.isVariableDeclaration(node) && node.initializer && ['process','globalThis.process','import.meta'].includes(node.initializer.getText(ast))) mark(node)
    ts.forEachChild(node, visit)
  }
  visit(ast)
  return [...lines].sort(function byLine(a,b) { return a-b })
}

function* sources(directory) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const path = join(directory,entry.name)
    if (entry.isDirectory()) yield* sources(path)
    else if (/\.(?:ts|tsx|mts|js|mjs)$/.test(path)) yield path
  }
}

function check() {
  let failed = false
  for (const path of [...sources(join(ROOT,'frontend/src')), join(ROOT,'frontend/instrumentation.mjs'), join(ROOT,'frontend/vite.config.ts')]) {
    const name = relative(ROOT,path)
    if (name === 'frontend/src/infrastructure/config/settings.server.ts') continue
    for (const line of environmentViolations(readFileSync(path,'utf8'),path)) {
      process.stderr.write(name+':'+line+': CFG003: use central settings\n')
      failed = true
    }
  }
  if (failed) process.exitCode = 1
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) check()
