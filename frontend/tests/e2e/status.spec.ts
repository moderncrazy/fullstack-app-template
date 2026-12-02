import { expect, test } from '@playwright/test'

test('status page reports real readiness, a request ID and a trace header', async ({ page }) => {
  const isReady = process.env.EXPECT_DB_READY !== 'false'
  const proxyRequest = page.waitForRequest('/api/status')
  const proxyResponse = page.waitForResponse('/api/status')
  let releaseRequest: () => void = () => {}
  const gate = new Promise<void>((resolve) => { releaseRequest = resolve })
  await page.route('/api/status', async (route) => {
    await gate
    await route.continue()
  })
  await page.goto('/?token=trace-private-fixture-value')
  await expect(page.getByRole('heading', { name: '检查中' })).toBeVisible()
  releaseRequest()
  const response = await proxyResponse
  const requestId = response.headers()['x-request-id']
  expect(requestId).toBeTruthy()
  await expect(page.getByText(requestId)).toBeVisible()
  let state = '不可用'
  let status = 503
  if (isReady) {
    state = '就绪'
    status = 200
  }
  expect(response.status()).toBe(status)
  await expect(page.getByRole('heading', { name: state })).toBeVisible()
  const traceparent = await (await proxyRequest).headerValue('traceparent')
  expect(traceparent).toMatch(/^00-[a-f0-9]{32}-[a-f0-9]{16}-01$/)

  if (isReady && process.env.TRACE_EVIDENCE_ORIGIN && traceparent) {
    const [, traceId, browserId] = traceparent.split('-')
    const url = `${process.env.TRACE_EVIDENCE_ORIGIN}/traces/${traceId}`
    await expect.poll(async () => {
      const spans: Array<{ service: string; id: string; parent: string; scope: string; name: string; sensitive_marker_present: boolean }> =
        await (await fetch(url)).json()
      const browser = spans.find((span) => span.id === browserId && span.service === 'frontend-browser')
      const frontend = spans.find((span) => span.parent === browserId && span.service === 'frontend-server')
      const http = spans.find((span) => span.parent === frontend?.id && span.name === 'GET /api/v1/system/status')
      const backend = spans.find((span) => span.parent === http?.id && span.service === 'backend')
      const db = spans.find((span) => span.parent === backend?.id && span.scope.includes('psycopg'))
      return { browser: Boolean(browser), frontend: Boolean(frontend), http: Boolean(http),
        backend: Boolean(backend), db: Boolean(db), services: [...new Set(spans.map((span) => span.service))].sort(),
        sensitiveMarkerPresent: spans.some((span) => span.sensitive_marker_present) }
    }, { timeout: 20_000 }).toEqual({
      browser: true, frontend: true, http: true, backend: true, db: true,
      services: ['backend', 'frontend-browser', 'frontend-server'], sensitiveMarkerPresent: false,
    })
    console.log(`Verified browser, frontend server, FastAPI and psycopg trace ${traceId}`)
  }
})
