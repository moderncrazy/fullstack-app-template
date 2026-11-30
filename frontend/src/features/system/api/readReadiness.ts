import type { components } from '../../../shared/api/generated'
import { requestHttp } from '../../../infrastructure/http/client.ts'

type ReadyResponse = components['schemas']['StatusResponse']
type ErrorResponse = components['schemas']['ErrorResponse']

export type Readiness =
  | { state: 'loading' }
  | { state: 'ready' | 'failed'; requestId: string | null; message: string }

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isReady(value: unknown): value is ReadyResponse {
  return isRecord(value) && value.code === 0 && value.error === null &&
    typeof value.message === 'string' && isRecord(value.data) && value.data.status === 'ready'
}

function isError(value: unknown): value is ErrorResponse {
  return isRecord(value) && typeof value.code === 'number' && value.code !== 0 &&
    value.data === null && typeof value.message === 'string' && isRecord(value.error) &&
    typeof value.error.type === 'string'
}

export async function readReadiness(signal: AbortSignal, timeoutMs: number): Promise<Readiness> {
  try {
    const response = await requestHttp('/api/status', { signal, cache: 'no-store' }, timeoutMs)
    const requestId = response.headers.get('x-request-id')
    let body: unknown
    try {
      body = await response.json()
    } catch {
      return { state: 'failed', requestId, message: '状态服务返回了无法识别的响应' }
    }
    if (response.ok && isReady(body)) {
      return { state: 'ready', requestId, message: '应用和数据库均可用' }
    }
    if (!response.ok && isError(body)) {
      return { state: 'failed', requestId, message: body.message }
    }
    return { state: 'failed', requestId, message: '状态服务返回了无法识别的响应' }
  } catch {
    return { state: 'failed', requestId: null, message: '无法连接状态服务' }
  }
}
