import type { components } from '../../shared/api/generated'

type ErrorDetail = components['schemas']['ErrorDetail']
type FieldError = components['schemas']['FieldError']
export type TransportErrorKind = 'contract' | 'http' | 'network' | 'timeout' | 'cancelled'

export class ApiError extends Error {
  readonly httpStatus: number
  readonly code: number
  readonly detail: ErrorDetail
  readonly requestId: string | null

  constructor(httpStatus: number, code: number, detail: ErrorDetail, message: string, requestId: string | null) {
    super(message)
    this.name = 'ApiError'
    this.httpStatus = httpStatus
    this.code = code
    this.detail = detail
    this.requestId = requestId
  }
}

export class ApiTransportError extends Error {
  readonly kind: TransportErrorKind
  readonly httpStatus: number | null
  readonly requestId: string | null

  constructor(kind: TransportErrorKind, message: string, httpStatus: number | null = null, requestId: string | null = null) {
    super(message)
    this.name = 'ApiTransportError'
    this.kind = kind
    this.httpStatus = httpStatus
    this.requestId = requestId
  }
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function locationPart(value: unknown): value is string | number {
  return typeof value === 'string' || (typeof value === 'number' && Number.isInteger(value))
}

function fieldError(value: unknown): value is FieldError {
  return record(value) && Array.isArray(value.location) && value.location.every(locationPart) &&
    typeof value.code === 'string' && typeof value.message === 'string'
}

function errorDetail(value: unknown): value is ErrorDetail {
  return record(value) && typeof value.type === 'string' &&
    (value.fields === null || (Array.isArray(value.fields) && value.fields.every(fieldError)))
}

function responseError(response: Response, kind: TransportErrorKind, message: string): ApiTransportError {
  return new ApiTransportError(kind, message, response.status, response.headers.get('x-request-id'))
}

function nonStandard(response: Response): ApiTransportError {
  if (!response.ok) return responseError(response, 'http', '上游返回非标准 HTTP 响应')
  return responseError(response, 'contract', '接口返回非标准 JSON 响应')
}

async function readJson(response: Response): Promise<unknown> {
  const media = response.headers.get('content-type')?.split(';')[0].trim().toLowerCase()
  if (media !== 'application/json') throw nonStandard(response)
  try {
    const value: unknown = await response.json()
    return value
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      throw responseError(response, 'timeout', '请求超时')
    }
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw responseError(response, 'cancelled', '请求已取消')
    }
    throw nonStandard(response)
  }
}

function isEnvelope(value: unknown): value is Record<string, unknown> & { code: number; message: string } {
  return record(value) && Object.keys(value).length === 4 && 'data' in value && 'error' in value &&
    typeof value.code === 'number' && Number.isInteger(value.code) && typeof value.message === 'string'
}

export async function parseEnvelope(response: Response): Promise<unknown> {
  const value = await readJson(response)
  if (!isEnvelope(value)) throw nonStandard(response)
  if (response.ok && value.code === 0 && value.error === null) return value.data
  if (response.status >= 400 && response.status <= 599 && value.code >= 100001 && value.code <= 999999 && value.code % 1000 !== 0 && value.data === null && errorDetail(value.error)) {
    throw new ApiError(response.status, value.code, value.error, value.message, response.headers.get('x-request-id'))
  }
  throw responseError(response, 'contract', 'HTTP 状态与 API 响应结构不一致')
}

export function transportFailure(error: unknown, signal?: AbortSignal): ApiTransportError {
  if (signal?.aborted) return new ApiTransportError('cancelled', '请求已取消')
  if (error instanceof DOMException && error.name === 'TimeoutError') return new ApiTransportError('timeout', '请求超时')
  if (error instanceof DOMException && error.name === 'AbortError') return new ApiTransportError('cancelled', '请求已取消')
  return new ApiTransportError('network', '无法连接服务')
}
