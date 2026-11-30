import { fileURLToPath } from 'node:url'
import { readFileSync, writeFileSync } from 'node:fs'
import { generateEnvironmentExample, loadServerSettings } from '../src/infrastructure/config/settings.server.ts'

const path = fileURLToPath(new URL('../.env.example', import.meta.url))
const expected = generateEnvironmentExample()
if (process.argv.includes('--generate')) {
  writeFileSync(path, expected, 'utf8')
} else {
  if (readFileSync(path,'utf8') !== expected) throw new Error('CFG010: frontend .env.example differs; run make config-generate')
  loadServerSettings({ env: {} })
  loadServerSettings({ env: {}, dotenvPath: path })
  console.log('Frontend example configuration is valid')
}
