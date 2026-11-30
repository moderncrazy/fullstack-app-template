import { readFileSync, existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve, isAbsolute } from 'node:path'
import { parse } from 'yaml'
import { settingsSchema, type PublicSettings, type ServerSettings } from './settings.schema.ts'

const APP_ROOT = fileURLToPath(new URL('../../../', import.meta.url))
type Environment = Readonly<Record<string, string | undefined>>
type ConfigObject = Record<string, unknown>
type Field = [string, 'string' | 'json' | 'extend']
const ENV_FIELDS: Record<string, Field> = {
  APP_NAME: ['app.name', 'string'],
  APP_ENV: ['app.environment', 'string'],
  APP_HOST: ['app.host', 'string'],
  APP_PORT: ['app.port', 'json'],
  BACKEND_URL: ['server.backend.base_url', 'string'],
  BACKEND_TIMEOUT_MS: ['server.backend.timeout_ms', 'json'],
  HTTP_TIMEOUT_MS: ['http.timeout_ms', 'json'],
  LOG_LEVEL: ['logging.level', 'string'],
  LOG_DIRECTORY: ['logging.directory', 'string'],
  LOG_FILENAME: ['logging.filename', 'string'],
  LOG_STDOUT_ENABLED: ['logging.stdout_enabled', 'json'],
  LOG_FILE_ENABLED: ['logging.file_enabled', 'json'],
  LOG_MAX_FILE_SIZE_BYTES: ['logging.max_file_size_bytes', 'json'],
  LOG_RETENTION_DAYS: ['logging.retention_days', 'json'],
  LOG_MAINTENANCE_INTERVAL_SECONDS: ['logging.maintenance_interval_seconds', 'json'],
  LOG_MAX_REQUEST_BODY_BYTES: ['logging.max_request_body_bytes', 'json'],
  LOG_SENSITIVE_FIELDS: ['logging.sensitive_fields', 'extend'],
  TELEMETRY_ENABLED: ['telemetry.enabled', 'json'],
  OTEL_SERVICE_NAME: ['telemetry.server.service_name', 'string'],
  OTEL_EXPORTER_OTLP_TRACES_ENDPOINT: ['telemetry.server.endpoint', 'string'],
  OTEL_EXPORTER_OTLP_TIMEOUT_MS: ['telemetry.server.timeout_ms', 'json'],
  OTEL_TRACE_SAMPLING_RATE: ['telemetry.server.sampling_rate', 'json'],
  FARO_SERVICE_NAME: ['telemetry.browser.service_name', 'string'],
  FARO_CAPTURE_ERRORS: ['telemetry.browser.capture_errors', 'json'],
  FARO_CAPTURE_PERFORMANCE: ['telemetry.browser.capture_performance', 'json'],
  FARO_CAPTURE_CONSOLE: ['telemetry.browser.capture_console', 'json'],
  FARO_SESSION_SAMPLING_RATE: ['telemetry.browser.session_sampling_rate', 'json'],
  FARO_COLLECTOR_URL: ['telemetry.faro.collector_url', 'string'],
  FARO_TIMEOUT_MS: ['telemetry.faro.timeout_ms', 'json'],
  FARO_MAX_PAYLOAD_BYTES: ['telemetry.faro.max_payload_bytes', 'json'],
}

function isRecord(value: unknown): value is ConfigObject {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function readDotenv(path: string): Environment {
  if (!existsSync(path)) return {}
  const values: Record<string, string> = Object.create(null)
  let contents: string
  try { contents = readFileSync(path, 'utf8') }
  catch { throw new Error('cannot read .env') }
  for (const [index, line] of contents.split(/\r?\n/).entries()) {
    if (!line.trim() || line.trimStart().startsWith('#')) continue
    const match = /^([A-Z_][A-Z0-9_]*)\s*=(.*)$/.exec(line.trim())
    if (!match) throw new Error('invalid .env assignment at line '+(index+1))
    let value = match[2].trim()
    if (value.length >= 2 && ['"', "'"].includes(value[0]) && value.at(-1) === value[0]) value = value.slice(1,-1)
    values[match[1]] = value
  }
  return values
}

function applyEnvironment(data: ConfigObject, environment: Environment) {
  for (const [name, [path, kind]] of Object.entries(ENV_FIELDS)) {
    const keys = path.split('.')
    const key = keys.pop()
    if (!key) throw new Error('invalid configuration mapping')
    let target = data
    for (const section of keys) {
      const next = target[section]
      if (!isRecord(next)) throw new Error('missing configuration section: '+path)
      target = next
    }
    const current = target[key]
    const raw = environment[name]
    if (raw === undefined) {
      if (typeof current === 'string' && /^\$\{[A-Z][A-Z0-9_]*\}$/.test(current)) target[key] = null
      continue
    }
    try {
      if (kind === 'json') target[key] = JSON.parse(raw)
      else if (kind === 'extend') {
        if (!Array.isArray(current)) throw new Error('not an array')
        target[key] = [...current, ...raw.split(',').map(function trim(value) { return value.trim() }).filter(Boolean)]
      } else target[key] = raw
    } catch {
      throw new Error('invalid configuration field: '+path)
    }
  }
}

export function loadServerSettings(options: {
  configFile?: string
  env?: Environment
  dotenvPath?: string
} = {}): ServerSettings {
  let dotenvPath = options.dotenvPath
  if (options.env === undefined && dotenvPath === undefined) dotenvPath = resolve(APP_ROOT,'.env')
  let local: Environment = {}
  if (dotenvPath !== undefined) local = readDotenv(dotenvPath)
  const environment = { ...local, ...(options.env ?? process.env) }
  let file = options.configFile ?? environment.CONFIG_FILE ?? resolve(APP_ROOT,'config/application.yaml')
  if (!isAbsolute(file)) file = resolve(APP_ROOT,file)
  let data: unknown
  try { data = parse(readFileSync(file,'utf8'), { uniqueKeys: true }) }
  catch { throw new Error('cannot read application YAML') }
  if (!isRecord(data)) throw new Error('application YAML must be a mapping')
  applyEnvironment(data, environment)
  const result = settingsSchema.safeParse(data)
  if (!result.success) {
    const fields = result.error.issues.map(function field(issue) { return issue.path.join('.') || 'root' })
    throw new Error('invalid configuration: '+fields.join(', '))
  }
  return result.data
}

type SettingsGlobal = typeof globalThis & { __fullstackServerSettings?: ServerSettings }
export function getServerSettings(): ServerSettings {
  const state: SettingsGlobal = globalThis
  if (!state.__fullstackServerSettings) state.__fullstackServerSettings = loadServerSettings()
  return state.__fullstackServerSettings
}

// Explicit allowlist: never serialize server settings themselves.
export function publicSettings(settings: ServerSettings): PublicSettings {
  return Object.freeze({
    http_timeout_ms: settings.http.timeout_ms,
    telemetry_enabled: settings.telemetry.enabled,
    browser: Object.freeze({
      service_name: settings.telemetry.browser.service_name,
      capture_errors: settings.telemetry.browser.capture_errors,
      capture_performance: settings.telemetry.browser.capture_performance,
      capture_console: settings.telemetry.browser.capture_console,
      session_sampling_rate: settings.telemetry.browser.session_sampling_rate,
    }),
  })
}

export function configureProcess(): ServerSettings {
  const settings = getServerSettings()
  process.env.HOST = settings.app.host
  process.env.PORT = String(settings.app.port)
  return settings
}
