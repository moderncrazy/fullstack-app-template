import ts from '../../frontend/node_modules/typescript/lib/typescript.js'
import { readdirSync, readFileSync, existsSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

export { ts }
export const ROOT = fileURLToPath(new URL('../../',import.meta.url))
const GENERATED = new Set(['frontend/src/routeTree.gen.ts','frontend/src/shared/api/generated.ts','frontend/src/shared/api/errors.generated.ts'])
const SOURCE = /\.(?:ts|tsx|mts|cts|js|mjs|cjs)$/

export function* sourcePaths(directory) {
  if (!existsSync(directory)) return
  for (const entry of readdirSync(directory,{withFileTypes:true})) {
    const path = join(directory,entry.name)
    if (entry.isDirectory()) yield* sourcePaths(path)
    else if (entry.isFile() && SOURCE.test(entry.name)) yield path
  }
}

export function parseSource(path, text = readFileSync(path,'utf8')) {
  return ts.createSourceFile(path,text,ts.ScriptTarget.Latest,true)
}

export function appSources(root=ROOT) {
  const result = []
  for (const path of sourcePaths(join(root,'frontend/src'))) {
    if (!GENERATED.has(relative(root,path))) result.push(parseSource(path))
  }
  return result
}

export function* handwrittenSources(root=ROOT) {
  for (const directory of ['frontend/src','frontend/tests','frontend/scripts','scripts/checks','tests/e2e']) {
    for (const path of sourcePaths(join(root,directory))) {
      if (!GENERATED.has(relative(root,path))) yield parseSource(path)
    }
  }
  for (const path of ['frontend/vite.config.ts','frontend/playwright.config.ts','frontend/vitest.config.ts','frontend/instrumentation.mjs']) {
    const absolute = join(root,path)
    if (existsSync(absolute)) yield parseSource(absolute)
  }
}

export function* walk(node) {
  yield node
  const children = []
  ts.forEachChild(node,function collect(child) { children.push(child) })
  for (const child of children) yield* walk(child)
}

export function functionNode(node) {
  return ts.isFunctionDeclaration(node) || ts.isFunctionExpression(node) || ts.isArrowFunction(node) ||
    ts.isMethodDeclaration(node) || ts.isConstructorDeclaration(node) || ts.isGetAccessorDeclaration(node) ||
    ts.isSetAccessorDeclaration(node)
}

export function functionName(node, source) {
  if (node.name && (ts.isIdentifier(node.name) || ts.isStringLiteral(node.name))) return node.name.text
  if (ts.isVariableDeclaration(node.parent) && ts.isIdentifier(node.parent.name)) return node.parent.name.text
  if (ts.isPropertyAssignment(node.parent)) return node.parent.name.getText(source)
  return '<callback>'
}

export function lineOf(node, source) {
  return source.getLineAndCharacterOfPosition(node.getStart(source)).line+1
}
