import { appendFile, mkdir, readdir, readFile, rename, stat, unlink, writeFile, utimes } from 'node:fs/promises'
import { randomUUID } from 'node:crypto'
import { join } from 'node:path'
import { zip } from 'fflate'

import { getServerSettings } from '../config/settings.server.ts'
import type { LoggingSettings } from '../config/settings.schema.ts'
import { redactFields } from './parameters.server.ts'

const LEVELS = ['DEBUG','INFO','WARNING','ERROR','CRITICAL']
let queue = Promise.resolve()
let maintenanceTimer: ReturnType<typeof setInterval> | undefined

function compress(input: Uint8Array, filename: string): Promise<Uint8Array> {
  return new Promise(function archive(resolve, reject) {
    zip({ [filename]: input }, { level: 3 }, function completed(error, result) {
      if (error) reject(error)
      else resolve(result)
    })
  })
}

async function rotate(now: Date, bytes: number) {
  const config = getServerSettings().logging
  const LOG_FILE = join(config.directory, config.filename)
  const LOG_DIR = config.directory
  let info
  try {
    info = await stat(LOG_FILE)
  } catch (error) {
    if (!isMissing(error)) throw error
  }
  if (!info || !info.size) return
  const changed = info.mtime.toISOString().slice(0, 10) !== now.toISOString().slice(0, 10)
  if (!changed && info.size + bytes <= config.max_file_size_bytes) return
  const filename = join(LOG_DIR, config.filename.slice(0,-4)+'-'+info.mtime.toISOString().replaceAll(':', '')+'-'+randomUUID()+'.zip')
  const pending = filename+'.tmp'
  try {
    await writeFile(pending, await compress(await readFile(LOG_FILE), config.filename))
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
  const config = getServerSettings().logging
  const LOG_DIR = config.directory
  for (const filename of await readdir(LOG_DIR)) {
    if (!filename.startsWith(config.filename.slice(0,-4)+'-') || !filename.endsWith('.zip')) continue
    const path = join(LOG_DIR, filename)
    if ((await stat(path)).mtimeMs <= now.getTime() - config.retention_days * 86400000) await unlink(path)
  }
}

function reportFailure() {
  process.stdout.write(JSON.stringify({
    timestamp: new Date().toISOString(), level: 'ERROR', service: getServerSettings().app.name,
    environment: getServerSettings().app.environment,
    event: 'log_file_error', message: 'Unable to maintain app.log',
  })+'\n')
}

function enqueue(line: string) {
  queue = queue.then(async function maintainAndWrite() {
    const now = new Date()
    const config = getServerSettings().logging
    if (!config.file_enabled) return
    const LOG_DIR = config.directory
    const LOG_FILE = join(LOG_DIR, config.filename)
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
  if (maintenanceTimer) return
  void maintainLogs()
  maintenanceTimer = setInterval(function maintain() { void maintainLogs() }, getServerSettings().logging.maintenance_interval_seconds * 1000)
  maintenanceTimer.unref()
}

export function stopLogMaintenance() {
  if (!maintenanceTimer) return
  clearInterval(maintenanceTimer)
  maintenanceTimer = undefined
}

export function logEvent(event: string, message: string, fields: Record<string, unknown> = {}, level?: LoggingSettings['level']) {
  let selected = level ?? 'INFO'
  if (!level && event === 'unhandled_exception') selected = 'ERROR'
  return emit(event, message, selected, redactFields(fields, getServerSettings().logging))
}

export function logRequest(url: string, params: unknown, fields: Record<string, unknown>) {
  // Request metadata is masked once at the HTTP boundary.
  const safe = redactFields(fields, getServerSettings().logging)
  return emit('http_request', 'Request completed', 'INFO', { ...safe, url, params })
}

function emit(event: string, message: string, level: LoggingSettings['level'], fields: Record<string, unknown>) {
  const now = new Date()
  const config = getServerSettings().logging
  if (LEVELS.indexOf(level) < LEVELS.indexOf(config.level)) return Promise.resolve()
  const line = JSON.stringify({
    timestamp: now.toISOString(), level, service: getServerSettings().app.name,
    environment: getServerSettings().app.environment, event, message, ...fields,
  })+'\n'
  if (config.stdout_enabled) process.stdout.write(line)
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
