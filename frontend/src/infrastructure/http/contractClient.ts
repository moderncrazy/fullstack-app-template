import { requestHttp } from './client.ts'
import { serializeQuery } from './query.ts'
import { ApiTransportError, parseEnvelope, transportFailure } from './apiErrors.ts'
import type { ApiData, ApiPath, ContractOptions, MethodFor, TransportOptions } from './contractTypes'

function prepareBody(options: TransportOptions, headers: Headers): BodyInit | undefined {
  if (options.body === undefined) return undefined
  if (options.mediaType === 'multipart/form-data') {
    if (!(options.body instanceof FormData)) throw new TypeError('multipart body must be FormData')
    headers.delete('content-type')
    return options.body
  }
  headers.set('content-type', 'application/json')
  return JSON.stringify(options.body)
}

function requestUrl(path: string, options: TransportOptions): URL {
  const url = new URL(path, options.baseUrl)
  if (options.query) url.search = serializeQuery(options.query).toString()
  return url
}

export async function requestContract<P extends ApiPath, M extends MethodFor<P>>(
  path: P, method: M, options: ContractOptions<P, M>,
): Promise<Response> {
  const headers = new Headers(options.headers)
  const body = prepareBody(options, headers)
  const url = requestUrl(path, options)
  try {
    return await requestHttp(url, { method: method.toUpperCase(), headers, body, signal: options.signal }, options.timeoutMs)
  } catch (error) {
    throw transportFailure(error, options.signal)
  }
}

export async function callApi<P extends ApiPath, M extends MethodFor<P>>(
  path: P, method: M, options: ContractOptions<P, M>,
  decode: (value: unknown) => NoInfer<ApiData<P, M>>,
): Promise<ApiData<P, M>> {
  const response = await requestContract(path, method, options)
  const data = await parseEnvelope(response)
  try {
    return decode(data)
  } catch {
    throw new ApiTransportError('contract', '业务响应不符合契约', response.status, response.headers.get('x-request-id'))
  }
}

export async function openContractStream<P extends ApiPath, M extends MethodFor<P>>(
  path: P, method: M, options: ContractOptions<P, M>, mediaType: string,
): Promise<Response> {
  const response = await requestContract(path, method, options)
  if (!response.ok) {
    await parseEnvelope(response)
    throw new ApiTransportError('contract', '错误响应不符合契约', response.status, response.headers.get('x-request-id'))
  }
  const actual = response.headers.get('content-type')?.split(';')[0].trim()
  if (actual !== mediaType) {
    throw new ApiTransportError('contract', '响应媒体类型不符合契约', response.status, response.headers.get('x-request-id'))
  }
  return response
}
