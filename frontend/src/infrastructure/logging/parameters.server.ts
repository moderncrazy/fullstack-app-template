const REDACTED = '[REDACTED]'
const MAX_BODY_BYTES = 64 * 1024
const SENSITIVE = [
  'password', 'passphrase', 'token', 'secret', 'apikey', 'authorization',
  'cookie', 'credential', 'privatekey', 'sessionid', 'creditcard', 'passport',
  'idcard', 'ssn', 'email', 'phone',
]

function normalize(key: string) {
  return key.toLowerCase().replaceAll(/[_-]/g, '')
}

function isSensitive(key: string) {
  const name = normalize(key)
  if (SENSITIVE.some(function matches(term) { return name.includes(term) })) return true
  const additional = (process.env.LOG_SENSITIVE_FIELDS ?? '').split(',')
  return additional.some(function matches(term) {
    return Boolean(term.trim()) && normalize(term.trim()) === name
  })
}

export function redact(value: unknown, protectedValue = false, depth = 0): unknown {
  if (depth > 64) return REDACTED
  if (Array.isArray(value)) {
    return value.map(function redactItem(item) { return redact(item, protectedValue, depth + 1) })
  }
  if (value !== null && typeof value === 'object') {
    const result: Record<string, unknown> = Object.create(null)
    for (const [key, item] of Object.entries(value)) {
      result[key] = redact(item, protectedValue || isSensitive(key), depth + 1)
    }
    return result
  }
  if (protectedValue) return REDACTED
  return value
}

export function redactUrl(url: URL) {
  const params: Record<string, string[]> = Object.create(null)
  const query = new URLSearchParams()
  for (const [key, original] of url.searchParams.entries()) {
    let value = original
    if (isSensitive(key)) value = REDACTED
    const values = params[key] ?? []
    values.push(value)
    params[key] = values
    query.append(key, value)
  }
  let path = url.pathname
  // Business API paths are fixed; arbitrary page paths can contain secrets.
  if (!['/', '/api/status', '/api/telemetry', '/faro'].includes(path) &&
      !/^\/api\/v1\/[a-z0-9_/-]+$/.test(path)) path = '/[unmatched]'
  if (query.size > 0) path += '?'+query.toString()
  return { url: path, params }
}

export type Capture = {
  request: Request
  parameters: () => unknown
}

export function captureBody(request: Request, query: unknown): Capture {
  if (request.method === 'GET' || request.method === 'DELETE') {
    return { request, parameters: function parameters() { return query } }
  }
  if (new URL(request.url).pathname === '/faro') {
    // Telemetry payloads are separately processed by Faro, not copied into request logs.
    return { request, parameters: function parameters() { return { _body: '[OMITTED: telemetry]' } } }
  }
  const mediaType = request.headers.get('content-type')?.split(';', 1)[0]?.trim().toLowerCase()
  if (!['POST', 'PUT'].includes(request.method) || mediaType !== 'application/json' || !request.body) {
    return { request, parameters: function parameters() { return {} } }
  }
  let size = 0
  let complete = false
  let overflow = false
  const chunks: Uint8Array[] = []
  const observer = new TransformStream<Uint8Array, Uint8Array>({
    transform(chunk, controller) {
      size += chunk.byteLength
      if (size > MAX_BODY_BYTES) {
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
  return { request: observed, parameters: function parameters() {
    if (overflow) return { _body: '[OMITTED: size limit]' }
    if (!complete) return { _body: '[OMITTED: not consumed]' }
    if (!size) return {}
    try {
      return redact(JSON.parse(Buffer.concat(chunks).toString('utf8')))
    } catch {
      return { _body: '[OMITTED: invalid JSON]' }
    }
  } }
}
