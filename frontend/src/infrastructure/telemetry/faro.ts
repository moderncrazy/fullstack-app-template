import { initializeFaro, getWebInstrumentations } from '@grafana/faro-web-sdk'
import { TracingInstrumentation } from '@grafana/faro-web-tracing'

import { requestHttp } from '../http/client'

let initialization: Promise<void> | undefined

async function initialize(): Promise<void> {
  try {
    const config = await requestHttp('/api/telemetry', {}, 1500)
    const enabled: unknown = await config.json()
    if (enabled !== true) return
    initializeFaro({
      url: '/faro',
      app: { name: 'frontend-browser', version: '0.1.0' },
      ignoreUrls: [/\/api\/telemetry$/, /\/faro(?:\?|$)/],
      sessionTracking: { samplingRate: 1, persistent: false },
      instrumentations: [...getWebInstrumentations({ captureConsole: false }), new TracingInstrumentation()],
    })
  } catch {
    // Readiness remains available if browser instrumentation cannot be initialized.
  }
}

export function initializeBrowserTracing(): Promise<void> {
  initialization ??= initialize()
  return initialization
}
