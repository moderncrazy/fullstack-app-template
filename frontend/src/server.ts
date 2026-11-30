import handler, { createServerEntry } from '@tanstack/react-start/server-entry'
import { context, propagation, SpanKind, trace } from '@opentelemetry/api'
import { randomUUID } from 'node:crypto'
import { logEvent, safeStack, startLogMaintenance } from './infrastructure/logging/requestLog.server'
import { captureBody, redactUrl } from './infrastructure/logging/parameters.server'
import { requestHttp } from './infrastructure/http/client'
import { apiError } from './infrastructure/http/responses'
import { proxyReadiness } from './features/system/index.server'

const tracer = trace.getTracer('frontend-server')
const FARO_LIMIT_BYTES = 256_000
startLogMaintenance()

function telemetryEnabled() {
  return process.env.TELEMETRY_ENABLED !== 'false'
}

async function forwardFaro(request: Request): Promise<Response> {
  if (!telemetryEnabled()) return new Response(null, { status: 204 })
  const reader = request.body?.getReader()
  if (!reader) return new Response(null, { status: 400 })
  const chunks = []
  let bytes = 0
  while (true) {
    const chunk = await reader.read()
    if (chunk.done) break
    bytes += chunk.value.byteLength
    if (bytes > FARO_LIMIT_BYTES) {
      await reader.cancel()
      return new Response(null, { status: 413 })
    }
    chunks.push(chunk.value)
  }
  try {
    const upstream = await requestHttp(process.env.FARO_COLLECTOR_URL || 'http://localhost:12347/collect', {
      method: 'POST', body: Buffer.concat(chunks),
      headers: { 'content-type': 'application/json' },
    }, 2000)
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
   *   branch unexpected_error
   *     step frontend.infrastructure.logging.requestLog.server.safeStack
   *     step frontend.infrastructure.http.responses.apiError
   *     result HTTP 500 (JSON API) or SSR failure
   *   step frontend.infrastructure.logging.requestLog.server.logEvent
   *     step frontend.infrastructure.logging.requestLog.server.enqueue
   *       step frontend.infrastructure.logging.requestLog.server.rotate
   *         step frontend.infrastructure.logging.requestLog.server.compress
   *       step frontend.infrastructure.logging.requestLog.server.prune
   *   result HTTP response and request ID
   */
  async fetch(request, options) {
    const url = new URL(request.url)
    const metadata = redactUrl(url)
    const captured = captureBody(request, metadata.params)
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
          response = Response.json(telemetryEnabled(), { headers: { 'cache-control': 'no-store' } })
        } else if (url.pathname === '/faro' && request.method === 'POST') {
          response = await forwardFaro(captured.request)
        } else {
          response = await handler.fetch(captured.request, options)
        }
      } catch (error) {
        await logEvent('unhandled_exception', 'Unhandled request exception', {
          request_id: requestId, stack: safeStack(error),
        })
        if (url.pathname.startsWith('/api/')) {
          response = apiError(500, 50000, 'INTERNAL_ERROR', '服务内部错误')
        } else {
          response = new Response('服务内部错误', { status: 500 })
        }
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
