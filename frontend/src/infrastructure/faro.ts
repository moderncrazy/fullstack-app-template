import { initializeFaro } from '@grafana/faro-web-sdk'
import { TracingInstrumentation } from '@grafana/faro-web-tracing'

let initialization: Promise<void> | undefined

async function initialize(): Promise<void> {
  try {
    const config = await fetch('/api/telemetry', { signal: AbortSignal.timeout(1500) })
    const enabled: unknown = await config.json()
    if (enabled !== true) return
    initializeFaro({
      url: '/faro',
      app: { name: 'frontend-browser', version: '0.1.0' },
      ignoreUrls: [/\/api\/telemetry$/],
      instrumentations: [new TracingInstrumentation({
        resourceAttributes: { 'service.name': 'frontend-browser' },
      })],
    })
  } catch {
    // Readiness remains available if browser instrumentation cannot be initialized.
  }
}

export function initializeBrowserTracing(): Promise<void> {
  initialization ??= initialize()
  return initialization
}
