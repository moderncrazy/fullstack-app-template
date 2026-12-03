import { initializeFaro, SessionInstrumentation, ErrorsInstrumentation, PerformanceInstrumentation, ConsoleInstrumentation, ViewInstrumentation } from '@grafana/faro-web-sdk'
import { TracingInstrumentation } from '@grafana/faro-web-tracing'
import { getPublicSettings } from '../config/settings.public'
import type { PublicSettings } from '../config/settings.schema'

let initialization: Promise<PublicSettings | null> | undefined

async function initialize(): Promise<PublicSettings | null> {
  const config = await getPublicSettings()
  if (!config || !config.telemetry_enabled) return config
  const browser = config.browser
  try {
    const instrumentations = [new SessionInstrumentation(), new ViewInstrumentation(), new TracingInstrumentation()]
    const optional = []
    if (browser.capture_errors) optional.push(new ErrorsInstrumentation())
    if (browser.capture_performance) optional.push(new PerformanceInstrumentation())
    if (browser.capture_console) optional.push(new ConsoleInstrumentation())
    initializeFaro({
      url: '/faro',
      beforeSend(item) {
        // Faro transports can attach the current page URL to every signal.
        const page = item.meta.page
        if (!page?.url) return item
        return { ...item, meta: { ...item.meta, page: { ...page, url: page.url.split(/[?#]/, 1)[0] } } }
      },
      app: { name: browser.service_name },
      ignoreUrls: [/\/api\/telemetry$/, /\/faro(?:\?|$)/],
      sessionTracking: { samplingRate: browser.session_sampling_rate, persistent: false },
      instrumentations: [...instrumentations, ...optional],
    })
  } catch {
    // Readiness remains available if browser instrumentation cannot be initialized.
  }
  return config
}

export function initializeBrowserTracing(): Promise<PublicSettings | null> {
  initialization ??= initialize()
  return initialization
}
