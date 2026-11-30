import { context, propagation, SpanKind, trace } from '@opentelemetry/api'
import type { components } from '../generated/api'

const tracer = trace.getTracer('frontend-server')

/**
 * @flow
 *   step frontend.infrastructure.statusProxy.server.proxyReadiness
 *     boundary GET /ready
 *   branch response_received
 *     result HTTP 200, 503 or backend error
 *   branch upstream_unavailable
 *     result HTTP 502
 */
export async function proxyReadiness(): Promise<Response> {
  return tracer.startActiveSpan('GET /ready', { kind: SpanKind.CLIENT }, async function forward(span) {
    const headers: Record<string, string> = {}
    propagation.inject(context.active(), headers)
    try {
      const base = process.env.BACKEND_URL || 'http://127.0.0.1:8000'
      const result = await fetch(new URL('/ready', base), { headers, signal: AbortSignal.timeout(4000) })
      span.setAttribute('http.response.status_code', result.status)
      const forwarded = new Headers({ 'cache-control': 'no-store', 'content-type': 'application/json' })
      const requestId = result.headers.get('x-request-id')
      if (requestId) forwarded.set('x-request-id', requestId)
      return new Response(await result.arrayBuffer(), { status: result.status, headers: forwarded })
    } catch {
      const error: components['schemas']['ErrorResponse'] = {
        code: 50201, data: null, error: { type: 'UPSTREAM_UNAVAILABLE' }, message: '无法连接后端服务',
      }
      return Response.json(error, { status: 502, headers: { 'cache-control': 'no-store' } })
    } finally {
      span.end()
    }
  })
}
