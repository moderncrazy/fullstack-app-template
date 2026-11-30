import { fileURLToPath } from 'node:url'
import { loadServerSettings } from '../src/infrastructure/config/settings.server.ts'

loadServerSettings({ env: {}, dotenvPath: fileURLToPath(new URL('../.env.example', import.meta.url)) })
console.log('Frontend example configuration is valid')
