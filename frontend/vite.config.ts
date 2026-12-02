import { tanstackStart } from '@tanstack/react-start/plugin/vite'
import react from '@vitejs/plugin-react'
import { nitro } from 'nitro/vite'
import { defineConfig } from 'vite'

import { getServerSettings } from './src/infrastructure/config/settings.server.ts'

export default defineConfig(function configuration({ command }) {
  const plugins = [tanstackStart(), nitro({ preset: 'node-server', plugins: ['./src/infrastructure/lifecycle/runtime.server.ts'] }), react()]
  if (command === 'serve') {
    const settings = getServerSettings()
    return { plugins, server: { host: settings.app.host, port: settings.app.port, strictPort: true } }
  }
  return { plugins }
})
