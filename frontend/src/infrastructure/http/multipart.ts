function appendField(form: FormData, key: string, value: unknown): void {
  if (value === null || value === undefined) return
  if (value instanceof Blob) {
    form.append(key, value)
    return
  }
  if (typeof value === 'string' || typeof value === 'boolean') {
    form.append(key, String(value))
    return
  }
  if (typeof value === 'number' && Number.isFinite(value)) {
    form.append(key, String(value))
    return
  }
  throw new TypeError('Multipart fields must be scalar values or binary files')
}

export function serializeMultipart(value: object): FormData {
  const form = new FormData()
  for (const [key, field] of Object.entries(value)) {
    if (Array.isArray(field)) {
      for (const item of field) appendField(form, key, item)
    } else {
      appendField(form, key, field)
    }
  }
  return form
}
