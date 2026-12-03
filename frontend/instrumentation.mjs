import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http'
import { NodeSDK } from '@opentelemetry/sdk-node'
import { ParentBasedSampler, TraceIdRatioBasedSampler } from '@opentelemetry/sdk-trace-base'
import { configureProcess } from './src/infrastructure/config/settings.server.ts'

const settings = configureProcess()
if (settings.telemetry.enabled) {
  const telemetry = settings.telemetry.server
  const sdk = new NodeSDK({
    serviceName: telemetry.service_name,
    sampler: new ParentBasedSampler({ root: new TraceIdRatioBasedSampler(telemetry.sampling_rate) }),
    traceExporter: new OTLPTraceExporter({
      url: telemetry.endpoint,
      timeoutMillis: telemetry.timeout_ms,
    }),
  })
  sdk.start()
  // Nitro owns signal handling and request draining; its close hook calls this once.
  globalThis.__fullstackTraceShutdown = () => sdk.shutdown()
}
