import assert from 'node:assert/strict'
import test from 'node:test'
import { mkdtempSync, writeFileSync, rmSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { loadServerSettings, publicSettings } from '../src/infrastructure/config/settings.server.ts'
import { renderExample, validationEnvironment } from '../src/infrastructure/config/declarations.server.ts'

const ENV = { BACKEND_URL: 'http://private.example:8000', TELEMETRY_ENABLED: 'false' }

test('YAML defaults and explicit public allowlist', () => {
  const defaults = loadServerSettings({ env: {} })
  assert.equal(defaults.app.port,3000)
  assert.equal(defaults.logging.retention_days,7)
  assert.equal(defaults.telemetry.enabled,true)
  const settings = loadServerSettings({ env: ENV })
  assert.equal(settings.server.backend.base_url, ENV.BACKEND_URL)
  const exposed = publicSettings(settings)
  assert.deepEqual(Object.keys(exposed).sort(), ['browser','http_timeout_ms','telemetry_enabled'])
  assert.ok(!JSON.stringify(exposed).includes('private.example'))
  assert.ok(Object.isFrozen(settings.logging))
})

test('system environment overrides .env and YAML including temporary paths', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const dotenvPath = join(root,'.env')
  writeFileSync(dotenvPath,'APP_PORT=3100\nCFG__LOGGING__RETENTION_DAYS=4\nCFG__APP__PORT=3150\n')
  const settings = loadServerSettings({ dotenvPath, env: { ...ENV, APP_PORT:'3200', UNRELATED:'ignored', LOG_RETENTION_DAYS:'30' } })
  assert.equal(settings.app.port,3200)
  assert.equal(settings.logging.retention_days,4)
  assert.equal(loadServerSettings({ env: { APP_PORT:'3200',CFG__APP__PORT:'3300' } }).app.port,3300)
  assert.equal(loadServerSettings({ env: { LOG_RETENTION_DAYS:'30' } }).logging.retention_days,7)
})

test('invalid configuration rejects startup without leaking connection strings', () => {
  for (const env of [
    { ...ENV, APP_PORT:'invalid' }, { ...ENV, BACKEND_URL:'bad-secret-marker' },
    { ...ENV, TELEMETRY_ENABLED:'true',FARO_COLLECTOR_URL:'' },
    { ...ENV, FARO_SESSION_SAMPLING_RATE:'1.1' },
    { ...ENV, CFG__LOGGING__FILE_ENABLED:'false',CFG__LOGGING__STDOUT_ENABLED:'false' },
    { ...ENV, BACKEND_URL:'' }, { ...ENV,CFG__LOGGING__MISSING:'1' },
  ]) {
    assert.throws(function invalid() { loadServerSettings({ env }) }, function safe(error: unknown) {
      return error instanceof Error && !error.message.includes('bad-secret-marker')
    })
  }
})

test('unknown YAML fields fail validation', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const configFile = join(root,'application.yaml')
  writeFileSync(configFile,readFileSync(new URL('../config/application.yaml',import.meta.url),'utf8')+'\nunknown: true\n')
  assert.throws(function invalid() { loadServerSettings({ configFile, env:ENV }) }, /invalid configuration/)
})

test('unknown local variables fail startup', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const dotenvPath = join(root,'.env')
  writeFileSync(dotenvPath,'LOG_RETENTION_DAYS=30\n')
  assert.throws(function invalid() { loadServerSettings({ dotenvPath, env:{} }) }, /unknown local configuration variable/)
})

test('required placeholder uses local dotenv and system overrides; empty is not fallback', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const configFile = join(root,'application.yaml')
  const source = readFileSync(new URL('../config/application.yaml',import.meta.url),'utf8')
  writeFileSync(configFile,source.replace('${BACKEND_URL:"http://127.0.0.1:8000"}','${BACKEND_URL}'))
  const dotenvPath = join(root,'.env')
  writeFileSync(dotenvPath,'BACKEND_URL=http://localhost:9000\n')
  assert.equal(loadServerSettings({ configFile,dotenvPath,env:{} }).server.backend.base_url,'http://localhost:9000')
  assert.equal(loadServerSettings({ configFile,dotenvPath,env:ENV }).server.backend.base_url,ENV.BACKEND_URL)
  assert.throws(function missing() { loadServerSettings({ configFile,env:{} }) }, /missing configuration variable/)
  assert.throws(function empty() { loadServerSettings({ configFile,dotenvPath,env:{ BACKEND_URL:'' } }) }, /invalid configuration field/)
})

test('generated examples include declarations only and reject malformed or duplicate names', () => {
  const data = { fixed:7,text:'${TEXT:"postgresql://localhost:5432/db"}',required:'${REQUIRED}',rate:'${RATE:1.0}' }
  assert.deepEqual(renderExample(data).trimEnd().split('\n').slice(1),['TEXT=postgresql://localhost:5432/db','REQUIRED=','RATE=1.0'])
  assert.throws(function invalid() { renderExample({ value:'${VALUE:bad}' }) })
  assert.throws(function duplicate() { renderExample({ one:'${SAME:1}',two:'${SAME:2}' }) })
})

test('dotenv duplicate assignments and quoted text', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const dotenvPath = join(root,'.env')
  writeFileSync(dotenvPath,'LOG_DIRECTORY="./path with space"\n')
  assert.equal(loadServerSettings({ dotenvPath,env:{} }).logging.directory,'./path with space')
  writeFileSync(dotenvPath,'APP_PORT=3100\nAPP_PORT=3200\n')
  assert.throws(function duplicate() { loadServerSettings({ dotenvPath,env:{} }) }, /duplicate .env assignment/)
})

test('duplicate YAML keys are rejected', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const configFile = join(root,'application.yaml')
  const source = readFileSync(new URL('../config/application.yaml',import.meta.url),'utf8')
  writeFileSync(configFile,source.replace('  filename: app.log','  filename: app.log\n  filename: app.log'))
  assert.throws(function duplicate() { loadServerSettings({ configFile,env:{} }) }, /cannot read application YAML/)
})


test('validation fixtures only supply required declarations', () => {
  const data = { required:'${REQUIRED}',optional:'${OPTIONAL:1}',fixed:7 }
  assert.equal(validationEnvironment(data,{ REQUIRED:'test-value' }).REQUIRED,'test-value')
  assert.throws(function missing() { validationEnvironment(data,{}) })
  assert.throws(function extra() { validationEnvironment(data,{ REQUIRED:'test-value',OPTIONAL:'2' }) })
  assert.throws(function empty() { validationEnvironment(data,{ REQUIRED:'' }) })
})
