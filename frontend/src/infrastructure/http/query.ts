function appendValue(params: URLSearchParams, key: string, value: unknown): void {
  if (value === null || value === undefined) return
  if (Array.isArray(value)) {
    for (const item of value) appendScalar(params, key, item)
    return
  }
  appendScalar(params, key, value)
}

function appendScalar(params: URLSearchParams, key: string, value: unknown): void {
  if (typeof value === 'string' || typeof value === 'boolean') {
    params.append(key, String(value))
    return
  }
  if (typeof value === 'number' && Number.isFinite(value)) {
    params.append(key, String(value))
    return
  }
  throw new TypeError('Query parameters must be finite scalar values or arrays of scalars')
}

export function serializeQuery(query: object): URLSearchParams {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) appendValue(params, key, value)
  return params
}
