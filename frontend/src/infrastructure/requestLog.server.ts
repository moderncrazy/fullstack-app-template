import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, renameSync, statSync, unlinkSync, writeFileSync } from 'node:fs'
import { randomUUID } from 'node:crypto'
import { join } from 'node:path'
import { zipSync } from 'fflate'

const LOG_DIR = 'logs'
const LOG_FILE = join(LOG_DIR, 'app.log')
const MAX_BYTES = 20_000_000
const SEVEN_DAYS_MS = 7 * 24 * 60 * 60 * 1000

function rotate(now: Date, bytes: number) {
  if (existsSync(LOG_FILE)) {
    const stat = statSync(LOG_FILE)
    const utcDayChanged = stat.mtime.toISOString().slice(0, 10) !== now.toISOString().slice(0, 10)
    if (stat.size > 0 && (utcDayChanged || stat.size + bytes > MAX_BYTES)) {
      const filename = join(LOG_DIR, `app-${now.toISOString().replaceAll(':', '')}-${randomUUID()}.zip`)
      const pending = `${filename}.tmp`
      writeFileSync(pending, zipSync({ 'app.log': readFileSync(LOG_FILE) }, { level: 3 }))
      renameSync(pending, filename)
      unlinkSync(LOG_FILE)
    }
  }
  for (const filename of readdirSync(LOG_DIR)) {
    if (!filename.startsWith('app-') || !filename.endsWith('.zip')) continue
    const path = join(LOG_DIR, filename)
    if (statSync(path).mtimeMs < now.getTime() - SEVEN_DAYS_MS) unlinkSync(path)
  }
}

export function logEvent(event: string, message: string, fields: Record<string, unknown> = {}) {
  const now = new Date()
  let level = 'INFO'
  if (event === 'unhandled_exception') level = 'ERROR'
  const base = {
    timestamp: now.toISOString(), level, service: 'frontend-server',
    environment: process.env.APP_ENV || 'development',
  }
  const line = JSON.stringify({ ...base, event, message, ...fields }) + '\n'
  process.stdout.write(line)
  try {
    mkdirSync(LOG_DIR, { recursive: true })
    rotate(now, Buffer.byteLength(line))
    appendFileSync(LOG_FILE, line)
  } catch {
    process.stdout.write(JSON.stringify({
      ...base, level: 'ERROR', event: 'log_file_error', message: 'Unable to write app.log',
    }) + '\n')
  }
}

export function redactUrl(url: URL) {
  const params: Record<string, string[]> = Object.create(null)
  const query = new URLSearchParams()
  for (const key of url.searchParams.keys()) {
    const values = params[key] ?? []
    values.push('[REDACTED]')
    params[key] = values
    query.append(key, '[REDACTED]')
  }
  let path = '/[unmatched]'
  if (['/', '/api/status', '/api/telemetry', '/faro'].includes(url.pathname)) path = url.pathname
  if (query.size > 0) path += `?${query}`
  return { url: path, params }
}

export function safeStack(error: unknown): string[] {
  if (!(error instanceof Error) || !error.stack) return []
  const locations: string[] = []
  for (const frame of error.stack.split('\n').slice(1)) {
    const match = /^\s+at .*[/\\]([\w.-]+\.[cm]?[jt]sx?):(\d+):(\d+)\)?$/.exec(frame)
    if (match) locations.push(`${match[1]}:${match[2]}:${match[3]}`)
  }
  return locations
}
