import { context, propagation, SpanKind, trace } from '@opentelemetry/api'
import { getServerSettings } from '../../../infrastructure/config/settings.server'
import { requestContract } from '../../../infrastructure/http/contractClient'
import { apiError } from '../../../infrastructure/http/responses'
import { PUBLIC_ERRORS } from '../../../shared/api/errors.generated'

const tracer = trace.getTracer('frontend-server')

/**
 * @flow
 *   boundary OpenTelemetry startActiveSpan
 *   step frontend.features.system.api.statusProxy.server.forward
 *     step frontend.infrastructure.config.settings.server.getServerSettings
 *     step frontend.infrastructure.http.contractClient.requestContract
 *       step frontend.infrastructure.http.client.requestHttp
 *         boundary GET /api/v1/system/status
 *   branch response_received
 *     result HTTP 200, 503 or backend error
 *   branch upstream_unavailable
 *     step frontend.infrastructure.http.responses.apiError
 *     result HTTP 502
 */
export async function proxyReadiness(): Promise<Response> {
  return tracer.startActiveSpan('GET /api/v1/system/status', { kind: SpanKind.CLIENT }, async function forward(span) {
    const headers: Record<string, string> = {}
    propagation.inject(context.active(), headers)
    try {
      const backend = getServerSettings().server.backend
      const result = await requestContract('/api/v1/system/status', 'get', { baseUrl: backend.base_url, headers, timeoutMs: backend.timeout_ms })
      span.setAttribute('http.response.status_code', result.status)
      const forwarded = new Headers({ 'cache-control': 'no-store', 'content-type': 'application/json' })
      const requestId = result.headers.get('x-request-id')
      if (requestId) forwarded.set('x-request-id', requestId)
      return new Response(await result.arrayBuffer(), { status: result.status, headers: forwarded })
    } catch {
      return apiError(PUBLIC_ERRORS.UPSTREAM_ERROR, '无法连接后端服务')
    } finally {
      span.end()
    }
  })
}


/** Machine readiness: do not create a client span or forward incoming trace context.
 * @flow
 *   step frontend.infrastructure.config.settings.server.getServerSettings
 *   step frontend.infrastructure.http.contractClient.requestContract
 *     step frontend.infrastructure.http.client.requestHttp
 *       boundary GET /ready
 *   branch available
 *     result HTTP 200
 *   branch unavailable
 *     step frontend.infrastructure.http.responses.apiError
 *     result HTTP 503
 */
export async function probeBackendReadiness(): Promise<Response> {
  const backend = getServerSettings().server.backend
  try {
    const result = await requestContract('/ready', 'get', {
      baseUrl: backend.base_url, timeoutMs: Math.min(backend.timeout_ms, 4000),
    })
    if (result.status === 200) {
      const body: unknown = await result.json()
      if (isReadyResponse(body)) {
        return Response.json(body, { headers: { 'cache-control': 'no-store' } })
      }
    } else {
      await result.body?.cancel()
    }
  } catch {
    // Dependency or contract failure is always not-ready, not a gateway error.
  }
  return apiError(PUBLIC_ERRORS.SERVICE_UNAVAILABLE, '后端服务未就绪')
}

function isReadyResponse(value: unknown): boolean {
  if (!value || typeof value !== 'object' || !('code' in value) || !('data' in value)) return false
  if (value.code !== 0 || !value.data || typeof value.data !== 'object') return false
  return 'status' in value.data && value.data.status === 'ready' &&
    'error' in value && value.error === null && 'message' in value && typeof value.message === 'string'
}
