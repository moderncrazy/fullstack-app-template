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

test('compiler rejects unknown assertion and accepts a narrowed value',function assertions(context) {
  const root=mkdtempSync(join(tmpdir(),'frontend-assertion-'))
  context.after(function cleanup() { rmSync(root,{recursive:true,force:true}) })
  const path=join(root,'example.ts')
  writeFileSync(path,'function unsafe(value: unknown) { return value as string }\nfunction safe(value: unknown) { if(typeof value === "string") return value; throw Error("invalid") }')
  const helper=new URL('../../scripts/checks/ts_sources.mjs',import.meta.url).href
  const output=evaluate('ts_type_assertions.mjs','import {ts} from '+JSON.stringify(helper)+'; const path='+JSON.stringify(path)+'; const program=ts.createProgram([path],{strict:true}); console.log(JSON.stringify([...check.assertionDiagnostics(program.getSourceFile(path),program.getTypeChecker())].map(x=>x.line)))')
  assert.deepEqual(output,[1])
})

test('compiler resolves an imported JSX handler and indexes file route methods',function entrypoints(context) {
  const root=mkdtempSync(join(tmpdir(),'frontend-entry-'))
  context.after(function cleanup() { rmSync(root,{recursive:true,force:true}) })
  const entry=join(root,'entry.tsx')
  const handler=join(root,'handlers.ts')
  writeFileSync(handler,'export function submit() {}')
  writeFileSync(entry,'import {submit as save} from "./handlers"; const page=<button onClick={save}/>; const route=createFileRoute("/api/items")({server:{handlers:{GET:save}}});')
  const helper=new URL('../../scripts/checks/ts_sources.mjs',import.meta.url).href
  const output=evaluate('ts_chain_index.mjs','import {ts} from '+JSON.stringify(helper)+'; const path='+JSON.stringify(entry)+'; const program=ts.createProgram([path],{jsx:ts.JsxEmit.Preserve}); const source=program.getSourceFile(path); console.log(JSON.stringify([[...check.entryDeclarations([source],program.getTypeChecker())].map(x=>x.name.text),check.routesFrom(source)]))')
  assert.deepEqual(output,[['submit'],[['GET','/api/items']]])
})
