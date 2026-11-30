import handler, { createServerEntry } from '@tanstack/react-start/server-entry'
import { context, propagation, SpanKind, trace } from '@opentelemetry/api'
import { randomUUID } from 'node:crypto'
import { logEvent, redactUrl } from './infrastructure/requestLog.server'
import { proxyReadiness } from './infrastructure/statusProxy.server'

const tracer = trace.getTracer('frontend-server')
const FARO_LIMIT_BYTES = 256_000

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
    const upstream = await fetch(process.env.FARO_COLLECTOR_URL || 'http://localhost:12347/collect', {
      method: 'POST', body: Buffer.concat(chunks), signal: AbortSignal.timeout(2000),
      headers: { 'content-type': 'application/json' },
    })
    await upstream.body?.cancel()
    if (!upstream.ok) return new Response(null, { status: 503 })
    return new Response(null, { status: 204 })
  } catch {
    return new Response(null, { status: 503 })
  }
}

export default createServerEntry({
  async fetch(request, options) {
    const url = new URL(request.url)
    const metadata = redactUrl(url)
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
          response = await forwardFaro(request)
        } else {
          response = await handler.fetch(request, options)
        }
      } catch (error) {
        let stack: string[] = []
        if (error instanceof Error && error.stack) stack = error.stack.split('\n').slice(1)
        logEvent('unhandled_exception', 'Unhandled request exception', { request_id: requestId, stack })
        response = new Response('服务内部错误', { status: 500 })
      }
      const headers = new Headers(response.headers)
      if (!headers.has('x-request-id')) headers.set('x-request-id', requestId)
      const spanContext = span.spanContext()
      span.setAttribute('http.response.status_code', response.status)
      span.end()
      logEvent('http_request', 'Request completed', {
        ...metadata, method: request.method, status_code: response.status,
        duration_ms: Math.round(performance.now() - start), request_id: headers.get('x-request-id'),
        trace_id: spanContext.traceId, span_id: spanContext.spanId,
      })
      return new Response(response.body, { status: response.status, headers })
    })
  },
})
