import { ts, walk, lineOf } from './ts_sources.mjs'
import { appProgram, appProgramSources } from './ts_program.mjs'

export function* assertionDiagnostics(source,checker) {
  for(const node of walk(source)) {
    if(!ts.isAsExpression(node) && !ts.isTypeAssertionExpression(node)) continue
    if(node.type.getText(source)==='const') continue
    const original=checker.getTypeAtLocation(node.expression)
    if(original.flags & (ts.TypeFlags.Any | ts.TypeFlags.Unknown)) {
      yield {line:lineOf(node,source),level:'error',message:'TS003: validate and narrow unknown/any input before conversion'}
    }
  }
}

export function* projectAssertionDiagnostics() {
  const program=appProgram()
  const checker=program.getTypeChecker()
  for(const source of appProgramSources(program)) {
    for(const item of assertionDiagnostics(source,checker)) yield {...item,path:source.fileName}
  }
}
