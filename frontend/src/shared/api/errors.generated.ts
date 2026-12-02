// Generated from docs/design/api/openapi.yaml. Do not edit.
export const PUBLIC_ERRORS = {
  VALIDATION_ERROR: { code: 100001, type: 'VALIDATION_ERROR', httpStatus: 422 },
  BAD_REQUEST: { code: 100002, type: 'BAD_REQUEST', httpStatus: 400 },
  UNAUTHORIZED: { code: 100003, type: 'UNAUTHORIZED', httpStatus: 401 },
  FORBIDDEN: { code: 100004, type: 'FORBIDDEN', httpStatus: 403 },
  NOT_FOUND: { code: 100005, type: 'NOT_FOUND', httpStatus: 404 },
  METHOD_NOT_ALLOWED: { code: 100006, type: 'METHOD_NOT_ALLOWED', httpStatus: 405 },
  CONFLICT: { code: 100007, type: 'CONFLICT', httpStatus: 409 },
  RATE_LIMITED: { code: 100008, type: 'RATE_LIMITED', httpStatus: 429 },
  INTERNAL_ERROR: { code: 100009, type: 'INTERNAL_ERROR', httpStatus: 500 },
  SERVICE_UNAVAILABLE: { code: 100010, type: 'SERVICE_UNAVAILABLE', httpStatus: 503 },
  UPSTREAM_ERROR: { code: 100011, type: 'UPSTREAM_ERROR', httpStatus: 502 },
  UPSTREAM_TIMEOUT: { code: 100012, type: 'UPSTREAM_TIMEOUT', httpStatus: 504 },
  PAYLOAD_TOO_LARGE: { code: 100013, type: 'PAYLOAD_TOO_LARGE', httpStatus: 413 },
  UNSUPPORTED_MEDIA_TYPE: { code: 100014, type: 'UNSUPPORTED_MEDIA_TYPE', httpStatus: 415 },
} as const

export type PublicError = typeof PUBLIC_ERRORS[keyof typeof PUBLIC_ERRORS]

export const OPERATION_ERRORS = {
  health: {
    INTERNAL_ERROR: { code: 100009, type: 'INTERNAL_ERROR', httpStatus: 500 },
  },
  ready: {
    INTERNAL_ERROR: { code: 100009, type: 'INTERNAL_ERROR', httpStatus: 500 },
    SERVICE_UNAVAILABLE: { code: 100010, type: 'SERVICE_UNAVAILABLE', httpStatus: 503 },
  },
  system_status: {
    INTERNAL_ERROR: { code: 100009, type: 'INTERNAL_ERROR', httpStatus: 500 },
    SERVICE_UNAVAILABLE: { code: 100010, type: 'SERVICE_UNAVAILABLE', httpStatus: 503 },
  },
  version: {
    INTERNAL_ERROR: { code: 100009, type: 'INTERNAL_ERROR', httpStatus: 500 },
  },
} as const
