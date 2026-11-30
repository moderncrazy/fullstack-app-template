import { publicSchema, type PublicSettings } from './settings.schema'

// A bounded bootstrap request cannot depend on its own response for a timeout.
export const BOOTSTRAP_TIMEOUT_MS = 1500
let pending: Promise<PublicSettings | null> | undefined

async function fetchPublicSettings(): Promise<PublicSettings | null> {
  try {
    const response = await fetch('/api/telemetry', { signal: AbortSignal.timeout(BOOTSTRAP_TIMEOUT_MS), cache: 'no-store' })
    if (!response.ok) return null
    const config = publicSchema.safeParse(await response.json())
    if (config.success) return config.data
  } catch {
    // A failed optional configuration request must not break the status page.
  }
  return null
}

export function getPublicSettings(): Promise<PublicSettings | null> {
  pending ??= fetchPublicSettings()
  return pending
}
