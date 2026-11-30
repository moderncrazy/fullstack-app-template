import assert from 'node:assert/strict'
import test from 'node:test'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

test('TypeScript environment checker rejects direct and imported access', () => {
  const module = new URL('../../scripts/checks/configuration.mjs', import.meta.url).href
  const source = "process.env.TOKEN\nimport.meta.env.VITE_TOKEN\nprocess['env'].KEY\nimport { env } from 'node:process'\n"
  const command = "import { environmentViolations } from "+JSON.stringify(module)+"; console.log(JSON.stringify(environmentViolations("+JSON.stringify(source)+")))"
  const result = spawnSync(process.execPath,['--input-type=module','-e',command],{ encoding:'utf8' })
  assert.equal(result.status,0,result.stderr)
  assert.deepEqual(JSON.parse(result.stdout),[1,2,3,4])
})
