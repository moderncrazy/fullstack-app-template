import { relative } from 'node:path'
import { ts, ROOT, appSources, walk, functionName, functionNode, lineOf } from './ts_sources.mjs'

function moduleName(source) {
  return 'frontend.'+relative(ROOT,source.fileName).replaceAll('\\','/').replace(/^frontend\/src\//,'').replace(/\.[cm]?tsx?$/,'').replaceAll('/','.')
}

function docs(node,source) {
  let current=node
  if(ts.isVariableDeclaration(node.parent)) current=node.parent.parent.parent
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

function localEventNames(source) {
  const result=new Set()
  for(const node of walk(source)) {
    if(!ts.isJsxAttribute(node) || !/^on[A-Z]/.test(node.name.getText())) continue
    if(node.initializer && ts.isJsxExpression(node.initializer) && node.initializer.expression && ts.isIdentifier(node.initializer.expression)) {
      result.add(node.initializer.expression.text)
    }
  }
  return result
}

function exported(node) {
  if(node.modifiers?.some(function isExport(item) { return item.kind===ts.SyntaxKind.ExportKeyword })) return true
  if(ts.isVariableDeclaration(node.parent)) return exported(node.parent.parent.parent)
  return false
}

function requiredEntry(source,node,name,eventNames) {
  const path=relative(ROOT,source.fileName).replaceAll('\\','/')
  if(eventNames.has(name)) return true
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

function routesFrom(source) {
  const routes=[]
  for(const node of walk(source)) {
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

function recordsFrom(source) {
  const records=[]
  const name=moduleName(source)
  const events=localEventNames(source)
  const path=relative(ROOT,source.fileName)
  for(const node of walk(source)) {
    if(!functionNode(node) || !node.body) continue
    const local=functionName(node,source)
    if(local==='<callback>') continue
    let required=''
    if(requiredEntry(source,node,local,events)) required='@flow'
    records.push({name:name+'.'+classPrefix(node)+local,line:lineOf(node,source),text:docs(node,source),required,path})
  }
  return records
}

const records=[]
const routes=[]
for(const source of appSources()) {
  records.push(...recordsFrom(source))
  routes.push(...routesFrom(source))
}
console.log(JSON.stringify({records,routes}))
