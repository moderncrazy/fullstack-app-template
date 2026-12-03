import type { components } from '../../shared/api/generated'
import { PUBLIC_ERRORS } from '../../shared/api/errors.generated.ts'
import type { PublicError } from '../../shared/api/errors.generated.ts'

export function apiError(definition: PublicError, message: string): Response {
  const body: components['schemas']['ErrorResponse'] = {
    code: definition.code, data: null, error: { type: definition.type, fields: null }, message,
  }
  return Response.json(body, { status: definition.httpStatus, headers: { 'cache-control': 'no-store' } })
}

export function unexpectedErrorResponse(pathname: string): Response {
  if (pathname.startsWith('/api/') || pathname === '/version') {
    return apiError(PUBLIC_ERRORS.INTERNAL_ERROR, '服务内部错误')
  }
  return new Response('服务内部错误', { status: 500 })
}
