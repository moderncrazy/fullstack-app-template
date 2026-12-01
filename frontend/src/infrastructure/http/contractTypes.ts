import type { paths } from '../../shared/api/generated'

export type ApiPath = keyof paths
type HttpMethod = 'get' | 'post' | 'put' | 'delete'
export type MethodFor<P extends ApiPath> = {
  [M in HttpMethod]: NonNullable<paths[P][M]> extends never ? never : M
}[HttpMethod]
type Operation<P extends ApiPath, M extends MethodFor<P>> = NonNullable<paths[P][M]>

type QueryOption<O> = O extends { parameters: { query: infer Q } }
  ? { query: Q }
  : O extends { parameters: { query?: infer Q } }
    ? { query?: Q }
    : { query?: never }

type ContentOption<C> = C extends { 'application/json': infer J }
  ? { body: J; mediaType?: 'application/json' }
  : C extends { 'multipart/form-data': unknown }
    ? { body: FormData; mediaType: 'multipart/form-data' }
    : { body?: never; mediaType?: never }

type BodyOption<O> = O extends { requestBody: { content: infer C } }
  ? ContentOption<C>
  : O extends { requestBody?: { content: infer C } }
    ? ContentOption<C> | { body?: never; mediaType?: never }
    : { body?: never; mediaType?: never }

export interface TransportOptions {
  baseUrl: string | URL
  timeoutMs: number
  signal?: AbortSignal
  headers?: HeadersInit
  query?: object
  body?: unknown
  mediaType?: 'application/json' | 'multipart/form-data'
}

export type ContractOptions<P extends ApiPath, M extends MethodFor<P>> =
  TransportOptions & QueryOption<Operation<P, M>> & BodyOption<Operation<P, M>>

type DataOf<R> = R extends { content: { 'application/json': { data: infer D } } } ? D : never
type SuccessData<O> = O extends { responses: infer R }
  ? DataOf<R[Extract<keyof R, 200 | 202>]>
  : never

export type ApiData<P extends ApiPath, M extends MethodFor<P>> = SuccessData<Operation<P, M>>
