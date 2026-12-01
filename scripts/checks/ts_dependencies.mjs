import { existsSync, readFileSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ts, ROOT, appSources, walk, lineOf } from './ts_sources.mjs'

import { inspectApiSource, apiDependencyError } from './api_frontend.mjs'

const LAYERS=new Set(['api','pages','components','hooks','stores','domain','types','constants','public'])
const ROOTS=new Set(['routes','features','infrastructure','shared','styles','router.tsx','server.ts','routeTree.gen.ts'])

function location(path) {
  const parts=path.split('/')
  if(parts[0]!=='features') return {feature:'',layer:parts[0]}
  let layer=parts[2]
  if(['index.ts','index.server.ts'].includes(layer)) layer='public'
  return {feature:parts[1],layer}
}

function moduleSpecifiers(source) {
  const result=[]
  for(const node of walk(source)) {
    let specifier
    if(ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) specifier=node.moduleSpecifier
    if(ts.isCallExpression(node) && [ts.SyntaxKind.ImportKeyword].includes(node.expression.kind)) specifier=node.arguments[0]
    if(specifier && ts.isStringLiteralLike(specifier)) result.push({name:specifier.text,line:lineOf(node,source)})
  }
  return result
}

function options(root) {
  const path=join(root,'frontend/tsconfig.json')
  if(!existsSync(path)) return {moduleResolution:ts.ModuleResolutionKind.Bundler}
  const config=ts.readConfigFile(path,ts.sys.readFile)
  return ts.parseJsonConfigFileContent(config.config,ts.sys,join(root,'frontend')).options
}

function appPath(root,path) {
  const name=relative(join(root,'frontend/src'),path)
  if(name.startsWith('../')) return null
  return name.replaceAll('\\','/')
}

function* structuralErrors(path,source) {
  const parts=path.split('/')
  if(!ROOTS.has(parts[0])) yield 'ARCH101: source outside approved frontend structure'
  const {feature,layer}=location(path)
  if(feature && (!/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/.test(feature) || !LAYERS.has(layer))) yield 'ARCH101: use kebab-case feature and responsibility directory'
  if(/(?:^|\/)(?:common|helper|utils)\.[cm]?[jt]sx?$/.test(path)) yield 'ARCH101: use responsibility-specific filename'
  if(feature && layer==='public') {
    for(const statement of source.statements) {
      if(!ts.isExportDeclaration(statement) && !ts.isImportDeclaration(statement)) yield 'ARCH102: public entry may only export contracts'
    }
  }
}

function networkLayer(layer) {
  return layer==='domain' || layer==='components'
}

function technicalImportError(source,target) {
  if(['shared','infrastructure'].includes(source.layer) && target.feature) return 'ARCH104: shared/infrastructure must not depend on business modules'
  if(source.layer==='shared' && target.layer==='infrastructure') return 'ARCH104: shared must not depend on infrastructure'
  if(source.layer==='routes' && target.feature && target.layer!=='public') return 'ARCH103: route must use public feature entry'
  return ''
}

function businessImportError(source,target,targetPath) {
  if(!source.feature) return ''
  if(target.feature && source.feature!==target.feature && target.layer!=='public') return 'ARCH103: cross-module dependency must use public entry'
  if(networkLayer(source.layer) && (target.layer==='api' || targetPath.startsWith('infrastructure/http/'))) return 'ARCH104: component/domain must not implement direct network access'
  if(['domain','types','constants'].includes(source.layer) && target.feature===source.feature && ['pages','components','hooks','stores','api'].includes(target.layer)) return 'ARCH104: forbidden lower-to-upper dependency'
  return ''
}

function forbiddenImport(sourcePath,targetPath) {
  const source=location(sourcePath)
  const target=location(targetPath)
  if(sourcePath.endsWith('/index.ts') && targetPath.includes('.server.')) return 'ARCH104: browser public entry must not export private server code'
  return technicalImportError(source,target) || businessImportError(source,target,targetPath) || apiDependencyError(sourcePath,targetPath)
}

function directNetworkErrors(path,source) {
  const {feature,layer}=location(path)
  if(!feature || !networkLayer(layer)) return []
  const result=[]
  for(const node of walk(source)) {
    if(ts.isCallExpression(node) && ['fetch','globalThis.fetch','window.fetch'].includes(node.expression.getText())) result.push(lineOf(node,source))
    if(ts.isNewExpression(node) && node.expression.getText()==='XMLHttpRequest') result.push(lineOf(node,source))
  }
  return result
}

function cycleErrors(edges) {
  const stack=[]
  const visited=new Set()
  const result=[]
  function visit(node) {
    if(stack.includes(node)) {
      result.push({path:node,line:1,message:'ARCH105: circular import '+[...stack.slice(stack.indexOf(node)),node].join(' -> ')})
      return
    }
    if(visited.has(node)) return
    stack.push(node)
    for(const next of edges.get(node)??[]) visit(next)
    stack.pop()
    visited.add(node)
  }
  for(const name of edges.keys()) visit(name)
  return result
}

export function inspectGraph(root=ROOT) {
  const compiler=options(root)
  const edges=new Map()
  const errors=[]
  const relationships=[]
  for(const source of appSources(root)) {
    const path=appPath(root,source.fileName)
    if(!path) continue
    edges.set(path,new Set())
    errors.push(...inspectApiSource(path,source))
    for(const message of structuralErrors(path,source)) errors.push({path,line:1,message})
    for(const line of directNetworkErrors(path,source)) errors.push({path,line,message:'ARCH104: direct network access in component/domain'})
    for(const specifier of moduleSpecifiers(source)) {
      const resolved=ts.resolveModuleName(specifier.name,source.fileName,compiler,ts.sys).resolvedModule
      if(!resolved) continue
      const target=appPath(root,resolved.resolvedFileName)
      if(!target) continue
      if(target!==path) {
        edges.get(path).add(target)
        relationships.push({path:"frontend/src/"+path,target:"frontend/src/"+target,line:specifier.line})
      }
      const message=forbiddenImport(path,target)
      if(message) errors.push({path,line:specifier.line,message})
    }
  }
  return {errors:[...errors,...cycleErrors(edges)],relationships}
}

export function inspectDependencies(root=ROOT) {
  return inspectGraph(root).errors
}

if(process.argv[1] && fileURLToPath(import.meta.url)===resolve(process.argv[1])) {
  if(process.argv.includes("--edges")) {
    console.log(JSON.stringify(inspectGraph().relationships))
    process.exit(0)
  }
  const errors=inspectDependencies()
  for(const item of errors) console.error('frontend/src/'+item.path+':'+item.line+': '+item.message)
  if(errors.length) process.exitCode=1
}
