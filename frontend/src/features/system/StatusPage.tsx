import { useEffect, useRef, useState } from 'react'
import { initializeBrowserTracing } from '../../infrastructure/faro'
import { readReadiness, type Readiness } from './readiness'

const LABELS = { loading: '检查中', ready: '就绪', failed: '不可用' }

export function StatusPage() {
  const [status, setStatus] = useState<Readiness>({ state: 'loading' })
  const active = useRef<AbortController | null>(null)

  /**
   * @flow
   *   step frontend.infrastructure.faro.initializeBrowserTracing
   *   step frontend.features.system.readiness.readReadiness
   *     boundary GET /api/status → GET /ready
   *   branch database_available
   *     result 就绪与请求 ID
   *   branch database_unavailable
   *     result 不可用与可用的请求 ID
   */
  async function refresh() {
    active.current?.abort()
    const controller = new AbortController()
    active.current = controller
    setStatus({ state: 'loading' })
    await initializeBrowserTracing()
    if (controller.signal.aborted) return
    const result = await readReadiness(controller.signal)
    if (!controller.signal.aborted) setStatus(result)
  }

  useEffect(() => {
    void refresh()
    return function cancelRefresh() { active.current?.abort() }
  }, [])

  return (
    <main>
      <h1>服务状态</h1>
      <section data-state={status.state} role="status" aria-live="polite">
        <h2>{LABELS[status.state]}</h2>
        {status.state !== 'loading' && <p>{status.message}</p>}
        {status.state !== 'loading' && status.requestId &&
          <p className="request-id">请求 ID <code>{status.requestId}</code></p>}
      </section>
      <button type="button" onClick={refresh} disabled={status.state === 'loading'}>重新检查</button>
    </main>
  )
}
