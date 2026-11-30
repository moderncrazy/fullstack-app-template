import { fileURLToPath } from 'node:url'
import { readFileSync, writeFileSync, existsSync } from 'node:fs'
import { generateEnvironmentExample, loadServerSettings, configurationValidationEnvironment } from '../src/infrastructure/config/settings.server.ts'

const path = fileURLToPath(new URL('../.env.example', import.meta.url))
const expected = generateEnvironmentExample()
if (process.argv.includes('--generate')) {
  writeFileSync(path, expected, 'utf8')
} else {
  if (readFileSync(path,'utf8') !== expected) throw new Error('CFG010: frontend .env.example differs; run make config-generate')
  const fixturePath = fileURLToPath(new URL('../tests/fixtures/configuration.json',import.meta.url))
  let fixture = {}
  if (existsSync(fixturePath)) {
    try { fixture = JSON.parse(readFileSync(fixturePath,'utf8')) }
    catch { throw new Error('invalid configuration validation fixture') }
  }
  const env = configurationValidationEnvironment(fixture)
  loadServerSettings({ env })
  loadServerSettings({ env, dotenvPath: path })
  console.log('Frontend example configuration is valid')
}
