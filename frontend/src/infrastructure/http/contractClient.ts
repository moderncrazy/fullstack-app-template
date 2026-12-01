import { requestHttp } from './client.ts'
import { serializeQuery } from './query.ts'
import { ApiTransportError, parseEnvelope, transportFailure } from './apiErrors.ts'
import { serializeMultipart } from './multipart.ts'
import { verifyStreamResponse } from './streaming.ts'
import type { ApiData, ApiPath, ContractOptions, MethodFor, TransportOptions, StreamMedia } from './contractTypes'

function prepareBody(options: TransportOptions, headers: Headers): BodyInit | undefined {
  if (options.body === undefined) return undefined
  if (options.mediaType === 'multipart/form-data') {
    if (typeof options.body !== 'object' || options.body === null || Array.isArray(options.body)) {
      throw new TypeError('multipart body must be a field object')
    }
    headers.delete('content-type')
    return serializeMultipart(options.body)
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
  path: P, method: M, options: ContractOptions<NoInfer<P>, NoInfer<M>>,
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
  path: P, method: M, options: ContractOptions<NoInfer<P>, NoInfer<M>>,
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
  path: P, method: M, options: ContractOptions<NoInfer<P>, NoInfer<M>>, mediaType: StreamMedia<NoInfer<P>, NoInfer<M>>,
): Promise<Response> {
  const response = await requestContract(path, method, options)
  return verifyStreamResponse(response, mediaType)
}
