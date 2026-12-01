import type { components } from '../../shared/api/generated'

export function apiError(status: number, code: number, type: string, message: string): Response {
  const body: components['schemas']['ErrorResponse'] = {
    code, data: null, error: { type, fields: null }, message,
  }
  return Response.json(body, { status, headers: { 'cache-control': 'no-store' } })
}

export function unexpectedErrorResponse(pathname: string): Response {
  if (pathname.startsWith('/api/')) {
    return apiError(500, 100009, 'INTERNAL_ERROR', '服务内部错误')
  }
  return new Response('服务内部错误', { status: 500 })
}
