import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http'
import { NodeSDK } from '@opentelemetry/sdk-node'

if (process.env.TELEMETRY_ENABLED !== 'false') {
  const sdk = new NodeSDK({
    serviceName: 'frontend-server',
    traceExporter: new OTLPTraceExporter({
      url: process.env.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT || 'http://localhost:4318/v1/traces',
      timeoutMillis: 2000,
    }),
  })
  sdk.start()
  process.once('SIGTERM', () => { void sdk.shutdown() })
}
