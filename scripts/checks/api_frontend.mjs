import { ts, parseSource, walk, lineOf } from './ts_sources.mjs'
import { fileURLToPath } from 'node:url'

const LOW_LEVEL = new Set(['fetch','globalThis.fetch','window.fetch','self.fetch','XMLHttpRequest','window.XMLHttpRequest'])
const BROWSER_CONNECTIONS = new Set(['WebSocket','window.WebSocket','EventSource','window.EventSource'])
const PROBE = 'features/system/api/readReadiness.ts'

function featureLocation(path) {
  const parts=path.split('/')
  return { feature:parts[0]==='features', layer:parts[2], routes:parts[0]==='routes' }
}

function technicalProbe(path) {
  return path===PROBE
}

export function apiDependencyError(path,target) {
  const location=featureLocation(path)
  if(!location.feature && !location.routes) return ''
  const transport=target.replaceAll('\\','/').replace(/\.[cm]?[jt]sx?$/,'')
  if(!transport.includes('infrastructure/http/')) return ''
  if(transport.endsWith('/http/client')) {
    if(technicalProbe(path)) return ''
    return 'API020: feature must use typed contract client, not raw transport'
  }
  if(transport.endsWith('/http/contractClient') || transport.endsWith('/http/streaming')) {
    if(location.feature && location.layer==='api') return ''
    return 'API020: HTTP transport must be encapsulated in feature api directory'
  }
  return ''
}

function importMessage(path,node) {
  if(!ts.isImportDeclaration(node) && !ts.isExportDeclaration(node)) return ''
  if(!node.moduleSpecifier || !ts.isStringLiteralLike(node.moduleSpecifier)) return ''
  if(ts.isImportDeclaration(node) && node.importClause?.isTypeOnly) return ''
  if(ts.isExportDeclaration(node) && node.isTypeOnly) return ''
  return apiDependencyError(path,node.moduleSpecifier.text)
}

function networkMessage(path,node,source) {
  const location=featureLocation(path)
  if(!location.feature && !location.routes) return ''
  if(!ts.isCallExpression(node) && !ts.isNewExpression(node)) return ''
  const name=node.expression.getText(source)
  if(LOW_LEVEL.has(name)) return 'API020: direct network call outside public HTTP transport'
  if(BROWSER_CONNECTIONS.has(name) && location.layer!=='api') return 'API020: realtime connection belongs in feature api'
  if(technicalProbe(path) && name==='requestHttp') {
    const target=node.arguments?.[0]
    if(!target || !ts.isStringLiteral(target) || target.text!=='/api/status') return 'API020: technical probe may only request /api/status'
  }
  return ''
}

export function inspectApiSource(path,textOrSource) {
  let source=textOrSource
  if(typeof source==='string') source=parseSource(path,source)
  const result=[]
  for(const node of walk(source)) {
    const message=importMessage(path,node) || networkMessage(path,node,source)
    if(message) result.push({path,line:lineOf(node,source),message})
  }
  return result
}
