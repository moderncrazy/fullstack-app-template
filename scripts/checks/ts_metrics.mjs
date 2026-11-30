import { ts, walk, functionNode, functionName, lineOf } from './ts_sources.mjs'

const BLOCKS = new Set([
  ts.SyntaxKind.IfStatement,ts.SyntaxKind.ForStatement,ts.SyntaxKind.ForInStatement,ts.SyntaxKind.ForOfStatement,
  ts.SyntaxKind.WhileStatement,ts.SyntaxKind.DoStatement,ts.SyntaxKind.TryStatement,ts.SyntaxKind.SwitchStatement,
])
const DECISIONS = new Set([
  ts.SyntaxKind.IfStatement,ts.SyntaxKind.ForStatement,ts.SyntaxKind.ForInStatement,ts.SyntaxKind.ForOfStatement,
  ts.SyntaxKind.WhileStatement,ts.SyntaxKind.DoStatement,ts.SyntaxKind.CatchClause,ts.SyntaxKind.CaseClause,
  ts.SyntaxKind.ConditionalExpression,
])

export function severity(value,warn,block) {
  if (value>block) return 'error'
  if (value>warn) return 'warning'
  return null
}

function tokenLines(node,source,lines,root) {
  if (node!==root && functionNode(node)) return
  if (ts.isJSDoc(node)) return
  const children=node.getChildren(source)
  if (children.length) {
    for (const child of children) tokenLines(child,source,lines,root)
    return
  }
  if (node.getWidth(source)<=0 || node.kind===ts.SyntaxKind.SyntaxList) return
  const start=source.getLineAndCharacterOfPosition(node.getStart(source)).line
  const end=source.getLineAndCharacterOfPosition(node.getEnd()-1).line
  for(let line=start;line<=end;line++) {
    if (source.text.split('\n')[line]?.trim()) lines.add(line)
  }
}

function branchCount(node) {
  if (DECISIONS.has(node.kind)) return 1
  if (ts.isBinaryExpression(node) && [ts.SyntaxKind.AmpersandAmpersandToken,ts.SyntaxKind.BarBarToken].includes(node.operatorToken.kind)) return 1
  return 0
}

function controlMetrics(node,metrics,depth,root) {
  if(node!==root && functionNode(node)) return
  let current=depth
  if(BLOCKS.has(node.kind)) {
    if(!(ts.isIfStatement(node) && ts.isIfStatement(node.parent) && node.parent.elseStatement===node)) current++
  }
  metrics.complexity+=branchCount(node)
  metrics.nesting=Math.max(metrics.nesting,current)
  ts.forEachChild(node,function visit(child) { controlMetrics(child,metrics,current,root) })
}

export function measureFunction(node,source) {
  const lines=new Set()
  tokenLines(node,source,lines,node)
  const metrics={lines:lines.size,complexity:1,nesting:0}
  controlMetrics(node,metrics,0,node)
  return metrics
}

export function* metricDiagnostics(source) {
  const physical=source.text.replace(/\r?\n$/,'').split(/\r?\n/).length
  const fileLevel=severity(physical,250,400)
  if(fileLevel) yield {line:1,level:fileLevel,message:'SIZE001: file physical lines='+physical+' (warn>250, block>400)'}
  for(const node of walk(source)) {
    if(!functionNode(node) || !node.body) continue
    const metrics=measureFunction(node,source)
    for(const [key,rule,warn,block] of [['lines','SIZE002',50,100],['complexity','SIZE003',10,15],['nesting','SIZE004',3,4]]) {
      const level=severity(metrics[key],warn,block)
      if(level) yield {line:lineOf(node,source),level,message:rule+': '+functionName(node,source)+' '+key+'='+metrics[key]+' (warn>'+warn+', block>'+block+')'}
    }
  }
}
