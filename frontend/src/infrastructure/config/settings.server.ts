import { readFileSync, existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve, isAbsolute } from 'node:path'
import { parse } from 'yaml'
import { isRecord, resolveDeclarations, renderExample, validationEnvironment } from './declarations.server.ts'
import { settingsSchema, type PublicSettings, type ServerSettings } from './settings.schema.ts'

const APP_ROOT = fileURLToPath(new URL('../../../', import.meta.url))
type Environment = Readonly<Record<string, string | undefined>>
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
    const key = match[1]
    if (Object.hasOwn(values,key)) throw new Error('duplicate .env assignment at line '+(index+1))
    let value = match[2].trim()
    if (value.startsWith('"')) {
      let parsed: unknown
      try { parsed = JSON.parse(value) }
      catch { throw new Error('invalid quoted .env value at line '+(index+1)) }
      if (typeof parsed !== 'string') throw new Error('invalid quoted .env value at line '+(index+1))
      value = parsed
    } else if (value.startsWith("'")) {
      if (value.length < 2 || !value.endsWith("'")) throw new Error('invalid quoted .env value at line '+(index+1))
      value = value.slice(1,-1)
    }
    values[key] = value
  }
  return values
}

function readConfiguration(file: string): Record<string, unknown> {
  let data: unknown
  try { data = parse(readFileSync(file,'utf8'), { uniqueKeys: true }) }
  catch { throw new Error('cannot read application YAML') }
  if (!isRecord(data)) throw new Error('application YAML must be a mapping')
  return data
}

export function generateEnvironmentExample(configFile = resolve(APP_ROOT,'config/application.yaml')): string {
  return renderExample(readConfiguration(configFile))
}

export function configurationValidationEnvironment(supplied: unknown): Record<string,string> {
  return validationEnvironment(readConfiguration(resolve(APP_ROOT,'config/application.yaml')), supplied)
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
  const system = options.env ?? process.env
  const environment = { ...local, ...system }
  let file = options.configFile ?? environment.CONFIG_FILE ?? resolve(APP_ROOT,'config/application.yaml')
  if (!isAbsolute(file)) file = resolve(APP_ROOT,file)
  const data = readConfiguration(file)
  resolveDeclarations(data, local, system)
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
