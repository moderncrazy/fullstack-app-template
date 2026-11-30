type ConfigObject = Record<string, unknown>
type Environment = Readonly<Record<string, string | undefined>>
type Declaration = { name: string; defaultValue: unknown; defaultText: string | undefined }
type Leaf = { parent: ConfigObject; key: string; path: string[]; value: unknown }
const PREFIX = 'CFG__'
const EXAMPLE_HEADER = '# Generated from config/application.yaml; local defaults only.\n'

export function isRecord(value: unknown): value is ConfigObject {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function parseJson(raw: string): unknown {
  const result: unknown = JSON.parse(raw)
  if (typeof result === 'number' && !Number.isFinite(result)) throw new Error('non-finite number')
  return result
}

function declaration(value: unknown): Declaration | undefined {
  if (typeof value !== 'string' || !value.includes('${')) return undefined
  const match = /^\$\{([A-Z][A-Z0-9_]*)(?::(.*))?\}$/.exec(value)
  if (!match) throw new Error('invalid configuration placeholder')
  const [, name, raw] = match
  if (name.startsWith(PREFIX) || name === 'CONFIG_FILE') throw new Error('reserved configuration variable name')
  if (raw === undefined) return { name, defaultValue: null, defaultText: undefined }
  let defaultValue: unknown
  try { defaultValue = parseJson(raw) }
  catch { throw new Error('invalid configuration placeholder default') }
  if (Array.isArray(defaultValue) || isRecord(defaultValue)) throw new Error('placeholder default must be a JSON scalar')
  if (typeof defaultValue === 'string' && (!defaultValue.trim() || /[\r\n]/.test(defaultValue) || defaultValue.includes('${'))) {
    throw new Error('placeholder string default must be nonempty and single-line')
  }
  return { name, defaultValue, defaultText: raw }
}

function assertFixedArray(value: unknown[]) {
  for (const item of value) {
    if (Array.isArray(item) || isRecord(item)) throw new Error('configuration arrays must contain scalar values')
    if (declaration(item)) throw new Error('array elements cannot declare environment variables')
  }
}

function* leaves(data: ConfigObject, path: string[] = []): Generator<Leaf> {
  for (const [key, value] of Object.entries(data)) {
    if (!/^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$/.test(key)) throw new Error('invalid configuration key')
    const current = [...path,key]
    if (isRecord(value)) yield* leaves(value,current)
    else {
      if (Array.isArray(value)) assertFixedArray(value)
      yield { parent: data, key, path: current, value }
    }
  }
}

function describe(data: ConfigObject): Map<string, Declaration> {
  const result = new Map<string, Declaration>()
  for (const leaf of leaves(data)) {
    const item = declaration(leaf.value)
    if (!item) continue
    if (result.has(item.name)) throw new Error('duplicate configuration variable: '+item.name)
    result.set(item.name,item)
  }
  return result
}

function temporaryName(path: string[]) {
  return PREFIX+path.map(function upper(key) { return key.toUpperCase() }).join('__')
}

function convert(raw: string, defaultValue: unknown, required: boolean): unknown {
  if (!raw.trim()) throw new Error('empty configuration value')
  if (required || typeof defaultValue === 'string') return raw
  if (defaultValue === null) {
    if (raw === 'null') return null
    return raw
  }
  return parseJson(raw)
}

function validateKeys(data: ConfigObject, local: Environment, system: Environment) {
  const named = describe(data)
  const paths = new Set<string>()
  for (const leaf of leaves(data)) paths.add(temporaryName(leaf.path))
  for (const key of Object.keys(local)) {
    if (!named.has(key) && !paths.has(key) && key !== 'CONFIG_FILE') {
      throw new Error('unknown local configuration variable: '+key)
    }
  }
  for (const key of Object.keys(system)) {
    if (key.startsWith(PREFIX) && !paths.has(key)) throw new Error('unknown temporary configuration path: '+key)
  }
}

function resolvedValue(leaf: Leaf, local: Environment, system: Environment): unknown {
  const item = declaration(leaf.value)
  let defaultValue = leaf.value
  let required = false
  if (item) {
    defaultValue = item.defaultValue
    required = item.defaultText === undefined
  }
  let raw: string | undefined
  const alias = temporaryName(leaf.path)
  for (const source of [local,system]) {
    if (item && source[item.name] !== undefined) raw = source[item.name]
    if (source[alias] !== undefined) raw = source[alias]
  }
  if (raw === undefined) {
    if (required) throw new Error('missing configuration variable: '+item?.name)
    return defaultValue
  }
  try { return convert(raw, defaultValue, required) }
  catch { throw new Error('invalid configuration field: '+leaf.path.join('.')) }
}

export function resolveDeclarations(data: ConfigObject, local: Environment, system: Environment) {
  validateKeys(data,local,system)
  for (const leaf of leaves(data)) {
    leaf.parent[leaf.key] = resolvedValue(leaf,local,system)
  }
}

function exampleValue(item: Declaration): string {
  if (item.defaultText === undefined) return ''
  if (typeof item.defaultValue === 'string') {
    if (/^[A-Za-z0-9_.:/@%+,\-]+$/.test(item.defaultValue)) return item.defaultValue
    return JSON.stringify(item.defaultValue)
  }
  return item.defaultText
}

export function renderExample(data: ConfigObject): string {
  let result = EXAMPLE_HEADER
  for (const item of describe(data).values()) result += item.name+'='+exampleValue(item)+'\n'
  return result
}


export function validationEnvironment(data: ConfigObject, supplied: unknown): Record<string,string> {
  const required = new Set<string>()
  for (const [name, item] of describe(data)) {
    if (item.defaultText === undefined) required.add(name)
  }
  if (!isRecord(supplied) || Object.keys(supplied).length !== required.size ||
      Object.keys(supplied).some(function unexpected(name) { return !required.has(name) })) {
    throw new Error('configuration validation fixture must match required variables: '+[...required].sort().join(', '))
  }
  const result: Record<string,string> = Object.create(null)
  for (const [name,value] of Object.entries(supplied)) {
    if (typeof value !== 'string' || !value.trim()) throw new Error('invalid configuration validation fixture: '+name)
    result[name] = value
  }
  return result
}
