import handler, { createServerEntry } from '@tanstack/react-start/server-entry'
import { context, propagation, SpanKind, trace } from '@opentelemetry/api'
import { randomUUID } from 'node:crypto'
import { logEvent, logRequest, safeStack } from './infrastructure/logging/requestLog.server'
import { captureBody, redactUrl } from './infrastructure/logging/parameters.server'
import { requestHttp } from './infrastructure/http/client'
import { unexpectedErrorResponse } from './infrastructure/http/responses'
import { getServerSettings, publicSettings } from './infrastructure/config/settings.server'
import { proxyReadiness, probeBackendReadiness } from './features/system/index.server'

import { isProbeRequest, healthResponse, finishProbe } from './infrastructure/probes.server'
import { versionResponse } from './infrastructure/buildInfo.server'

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
   *   branch machine_probe
   *     step frontend.infrastructure.probes.server.isProbeRequest
   *     branch health
   *       step frontend.infrastructure.probes.server.healthResponse
   *       result HTTP 200
   *     branch readiness
   *       step frontend.features.system.api.statusProxy.server.probeBackendReadiness
   *         boundary GET /ready
   *       result HTTP 200 or 503
   *     step frontend.infrastructure.probes.server.finishProbe
   *       step frontend.infrastructure.logging.requestLog.server.logEvent
   *     result Probe response without regular request log or span
   *   step frontend.infrastructure.config.settings.server.getServerSettings
   *   step frontend.infrastructure.logging.parameters.server.redactUrl
   *     step frontend.infrastructure.logging.parameters.server.maskMode
   *       step frontend.infrastructure.logging.parameters.server.normalize
   *       step frontend.infrastructure.logging.parameters.server.matchesFull
   *         step frontend.infrastructure.logging.parameters.server.normalize
   *       step frontend.infrastructure.logging.parameters.server.matchesPartial
   *         step frontend.infrastructure.logging.parameters.server.normalize
   *     step frontend.infrastructure.logging.parameters.server.maskText
   *   step frontend.infrastructure.logging.parameters.server.captureBody
   *     boundary Request and TransformStream
   *   boundary OpenTelemetry server span
   *   step frontend.server.respond
   *     branch status_GET
   *       step frontend.features.system.api.statusProxy.server.proxyReadiness
   *         step frontend.features.system.api.statusProxy.server.forward
   *           step frontend.infrastructure.config.settings.server.getServerSettings
   *           step frontend.infrastructure.http.contractClient.requestContract
   *             step frontend.infrastructure.http.client.requestHttp
   *               boundary GET /api/v1/system/status
   *           branch response_received
   *             result HTTP 200, 503 or backend error
   *           branch upstream_failure
   *             step frontend.infrastructure.http.responses.apiError
   *             result HTTP 502
   *     branch version_GET
   *       step frontend.infrastructure.buildInfo.server.versionResponse
   *         step frontend.infrastructure.buildInfo.server.readBuildInfo
   *           boundary Read immutable build metadata or local package manifest
   *       result HTTP 200
   *     branch telemetry_GET
   *       step frontend.infrastructure.config.settings.server.publicSettings
   *       result telemetry configuration
   *     branch faro_POST
   *       step frontend.server.forwardFaro
   *         step frontend.infrastructure.config.settings.server.getServerSettings
   *         step frontend.server.telemetryEnabled
   *           step frontend.infrastructure.config.settings.server.getServerSettings
   *         branch disabled
   *           result HTTP 204
   *         branch missing_body
   *           result HTTP 400
   *         branch oversized
   *           result HTTP 413
   *         step frontend.infrastructure.http.client.requestHttp
   *           boundary Faro collector
   *         branch upstream_result
   *           result HTTP 204 or 503
   *     branch page_request
   *       boundary TanStack Start request handler
   *       result SSR or route HTTP response
   *     branch unexpected_error
   *       step frontend.infrastructure.logging.requestLog.server.safeStack
   *       step frontend.infrastructure.logging.requestLog.server.logEvent
   *         step frontend.infrastructure.logging.parameters.server.redactFields
   *         step frontend.infrastructure.logging.requestLog.server.emit
   *           step frontend.infrastructure.logging.requestLog.server.enqueue
   *       step frontend.infrastructure.http.responses.unexpectedErrorResponse
   *         step frontend.infrastructure.http.responses.apiError
   *       result HTTP 500 (JSON API) or SSR failure
   *     branch query_parameters
   *       step frontend.infrastructure.logging.parameters.server.queryParameters
   *       result redacted query
   *     branch telemetry_parameters
   *       step frontend.infrastructure.logging.parameters.server.telemetryParameters
   *       result omitted telemetry payload
   *     branch empty_parameters
   *       step frontend.infrastructure.logging.parameters.server.emptyParameters
   *       result empty parameters
   *     branch observed_body
   *       step frontend.infrastructure.logging.parameters.server.capturedParameters
   *         step frontend.infrastructure.logging.parameters.server.redact
   *           step frontend.infrastructure.logging.parameters.server.redactItem
   *           step frontend.infrastructure.logging.parameters.server.redactFields
   *             step frontend.infrastructure.logging.parameters.server.maskMode
   *               step frontend.infrastructure.logging.parameters.server.normalize
   *           step frontend.infrastructure.logging.parameters.server.maskText
   *       result redacted body or omission reason
   *     step frontend.infrastructure.logging.requestLog.server.logRequest
   *       step frontend.infrastructure.config.settings.server.getServerSettings
   *       step frontend.infrastructure.logging.parameters.server.redactFields
   *       step frontend.infrastructure.logging.requestLog.server.emit
   *         step frontend.infrastructure.logging.requestLog.server.enqueue
   *           step frontend.infrastructure.logging.requestLog.server.maintainAndWrite
   *             step frontend.infrastructure.config.settings.server.getServerSettings
   *             step frontend.infrastructure.logging.requestLog.server.rotate
   *               step frontend.infrastructure.config.settings.server.getServerSettings
   *               step frontend.infrastructure.logging.requestLog.server.isMissing
   *               step frontend.infrastructure.logging.requestLog.server.compress
   *                 step frontend.infrastructure.logging.requestLog.server.archive
   *                   boundary ZIP compression
   *                   step frontend.infrastructure.logging.requestLog.server.completed
   *               step frontend.infrastructure.logging.requestLog.server.ignoreMissing
   *                 step frontend.infrastructure.logging.requestLog.server.isMissing
   *             step frontend.infrastructure.logging.requestLog.server.prune
   *               step frontend.infrastructure.config.settings.server.getServerSettings
   *             boundary filesystem append
   *           step frontend.infrastructure.logging.requestLog.server.reportFailure
   *             step frontend.infrastructure.config.settings.server.getServerSettings
   *   result HTTP response and request ID
   */
  async fetch(request, options) {
    const settings = getServerSettings()
    const url = new URL(request.url)
    if (isProbeRequest(request)) {
      if (url.pathname === '/health') return finishProbe(url.pathname, healthResponse())
      return finishProbe(url.pathname, await probeBackendReadiness())
    }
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
        } else if (url.pathname === '/version' && request.method === 'GET') {
          response = versionResponse()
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
      await logRequest(metadata.url, captured.parameters(), {
        method: request.method, status_code: response.status,
        duration_ms: Math.round(performance.now() - start), request_id: headers.get('x-request-id'),
        trace_id: spanContext.traceId, span_id: spanContext.spanId,
      })
      return new Response(response.body, { status: response.status, headers })
    })
  },
})
