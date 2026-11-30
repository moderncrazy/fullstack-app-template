import { relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ts, ROOT, walk, functionName, functionNode, lineOf } from './ts_sources.mjs'
import { appProgram, appProgramSources, callableDeclaration } from './ts_program.mjs'

function moduleName(source) {
  return 'frontend.'+relative(ROOT,source.fileName).replaceAll('\\','/').replace(/^frontend\/src\//,'').replace(/\.[cm]?tsx?$/,'').replaceAll('/','.')
}

function docs(node,source) {
  let current=node
  if(ts.isVariableDeclaration(node.parent)) current=node.parent.parent.parent
  if(ts.isPropertyAssignment(node.parent)) current=node.parent
  const blocks=current.jsDoc??[]
  const result=[]
  for(const block of blocks) {
    const raw=block.getText(source).replace(/^\/\*\*/,'').replace(/\*\/$/,'')
    for(const line of raw.split('\n')) result.push(line.replace(/^\s*\* ?/,''))
  }
  return result.join('\n')
}

function classPrefix(node) {
  let parent=node.parent
  while(parent) {
    if(ts.isClassDeclaration(parent) && parent.name) return parent.name.text+'.'
    if(ts.isSourceFile(parent)) break
    parent=parent.parent
  }
  return ''
}

function isHttpHandlerProperty(node) {
  if(!ts.isPropertyAssignment(node) && !ts.isMethodDeclaration(node)) return false
  const name=node.name.getText().replaceAll(/['"]/g,'')
  if(!['GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'].includes(name)) return false
  const owner=node.parent.parent
  return ts.isPropertyAssignment(owner) && owner.name.getText()==='handlers'
}

export function entryDeclarations(sources,checker) {
  const entries=new Set()
  for(const source of sources) {
    for(const node of walk(source)) {
      const entry=entryDeclaration(node,checker)
      if(entry) entries.add(entry)
    }
  }
  return entries
}

function entryDeclaration(node,checker) {
  if(ts.isJsxAttribute(node) && /^on[A-Z]/.test(node.name.getText())) {
    if(node.initializer && ts.isJsxExpression(node.initializer)) return callableDeclaration(node.initializer.expression,checker)
  }
  if(isHttpHandlerProperty(node)) {
    if(ts.isMethodDeclaration(node)) return node
    return callableDeclaration(node.initializer,checker)
  }
  return null
}

function exported(node) {
  if(node.modifiers?.some(function isExport(item) { return item.kind===ts.SyntaxKind.ExportKeyword })) return true
  if(ts.isVariableDeclaration(node.parent)) return exported(node.parent.parent.parent)
  return false
}

function requiredEntry(source,node,name,entries) {
  const path=relative(ROOT,source.fileName).replaceAll('\\','/')
  if(entries.has(node)) return true
  if(path==='frontend/src/server.ts' && name==='fetch') return true
  if(path.includes('/features/') && path.includes('/api/') && path.includes('.server.') && exported(node)) return true
  return false
}

function literalComparison(node) {
  if(!ts.isBinaryExpression(node) || node.operatorToken.kind!==ts.SyntaxKind.EqualsEqualsEqualsToken) return null
  if(ts.isStringLiteral(node.right)) return [node.left.getText(),node.right.text]
  if(ts.isStringLiteral(node.left)) return [node.right.getText(),node.left.text]
  return null
}

function objectProperty(node,name) {
  if(!node || !ts.isObjectLiteralExpression(node)) return undefined
  for(const property of node.properties) {
    if(ts.isPropertyAssignment(property) && property.name.getText().replaceAll(/['"]/g,'')===name) return property.initializer
  }
  return undefined
}

function fileRouteHandlers(node) {
  if(!ts.isCallExpression(node) || !ts.isCallExpression(node.expression)) return []
  const factory=node.expression
  if(factory.expression.getText()!=='createFileRoute' || !factory.arguments[0] || !ts.isStringLiteral(factory.arguments[0])) return []
  const server=objectProperty(node.arguments[0],'server')
  const handlers=objectProperty(server,'handlers')
  if(!handlers || !ts.isObjectLiteralExpression(handlers)) return []
  const result=[]
  for(const property of handlers.properties) {
    if(!property.name) continue
    const method=property.name.getText().replaceAll(/['"]/g,'')
    if(['GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'].includes(method)) result.push([method,factory.arguments[0].text])
  }
  return result
}

export function routesFrom(source) {
  const routes=[]
  for(const node of walk(source)) {
    routes.push(...fileRouteHandlers(node))
    if(!ts.isIfStatement(node)) continue
    const values=new Map()
    for(const child of walk(node.expression)) {
      const pair=literalComparison(child)
      if(pair) values.set(pair[0],pair[1])
    }
    const path=values.get('url.pathname')
    const method=values.get('request.method')
    if(path && method) routes.push([method,path])
  }
  return routes
}

function recordsFrom(source,entries) {
  const records=[]
  const name=moduleName(source)
  const path=relative(ROOT,source.fileName)
  for(const node of walk(source)) {
    if(!functionNode(node) || !node.body) continue
    const local=functionName(node,source)
    if(local==='<callback>') continue
    let required=''
    if(requiredEntry(source,node,local,entries)) required='@flow'
    records.push({name:name+'.'+classPrefix(node)+local,line:lineOf(node,source),text:docs(node,source),required,path})
  }
  return records
}

if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)) {
  const records=[]
  const routes=[]
  const program=appProgram()
  const sources=appProgramSources(program)
  const entries=entryDeclarations(sources,program.getTypeChecker())
  for(const source of sources) {
    records.push(...recordsFrom(source,entries))
    routes.push(...routesFrom(source))
  }
  console.log(JSON.stringify({records,routes}))
}
