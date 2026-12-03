import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { z } from 'zod'
import type { components } from '../shared/api/generated'

const buildInfoSchema = z.strictObject({
  service: z.literal('frontend'),
  version: z.string().min(1),
  commit_sha: z.string().regex(/^(?:[0-9a-f]{40}|unknown)$/),
})
const manifestSchema = z.object({ version: z.string().min(1) })

function readBuildInfo(): components['schemas']['VersionData'] {
  let raw: string
  try {
    raw = readFileSync(resolve('build-info.json'), 'utf8')
  } catch (error) {
    if (!(error instanceof Error) || !('code' in error) || error.code !== 'ENOENT') throw error
    const manifest = manifestSchema.parse(JSON.parse(readFileSync(resolve('package.json'), 'utf8')))
    return { service: 'frontend', version: manifest.version, commit_sha: 'unknown' }
  }
  return buildInfoSchema.parse(JSON.parse(raw))
}

export function versionResponse(): Response {
  const body: components['schemas']['VersionResponse'] = {
    code: 0, data: readBuildInfo(), error: null, message: '成功',
  }
  return Response.json(body, { headers: { 'cache-control': 'no-store' } })
}
