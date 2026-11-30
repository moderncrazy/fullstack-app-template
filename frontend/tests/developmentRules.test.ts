import test from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, mkdirSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'

function evaluate(module: string, code: string): unknown {
  const path=new URL('../../scripts/checks/'+module,import.meta.url).href
  const result=spawnSync(process.execPath,['--input-type=module','-e','import * as check from '+JSON.stringify(path)+'; '+code],{encoding:'utf8'})
  assert.equal(result.status,0,result.stderr)
  return JSON.parse(result.stdout)
}

test('TypeScript thresholds and separate nested function metrics',function metrics() {
  const source='function outer() {\\n// comment\\nfunction inner() { return 1 }\\nreturn inner()\\n}'
  const helper=new URL('../../scripts/checks/ts_sources.mjs',import.meta.url).href
  const output=evaluate('ts_metrics.mjs','import {parseSource} from '+JSON.stringify(helper)+'; const s=parseSource("x.ts",'+JSON.stringify(source.replaceAll('\\n','\n'))+'); console.log(JSON.stringify([check.measureFunction(s.statements[0],s),check.severity(50,50,100),check.severity(51,50,100),check.severity(101,50,100)]))')
  assert.deepEqual(output,[{lines:3,complexity:1,nesting:0},null,'warning','error'])
})

test('TypeScript rejects ternary, explicit any, unsafe casts and hidden side effects',function syntax() {
  const helper=new URL('../../scripts/checks/ts_sources.mjs',import.meta.url).href
  const code='let x: any; const a = true ? 1 : 0; x && write(); const b = x as unknown as string; const c = x!; const d = <button onClick={() => write()} />'
  const output=evaluate('ts_semantics.mjs','import {parseSource} from '+JSON.stringify(helper)+'; console.log(JSON.stringify([...check.semanticDiagnostics(parseSource("x.tsx",'+JSON.stringify(code)+'),true)].map(x=>x.message.split(":")[0])))')
  assert.ok(Array.isArray(output))
  for(const rule of ['TS001','TS002','TS003','TS004','TS006']) assert.ok(output.includes(rule),rule)
})

test('frontend dependency graph rejects cross-module internals and cycles',function architecture(context) {
  const root=mkdtempSync(join(tmpdir(),'frontend-arch-'))
  context.after(function cleanup() { rmSync(root,{recursive:true,force:true}) })
  const sources={
    'features/order/pages/OrderPage.tsx':"import { reserve } from '../../stock/api/reserve'",
    'features/stock/api/reserve.ts':"export function reserve() {}",
    'shared/a.ts':"import { b } from './b'; export const a = b",
    'shared/b.ts':"import { a } from './a'; export const b = a",
  }
  for(const [name,source] of Object.entries(sources)) {
    const path=join(root,'frontend/src',name)
    mkdirSync(dirname(path),{recursive:true})
    writeFileSync(path,source)
  }
  const output=evaluate('ts_dependencies.mjs','console.log(JSON.stringify(check.inspectDependencies('+JSON.stringify(root)+').map(x=>x.message.split(":")[0])))')
  assert.ok(Array.isArray(output))
  assert.ok(output.includes('ARCH103'))
  assert.ok(output.includes('ARCH105'))
})
