import { ts, walk, functionNode, functionName, lineOf } from './ts_sources.mjs'
const CAMEL=/^_?[a-z][A-Za-z0-9]*$/
const PASCAL=/^[A-Z][A-Za-z0-9]*$/
const CONSTANT=/^[A-Z][A-Z0-9_]*$/

function assertion(node) {
  return ts.isAsExpression(node) || ts.isTypeAssertionExpression(node)
}

function unwrap(node) {
  while(ts.isParenthesizedExpression(node)) node=node.expression
  return node
}

function doubleAssertion(node) {
  if(!assertion(node)) return false
  return assertion(unwrap(node.expression))
}

function hiddenCall(node) {
  if(!ts.isExpressionStatement(node)) return false
  const expression=unwrap(node.expression)
  if(!ts.isBinaryExpression(expression)) return false
  if(![ts.SyntaxKind.AmpersandAmpersandToken,ts.SyntaxKind.BarBarToken].includes(expression.operatorToken.kind)) return false
  for(const child of walk(expression.right)) {
    if(ts.isCallExpression(child) || ts.isNewExpression(child)) return true
    if(ts.isBinaryExpression(child) && child.operatorToken.kind>=ts.SyntaxKind.FirstAssignment && child.operatorToken.kind<=ts.SyntaxKind.LastAssignment) return true
  }
  return false
}

function inlineEvent(node) {
  if(!ts.isJsxAttribute(node) || !/^on[A-Z]/.test(node.name.getText())) return false
  if(!node.initializer || !ts.isJsxExpression(node.initializer) || !node.initializer.expression) return false
  const expression=unwrap(node.initializer.expression)
  return functionNode(expression) || ts.isCallExpression(expression)
}

function typeNameError(node) {
  if(ts.isClassDeclaration(node) || ts.isTypeAliasDeclaration(node) || ts.isInterfaceDeclaration(node) || ts.isEnumDeclaration(node)) {
    if(node.name && !PASCAL.test(node.name.text)) return 'TS005: type/class names must be PascalCase'
  }
  return ''
}

function variableNameError(node) {
  if(ts.isVariableDeclaration(node) && ts.isIdentifier(node.name)) {
    const name=node.name.text
    if(name!=='_' && !CAMEL.test(name) && !PASCAL.test(name) && !CONSTANT.test(name)) return 'TS005: invalid variable naming convention'
  }
  return ''
}

function naming(node,source) {
  if(functionNode(node)) {
    const name=functionName(node,source)
    if(name!=='<callback>' && !CAMEL.test(name) && !PASCAL.test(name)) return 'TS005: function name must be camelCase or PascalCase for components'
  }
  return typeNameError(node) || variableNameError(node)
}

function* syntaxErrors(node) {
  if(ts.isConditionalExpression(node)) yield 'TS001: use explicit if instead of ternary'
  if(node.kind===ts.SyntaxKind.AnyKeyword) yield 'TS002: explicit any is forbidden'
  if(doubleAssertion(node) || ts.isNonNullExpression(node)) yield 'TS003: do not bypass type narrowing with chained or non-null assertions'
  if(hiddenCall(node)) yield 'TS004: no hidden short-circuit side effects'
  if(inlineEvent(node)) yield 'TS006: JSX event entry must be a named function'
  if(ts.isCallExpression(node) && ['eval','Function','globalThis.eval','globalThis.Function'].includes(node.expression.getText())) yield 'TS007: dynamic code execution forbidden'
}

export function* semanticDiagnostics(source,application) {
  for(const node of walk(source)) {
    for(const message of syntaxErrors(node)) yield {line:lineOf(node,source),level:'error',message}
    if(application) {
      const message=naming(node,source)
      if(message) yield {line:lineOf(node,source),level:'error',message}
    }
  }
}
