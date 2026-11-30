import assert from 'node:assert/strict'
import test from 'node:test'
import { mkdtempSync, writeFileSync, rmSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { loadServerSettings, publicSettings } from '../src/infrastructure/config/settings.server.ts'

const ENV = { BACKEND_URL: 'http://private.example:8000', TELEMETRY_ENABLED: 'false' }

test('YAML defaults and explicit public allowlist', () => {
  const settings = loadServerSettings({ env: ENV })
  assert.equal(settings.app.port, 3000)
  assert.equal(settings.logging.retention_days, 7)
  assert.equal(settings.server.backend.base_url, ENV.BACKEND_URL)
  const exposed = publicSettings(settings)
  assert.deepEqual(Object.keys(exposed).sort(), ['browser','http_timeout_ms','telemetry_enabled'])
  assert.ok(!JSON.stringify(exposed).includes('private.example'))
  assert.ok(Object.isFrozen(settings.logging))
})

test('system environment overrides .env and YAML', (context) => {
  const root = mkdtempSync(join(tmpdir(),'frontend-config-'))
  context.after(function cleanup() { rmSync(root,{ recursive:true, force:true }) })
  const dotenvPath = join(root,'.env')
  writeFileSync(dotenvPath,'APP_PORT=3100\nLOG_RETENTION_DAYS=4\n')
  const settings = loadServerSettings({ dotenvPath, env: { ...ENV, APP_PORT:'3200' } })
  assert.equal(settings.app.port,3200)
  assert.equal(settings.logging.retention_days,4)
})

test('invalid configuration rejects startup without leaking connection strings', () => {
  for (const env of [
    {}, { ...ENV, APP_PORT:'invalid' }, { ...ENV, BACKEND_URL:'bad-secret-marker' },
    { ...ENV, TELEMETRY_ENABLED:'true' }, { ...ENV, FARO_SESSION_SAMPLING_RATE:'1.1' },
    { ...ENV, LOG_FILE_ENABLED:'false',LOG_STDOUT_ENABLED:'false' },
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
