import type { LoggingSettings } from '../config/settings.schema.ts'

const REDACTED = '***'
// Built-in credential protection cannot be disabled or downgraded by runtime config.
const CREDENTIAL_FIELDS = [
  'password', 'passphrase', 'token', 'secret', 'api_key', 'authorization',
  'cookie', 'credential', 'private_key', 'session_id',
]

function normalize(key: string) {
  return key.toLowerCase().replaceAll(/[_-]/g, '')
}

function maskMode(key: string, settings: LoggingSettings) {
  const name = normalize(key)
  const full = [...CREDENTIAL_FIELDS, ...settings.sensitive_fields.full]
  if (full.some(function matchesFull(term) { return name.includes(normalize(term)) })) return 2
  if (settings.sensitive_fields.partial.some(function matchesPartial(term) { return name.includes(normalize(term)) })) return 1
  return 0
}

function maskText(value: string, mode: number): string {
  if (!value || !mode) return value
  if (mode === 2) return REDACTED
  const chars = Array.from(value)
  return chars.slice(0, 3).join('') + REDACTED + chars.slice(3).slice(-3).join('')
}

export function redactFields(value: object, settings: LoggingSettings, mode = 0, depth = 0): Record<string, unknown> {
  const result: Record<string, unknown> = Object.create(null)
  for (const [key, item] of Object.entries(value)) {
    result[key] = redact(item, settings, Math.max(mode, maskMode(key, settings)), depth + 1)
  }
  return result
}

export function redact(value: unknown, settings: LoggingSettings, mode = 0, depth = 0): unknown {
  if (depth > 64) return REDACTED
  if (Array.isArray(value)) {
    return value.map(function redactItem(item) { return redact(item, settings, mode, depth + 1) })
  }
  if (value !== null && typeof value === 'object') return redactFields(value, settings, mode, depth)
  if (value === null || value === undefined || !mode) return value
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') return maskText(String(value), mode)
  return REDACTED
}

export function redactUrl(url: URL, settings: LoggingSettings) {
  const params: Record<string, string[]> = Object.create(null)
  const query = new URLSearchParams()
  for (const [key, original] of url.searchParams.entries()) {
    const value = maskText(original, maskMode(key, settings))
    const values = params[key] ?? []
    values.push(value)
    params[key] = values
    query.append(key, value)
  }
  let path = url.pathname
  // Business API paths are fixed; arbitrary page paths can contain secrets.
  if (!['/', '/api/status', '/api/telemetry', '/faro', '/health', '/ready', '/version'].includes(path) &&
      !/^\/api\/v1\/[a-z0-9_/-]+$/.test(path)) path = '/[unmatched]'
  if (query.size > 0) path += '?'+query.toString()
  return { url: path, params }
}

export type Capture = {
  request: Request
  parameters: () => unknown
}

export function captureBody(request: Request, query: unknown, settings: LoggingSettings): Capture {
  if (!['POST', 'PUT', 'PATCH'].includes(request.method)) {
    return { request, parameters: function queryParameters() { return query } }
  }
  if (new URL(request.url).pathname === '/faro') {
    // Telemetry payloads are separately processed by Faro, not copied into request logs.
    return { request, parameters: function telemetryParameters() { return { query, body: { _body: '[OMITTED: telemetry]' } } } }
  }
  const mediaType = request.headers.get('content-type')?.split(';', 1)[0]?.trim().toLowerCase()
  if (mediaType !== 'application/json' || !request.body) {
    return { request, parameters: function emptyParameters() {
      return { query, body: { _body: '[OMITTED: non-JSON or empty content]' } }
    } }
  }
  let size = 0
  let complete = false
  let overflow = false
  const chunks: Uint8Array[] = []
  const observer = new TransformStream<Uint8Array, Uint8Array>({
    transform(chunk, controller) {
      size += chunk.byteLength
      if (size > settings.max_request_body_bytes) {
        overflow = true
        chunks.length = 0
      } else if (!overflow) {
        chunks.push(chunk.slice())
      }
      controller.enqueue(chunk)
    },
    flush() { complete = true },
  })
  // Observe only what the application consumes; do not clone/tee a large body.
  const init: RequestInit & { duplex: 'half' } = {
    method: request.method, headers: request.headers, body: request.body.pipeThrough(observer),
    signal: request.signal, duplex: 'half',
  }
  const observed = new Request(request.url, init)
  return { request: observed, parameters: function capturedParameters() {
    if (overflow) return { query, body: { _body: '[OMITTED: size limit]' } }
    if (!complete) return { query, body: { _body: '[OMITTED: not consumed]' } }
    if (!size) return { query, body: {} }
    try {
      return { query, body: redact(JSON.parse(Buffer.concat(chunks).toString('utf8')), settings) }
    } catch {
      return { query, body: { _body: '[OMITTED: invalid JSON]' } }
    }
  } }
}
