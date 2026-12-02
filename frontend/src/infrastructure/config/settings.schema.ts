import { z } from 'zod'

const text = z.string().min(1)
const positive = z.number().int().positive()
const timeout = positive.max(120000)
const rate = z.number().min(0).max(1)
const httpUrl = z.string().url().refine(function isHttp(value) {
  const parsed = new URL(value)
  return ['http:', 'https:'].includes(parsed.protocol) && !parsed.username && !parsed.password
})

export const loggingSchema = z.strictObject({
  level: z.enum(['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']),
  directory: text,
  filename: z.string().regex(/^[A-Za-z0-9_-]+\.log$/),
  stdout_enabled: z.boolean(),
  file_enabled: z.boolean(),
  max_file_size_bytes: positive.min(1024),
  retention_days: positive,
  maintenance_interval_seconds: positive,
  max_request_body_bytes: positive.max(10485760),
  sensitive_fields: z.strictObject({
    partial: z.array(z.string().trim().min(1).regex(/[^_-]/)).readonly(),
    full: z.array(z.string().trim().min(1).regex(/[^_-]/)).readonly(),
  }).readonly(),
}).refine(function hasOutput(value) {
  return value.stdout_enabled || value.file_enabled
}).readonly()

export const browserSchema = z.strictObject({
  service_name: text,
  capture_errors: z.boolean(),
  capture_performance: z.boolean(),
  capture_console: z.boolean(),
  session_sampling_rate: rate,
}).readonly()

export const settingsSchema = z.strictObject({
  app: z.strictObject({
    name: text, environment: z.enum(['development', 'test', 'production']),
    host: text, port: positive.max(65535),
  }).readonly(),
  server: z.strictObject({
    backend: z.strictObject({ base_url: httpUrl, timeout_ms: timeout }).readonly(),
  }).readonly(),
  http: z.strictObject({ timeout_ms: timeout }).readonly(),
  logging: loggingSchema,
  telemetry: z.strictObject({
    enabled: z.boolean(),
    server: z.strictObject({
      service_name: text, endpoint: httpUrl.nullable(), timeout_ms: timeout, sampling_rate: rate,
    }).readonly(),
    browser: browserSchema,
    faro: z.strictObject({
      collector_url: httpUrl.nullable(), timeout_ms: timeout, max_payload_bytes: positive.max(10485760),
    }).readonly(),
  }).readonly(),
}).refine(function hasCollector(value) {
  return !value.telemetry.enabled || Boolean(value.telemetry.server.endpoint && value.telemetry.faro.collector_url)
}).readonly()

export type ServerSettings = z.infer<typeof settingsSchema>
export type LoggingSettings = z.infer<typeof loggingSchema>

export const publicSchema = z.strictObject({
  http_timeout_ms: timeout,
  telemetry_enabled: z.boolean(),
  browser: browserSchema,
}).readonly()

export type PublicSettings = z.infer<typeof publicSchema>
