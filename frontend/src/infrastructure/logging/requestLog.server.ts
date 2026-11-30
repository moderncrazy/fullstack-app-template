import { appendFile, mkdir, readdir, readFile, rename, stat, unlink, writeFile, utimes } from 'node:fs/promises'
import { randomUUID } from 'node:crypto'
import { join } from 'node:path'
import { zip } from 'fflate'

const LOG_DIR = 'logs'
const LOG_FILE = join(LOG_DIR, 'app.log')
const MAX_BYTES = 20_000_000
const SEVEN_DAYS_MS = 7 * 24 * 60 * 60 * 1000
let queue = Promise.resolve()
let maintenanceStarted = false

function compress(input: Uint8Array): Promise<Uint8Array> {
  return new Promise(function archive(resolve, reject) {
    zip({ 'app.log': input }, { level: 3 }, function completed(error, result) {
      if (error) reject(error)
      else resolve(result)
    })
  })
}

async function rotate(now: Date, bytes: number) {
  let info
  try {
    info = await stat(LOG_FILE)
  } catch (error) {
    if (!isMissing(error)) throw error
  }
  if (!info || !info.size) return
  const changed = info.mtime.toISOString().slice(0, 10) !== now.toISOString().slice(0, 10)
  if (!changed && info.size + bytes <= MAX_BYTES) return
  const filename = join(LOG_DIR, 'app-'+info.mtime.toISOString().replaceAll(':', '')+'-'+randomUUID()+'.zip')
  const pending = filename+'.tmp'
  try {
    await writeFile(pending, await compress(await readFile(LOG_FILE)))
    await utimes(pending, info.mtime, info.mtime)
    await rename(pending, filename)
    await unlink(LOG_FILE)
  } finally {
    await unlink(pending).catch(ignoreMissing)
  }
}

function isMissing(error: unknown) {
  return error instanceof Error && 'code' in error && error.code === 'ENOENT'
}

function ignoreMissing(error: unknown) {
  if (!isMissing(error)) throw error
}

async function prune(now: Date) {
  for (const filename of await readdir(LOG_DIR)) {
    if (!filename.startsWith('app-') || !filename.endsWith('.zip')) continue
    const path = join(LOG_DIR, filename)
    if ((await stat(path)).mtimeMs <= now.getTime() - SEVEN_DAYS_MS) await unlink(path)
  }
}

function reportFailure() {
  process.stdout.write(JSON.stringify({
    timestamp: new Date().toISOString(), level: 'ERROR', service: 'frontend-server',
    environment: process.env.APP_ENV || 'development',
    event: 'log_file_error', message: 'Unable to maintain app.log',
  })+'\n')
}

function enqueue(line: string) {
  queue = queue.then(async function maintainAndWrite() {
    const now = new Date()
    await mkdir(LOG_DIR, { recursive: true })
    await rotate(now, Buffer.byteLength(line))
    await prune(now)
    if (line) await appendFile(LOG_FILE, line)
  }).catch(reportFailure)
  return queue
}

export function maintainLogs() {
  return enqueue('')
}

export function flushLogs() {
  return queue
}

export function startLogMaintenance() {
  if (maintenanceStarted) return
  maintenanceStarted = true
  void maintainLogs()
  setInterval(function maintain() { void maintainLogs() }, 60_000).unref()
}

export function logEvent(event: string, message: string, fields: Record<string, unknown> = {}) {
  const now = new Date()
  let level = 'INFO'
  if (event === 'unhandled_exception') level = 'ERROR'
  const line = JSON.stringify({
    timestamp: now.toISOString(), level, service: 'frontend-server',
    environment: process.env.APP_ENV || 'development', event, message, ...fields,
  })+'\n'
  process.stdout.write(line)
  return enqueue(line)
}

export function safeStack(error: unknown): string[] {
  if (!(error instanceof Error) || !error.stack) return []
  const locations: string[] = []
  for (const frame of error.stack.split('\n').slice(1)) {
    const match = /^\s+at .*[/\\]([\w.-]+\.[cm]?[jt]sx?):(\d+):(\d+)\)?$/.exec(frame)
    if (match) locations.push(match[1]+':'+match[2]+':'+match[3])
  }
  return locations
}
