import { join, relative } from 'node:path'
import { ts, ROOT } from './ts_sources.mjs'

export function appProgram(root=ROOT) {
  const path=join(root,'frontend/tsconfig.json')
  const config=ts.readConfigFile(path,ts.sys.readFile)
  if(config.error) throw new Error('cannot load frontend TypeScript project')
  const parsed=ts.parseJsonConfigFileContent(config.config,ts.sys,join(root,'frontend'))
  return ts.createProgram(parsed.fileNames,parsed.options)
}

export function appProgramSources(program,root=ROOT) {
  return program.getSourceFiles().filter(function appSource(source) {
    const path=relative(root,source.fileName).replaceAll('\\','/')
    return path.startsWith('frontend/src/') && !path.endsWith('.d.ts') &&
      !['frontend/src/routeTree.gen.ts','frontend/src/shared/api/generated.ts','frontend/src/shared/api/errors.generated.ts'].includes(path)
  })
}

export function callableDeclaration(expression,checker,seen=new Set()) {
  if(!expression || seen.has(expression)) return null
  seen.add(expression)
  if(ts.isParenthesizedExpression(expression)) return callableDeclaration(expression.expression,checker,seen)
  if(ts.isArrowFunction(expression) || ts.isFunctionExpression(expression)) return expression
  let symbol=checker.getSymbolAtLocation(expression)
  if(!symbol) return null
  if(symbol.flags & ts.SymbolFlags.Alias) symbol=checker.getAliasedSymbol(symbol)
  const declaration=symbol.valueDeclaration
  if(!declaration) return null
  if(ts.isFunctionDeclaration(declaration) || ts.isMethodDeclaration(declaration)) return declaration
  if(ts.isVariableDeclaration(declaration)) return callableDeclaration(declaration.initializer,checker,seen)
  if(ts.isPropertyAssignment(declaration)) return callableDeclaration(declaration.initializer,checker,seen)
  return null
}
