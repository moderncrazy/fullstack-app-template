import { randomUUID } from 'node:crypto'
import { logEvent } from './logging/requestLog.server'
import type { components } from '../shared/api/generated'

const states = new Map<string, boolean>()

export function isProbeRequest(request: Request): boolean {
  return request.method === 'GET' && ['/health', '/ready'].includes(new URL(request.url).pathname)
}

export function healthResponse(): Response {
  const body: components['schemas']['StatusResponse'] = {
    code: 0, data: { status: 'healthy' }, error: null, message: '成功',
  }
  return Response.json(body, { headers: { 'cache-control': 'no-store' } })
}

export async function finishProbe(path: string, response: Response): Promise<Response> {
  const available = response.status === 200
  const previous = states.get(path) ?? true
  states.set(path, available)
  if (available !== previous) {
    if (available) await logEvent('probe_recovered', 'Probe recovered', { path, status_code: response.status })
    else await logEvent('probe_failed', 'Probe unavailable', { path, status_code: response.status }, 'WARNING')
  }
  const headers = new Headers(response.headers)
  headers.set('x-request-id', randomUUID())
  return new Response(response.body, { status: response.status, headers })
}
