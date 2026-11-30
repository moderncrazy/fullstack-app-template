import { relative } from 'node:path'
import { ROOT, handwrittenSources } from './ts_sources.mjs'
import { metricDiagnostics } from './ts_metrics.mjs'
import { semanticDiagnostics } from './ts_semantics.mjs'
import { projectAssertionDiagnostics } from './ts_type_assertions.mjs'

let failed=false
for(const source of handwrittenSources()) {
  const path=relative(ROOT,source.fileName)
  for(const item of [...metricDiagnostics(source),...semanticDiagnostics(source,path.startsWith('frontend/src/'))]) {
    console.error(item.level+': '+path+':'+item.line+': '+item.message)
    if(item.level==='error') failed=true
  }
}
for(const item of projectAssertionDiagnostics()) {
  console.error(item.level+': '+relative(ROOT,item.path)+':'+item.line+': '+item.message)
  failed=true
}
if(failed) process.exitCode=1
