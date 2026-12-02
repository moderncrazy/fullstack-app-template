import { definePlugin } from 'nitro'
import { getServerSettings } from '../config/settings.server'
import { flushLogs, logEvent, startLogMaintenance, stopLogMaintenance } from '../logging/requestLog.server'

type TraceRuntime = typeof globalThis & { __fullstackTraceShutdown?: () => Promise<void> }

async function closeTracing(): Promise<boolean> {
  const runtime: TraceRuntime = globalThis
  const shutdown = runtime.__fullstackTraceShutdown
  if (!shutdown) return true
  delete runtime.__fullstackTraceShutdown
  let timer: ReturnType<typeof setTimeout> | undefined
  try {
    const deadline = new Promise<boolean>(function timeout(resolve) {
      timer = setTimeout(function expired() { resolve(false) }, 5000)
    })
    return await Promise.race([
      shutdown().then(function closed() { return true }, function failed() { return false }),
      deadline,
    ])
  } finally {
    if (timer) clearTimeout(timer)
  }
}

export default definePlugin(function lifecycle(nitroApp) {
  // Configuration and log maintenance are initialized at server startup.
  getServerSettings()
  startLogMaintenance()
  nitroApp.hooks.hook('close', async function closeResources() {
    stopLogMaintenance()
    if (!await closeTracing()) {
      await logEvent('trace_shutdown_timeout', 'Trace shutdown did not complete within its budget', {}, 'WARNING')
    }
    await logEvent('shutdown_complete', 'Application resources closed')
    await flushLogs()
  })
})
