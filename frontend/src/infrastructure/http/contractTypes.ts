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

type MultipartValue<T> = T extends readonly (infer Item)[]
  ? MultipartValue<Item>[]
  : T extends string
    ? string | Blob
    : T

type MultipartFields<S> = { [K in keyof S]: MultipartValue<S[K]> }

type ContentOption<C> = C extends { 'application/json': infer J }
  ? { body: J; mediaType?: 'application/json' }
  : C extends { 'multipart/form-data': infer F }
    ? { body: MultipartFields<F>; mediaType: 'multipart/form-data' }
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

export type OptionsFor<O> = TransportOptions & QueryOption<O> & BodyOption<O>

export type ContractOptions<P extends ApiPath, M extends MethodFor<P>> = OptionsFor<Operation<P, M>>

type DataOf<R> = R extends { content: { 'application/json': { data: infer D } } } ? D : never
type SuccessData<O> = O extends { responses: infer R }
  ? DataOf<R[Extract<keyof R, 200 | 202>]>
  : never

export type ApiData<P extends ApiPath, M extends MethodFor<P>> = SuccessData<Operation<P, M>>

type SuccessMedia<R> = R extends { content: infer C } ? Exclude<keyof C, 'application/json'> : never

export type MediaFor<O> = O extends { responses: infer R }
  ? Extract<SuccessMedia<R[Extract<keyof R, 200 | 202>]>, string>
  : never

export type StreamMedia<P extends ApiPath, M extends MethodFor<P>> = MediaFor<Operation<P, M>>
