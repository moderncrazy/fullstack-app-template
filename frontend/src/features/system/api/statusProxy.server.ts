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
 *         boundary GET /ready
 *   branch response_received
 *     result HTTP 200, 503 or backend error
 *   branch upstream_unavailable
 *     step frontend.infrastructure.http.responses.apiError
 *     result HTTP 502
 */
export async function proxyReadiness(): Promise<Response> {
  return tracer.startActiveSpan('GET /ready', { kind: SpanKind.CLIENT }, async function forward(span) {
    const headers: Record<string, string> = {}
    propagation.inject(context.active(), headers)
    try {
      const backend = getServerSettings().server.backend
      const result = await requestContract('/ready', 'get', { baseUrl: backend.base_url, headers, timeoutMs: backend.timeout_ms })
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
