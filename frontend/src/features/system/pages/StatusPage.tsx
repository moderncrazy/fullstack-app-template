import { useEffect, useRef, useState } from 'react'
import { BOOTSTRAP_TIMEOUT_MS } from '../../../infrastructure/config/settings.public'
import { initializeBrowserTracing } from '../../../infrastructure/telemetry/faro'
import { readReadiness, type Readiness } from '../api/readReadiness'

const LABELS = { loading: '检查中', ready: '就绪', failed: '不可用' }

export function StatusPage() {
  const [status, setStatus] = useState<Readiness>({ state: 'loading' })
  const active = useRef<AbortController | null>(null)

  /**
   * @flow
   *   boundary AbortController.abort (superseded refresh)
   *   step frontend.infrastructure.telemetry.faro.initializeBrowserTracing
   *     step frontend.infrastructure.telemetry.faro.initialize
   *       step frontend.infrastructure.config.settings.public.getPublicSettings
   *         step frontend.infrastructure.config.settings.public.fetchPublicSettings
   *           boundary GET /api/telemetry
   *       boundary Faro initialize (optional, failure degrades)
   *   branch cancelled
   *     result ignore superseded refresh
   *   step frontend.features.system.api.readReadiness.readReadiness
   *     step frontend.infrastructure.http.client.requestHttp
   *       boundary GET /api/status
   *     branch response_received
   *       step frontend.infrastructure.http.apiErrors.parseEnvelope
   *         step frontend.infrastructure.http.apiErrors.readJson
   *           boundary Response.json
   *         step frontend.infrastructure.http.apiErrors.isEnvelope
   *           step frontend.infrastructure.http.apiErrors.record
   *         step frontend.infrastructure.http.apiErrors.errorDetail
   *           step frontend.infrastructure.http.apiErrors.fieldError
   *             step frontend.infrastructure.http.apiErrors.locationPart
   *         step frontend.infrastructure.http.apiErrors.responseError
   *       step frontend.features.system.api.readReadiness.isReady
   *         step frontend.features.system.api.readReadiness.isRecord
   *       branch backend_error
   *         step frontend.features.system.api.readReadiness.failure
   *         result 不可用与请求 ID
   *       branch invalid_JSON_or_unrecognized_response
   *         result 不可用与请求 ID
   *       branch database_available
   *         result 就绪与请求 ID
   *     branch network_failure
   *       result 不可用
   *   branch cancelled_after_request
   *     result ignore superseded response
   *   branch current_request
   *     boundary React setState
   *     result render service status and request ID
   */
  async function refresh() {
    active.current?.abort()
    const controller = new AbortController()
    active.current = controller
    setStatus({ state: 'loading' })
    const settings = await initializeBrowserTracing()
    if (controller.signal.aborted) return
    const result = await readReadiness(controller.signal, settings?.http_timeout_ms ?? BOOTSTRAP_TIMEOUT_MS)
    if (!controller.signal.aborted) setStatus(result)
  }

  useEffect(function initialRefresh() {
    void refresh()
    return function cancelRefresh() { active.current?.abort() }
  }, [])

  return (
    <main>
      <h1>服务状态</h1>
      <section data-state={status.state} role="status" aria-live="polite">
        <h2>{LABELS[status.state]}</h2>
        {status.state !== 'loading' && <p>{status.message}</p>}
        {status.state !== 'loading' && status.requestId &&
          <p className="request-id">请求 ID <code>{status.requestId}</code></p>}
      </section>
      <button type="button" onClick={refresh} disabled={status.state === 'loading'}>重新检查</button>
    </main>
  )
}
