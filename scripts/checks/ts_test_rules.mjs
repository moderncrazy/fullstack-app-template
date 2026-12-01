/** Deterministic TypeScript test diagnostics; implementation follows target red tests. */
import { parseSource } from './ts_sources.mjs'

export function inspectSource(text, path = 'fixture.test.ts') {
  parseSource(path, text)
  return []
}
