import { ts } from './ts_sources.mjs'

const TEST_MODULES = new Set(['node:test', 'vitest', '@playwright/test'])
const ASSERT_MODULES = new Set(['node:assert', 'node:assert/strict', 'assert', 'assert/strict'])
const TEST_NAMES = new Set(['test', 'it', 'describe', 'suite'])

function importRole(module, name) {
  if (ASSERT_MODULES.has(module)) {
    if (name === 'default' || name === '*') return 'assert'
    return 'assert.' + name
  }
  if (!TEST_MODULES.has(module)) return ''
  if (name === '*') return module
  if (name === 'expect' && module !== 'node:test') return module + '.expect'
  if (name === 'default' && module === 'node:test') return module + '.test'
  if (TEST_NAMES.has(name)) return module + '.' + name
  return ''
}

function registerNamedImports(bindings, module, named) {
  if (ts.isNamespaceImport(named)) {
    bindings.set(named.name.text, importRole(module, '*'))
    return
  }
  for (const element of named.elements) {
    const imported = element.propertyName?.text ?? element.name.text
    bindings.set(element.name.text, importRole(module, imported))
  }
}

export function importBindings(source) {
  const bindings = new Map()
  for (const node of source.statements) {
    if (!ts.isImportDeclaration(node) || !ts.isStringLiteral(node.moduleSpecifier)) continue
    const clause = node.importClause
    if (!clause || clause.isTypeOnly) continue
    const module = node.moduleSpecifier.text
    if (clause.name) bindings.set(clause.name.text, importRole(module, 'default'))
    if (clause.namedBindings) registerNamedImports(bindings, module, clause.namedBindings)
  }
  return bindings
}

export function unwrap(node) {
  while (node && ts.isParenthesizedExpression(node)) node = node.expression
  return node
}

export function reference(node, bindings) {
  node = unwrap(node)
  if (!node) return ''
  if (ts.isIdentifier(node)) return bindings.get(node.text) || ''
  if (ts.isPropertyAccessExpression(node)) {
    const parent = reference(node.expression, bindings)
    if (parent) return parent + '.' + node.name.text
  }
  if (ts.isCallExpression(node)) {
    const parent = reference(node.expression, bindings)
    if (/\.(each|skipIf|runIf)$/.test(parent)) return parent + '()'
  }
  return ''
}

export function frameworkTest(role) {
  return /^(node:test|vitest|@playwright\/test)\.(test|it|describe|suite)(\.|$)/.test(role)
}

export function literal(node) {
  node = unwrap(node)
  if (!node) return { known: false }
  if (node.kind === ts.SyntaxKind.TrueKeyword) return { known: true, value: true }
  if (node.kind === ts.SyntaxKind.FalseKeyword) return { known: true, value: false }
  if (node.kind === ts.SyntaxKind.NullKeyword) return { known: true, value: null }
  if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) return { known: true, value: node.text }
  if (ts.isNumericLiteral(node)) return { known: true, value: Number(node.text) }
  return { known: false }
}
