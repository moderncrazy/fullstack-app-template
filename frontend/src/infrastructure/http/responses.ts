import type { components } from '../../shared/api/generated'

export function apiError(status: number, code: number, type: string, message: string): Response {
  const body: components['schemas']['ErrorResponse'] = {
    code, data: null, error: { type }, message,
  }
  return Response.json(body, { status, headers: { 'cache-control': 'no-store' } })
}
