import handler, { createServerEntry } from '@tanstack/react-start/server-entry'
import { context, propagation, SpanKind, trace } from '@opentelemetry/api'
import { randomUUID } from 'node:crypto'
import { logEvent, safeStack, startLogMaintenance } from './infrastructure/logging/requestLog.server'
import { captureBody, redactUrl } from './infrastructure/logging/parameters.server'
import { requestHttp } from './infrastructure/http/client'
import { unexpectedErrorResponse } from './infrastructure/http/responses'
import { getServerSettings, publicSettings } from './infrastructure/config/settings.server'
import { proxyReadiness } from './features/system/index.server'

const tracer = trace.getTracer('frontend-server')
function telemetryEnabled() {
  return getServerSettings().telemetry.enabled
}

async function forwardFaro(request: Request): Promise<Response> {
  const faro = getServerSettings().telemetry.faro
  if (!telemetryEnabled() || !faro.collector_url) return new Response(null, { status: 204 })
  const reader = request.body?.getReader()
  if (!reader) return new Response(null, { status: 400 })
  const chunks = []
  let bytes = 0
  while (true) {
    const chunk = await reader.read()
    if (chunk.done) break
    bytes += chunk.value.byteLength
    if (bytes > faro.max_payload_bytes) {
      await reader.cancel()
      return new Response(null, { status: 413 })
    }
    chunks.push(chunk.value)
  }
  try {
    const upstream = await requestHttp(faro.collector_url, {
      method: 'POST', body: Buffer.concat(chunks),
      headers: { 'content-type': 'application/json' },
    }, faro.timeout_ms)
    await upstream.body?.cancel()
    if (!upstream.ok) return new Response(null, { status: 503 })
    return new Response(null, { status: 204 })
  } catch {
    return new Response(null, { status: 503 })
  }
}

export default createServerEntry({
  /**
   * @flow
   *   step frontend.infrastructure.logging.parameters.server.redactUrl
   *   step frontend.infrastructure.logging.parameters.server.captureBody
   *   boundary OpenTelemetry server span
   *   branch status_GET
   *     step frontend.features.system.api.statusProxy.server.proxyReadiness
   *       step frontend.features.system.api.statusProxy.server.forward
   *         step frontend.infrastructure.http.client.requestHttp
   *           boundary GET /ready
   *         branch upstream_failure
   *           step frontend.infrastructure.http.responses.apiError
   *           result HTTP 502
   *   branch telemetry_GET
   *     step frontend.server.telemetryEnabled
   *     result telemetry configuration
   *   branch faro_POST
   *     step frontend.server.forwardFaro
   *       step frontend.server.telemetryEnabled
   *       step frontend.infrastructure.http.client.requestHttp
   *         boundary Faro collector
   *     result telemetry HTTP status
   *   branch page_request
   *     boundary TanStack Start request handler
   *     result SSR or route HTTP response
   *   branch unexpected_error
   *     step frontend.infrastructure.logging.requestLog.server.safeStack
   *     step frontend.infrastructure.http.responses.unexpectedErrorResponse
   *       step frontend.infrastructure.http.responses.apiError
   *     result HTTP 500 (JSON API) or SSR failure
   *   step frontend.infrastructure.logging.requestLog.server.logEvent
   *     step frontend.infrastructure.logging.requestLog.server.enqueue
   *       step frontend.infrastructure.logging.requestLog.server.rotate
   *         step frontend.infrastructure.logging.requestLog.server.compress
   *       step frontend.infrastructure.logging.requestLog.server.prune
   *   result HTTP response and request ID
   */
  async fetch(request, options) {
    const settings = getServerSettings()
    startLogMaintenance()
    const url = new URL(request.url)
    const metadata = redactUrl(url, settings.logging)
    const captured = captureBody(request, metadata.params, settings.logging)
    const parent = propagation.extract(context.active(), Object.fromEntries(request.headers))
    const requestId = randomUUID()
    const start = performance.now()
    return tracer.startActiveSpan(`${request.method} ${metadata.url.split('?')[0]}`, {
      kind: SpanKind.SERVER,
    }, parent, async function respond(span) {
      let response: Response
      try {
        if (url.pathname === '/api/status' && request.method === 'GET') {
          response = await proxyReadiness()
        } else if (url.pathname === '/api/telemetry' && request.method === 'GET') {
          response = Response.json(publicSettings(settings), { headers: { 'cache-control': 'no-store' } })
        } else if (url.pathname === '/faro' && request.method === 'POST') {
          response = await forwardFaro(captured.request)
        } else {
          response = await handler.fetch(captured.request, options)
        }
      } catch (error) {
        await logEvent('unhandled_exception', 'Unhandled request exception', {
          request_id: requestId, stack: safeStack(error),
        })
        response = unexpectedErrorResponse(url.pathname)
      }
      const headers = new Headers(response.headers)
      if (!headers.has('x-request-id')) headers.set('x-request-id', requestId)
      const spanContext = span.spanContext()
      span.setAttribute('http.response.status_code', response.status)
      span.end()
      await logEvent('http_request', 'Request completed', {
        url: metadata.url, params: captured.parameters(), method: request.method, status_code: response.status,
        duration_ms: Math.round(performance.now() - start), request_id: headers.get('x-request-id'),
        trace_id: spanContext.traceId, span_id: spanContext.spanId,
      })
      return new Response(response.body, { status: response.status, headers })
    })
  },
})
