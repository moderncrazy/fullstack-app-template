import type { components } from '../../../shared/api/generated'
import { requestHttp } from '../../../infrastructure/http/client.ts'
import { ApiError, ApiTransportError, parseEnvelope } from '../../../infrastructure/http/apiErrors.ts'

type ReadyData = components['schemas']['StatusData']

export type Readiness =
  | { state: 'loading' }
  | { state: 'ready' | 'failed'; requestId: string | null; message: string }

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isReady(value: unknown): value is ReadyData {
  return isRecord(value) && value.status === 'ready'
}

function failure(error: unknown, requestId: string | null): Readiness {
  if (error instanceof ApiError) {
    return { state: 'failed', requestId: error.requestId, message: error.message }
  }
  if (error instanceof ApiTransportError) {
    return { state: 'failed', requestId: error.requestId, message: '状态服务返回了无法识别的响应' }
  }
  return { state: 'failed', requestId, message: '状态服务返回了无法识别的响应' }
}

export async function readReadiness(signal: AbortSignal, timeoutMs: number): Promise<Readiness> {
  try {
    const response = await requestHttp('/api/status', { signal, cache: 'no-store' }, timeoutMs)
    const requestId = response.headers.get('x-request-id')
    try {
      const body = await parseEnvelope(response)
      if (isReady(body)) return { state: 'ready', requestId, message: '应用和数据库均可用' }
      return { state: 'failed', requestId, message: '状态服务返回了无法识别的响应' }
    } catch (error) {
      return failure(error, requestId)
    }
  } catch {
    return { state: 'failed', requestId: null, message: '无法连接状态服务' }
  }
}
