import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { StatusPage } from '../../../../src/features/system'

vi.mock('../../../../src/infrastructure/telemetry/faro', () => ({
  initializeBrowserTracing: async () => null,
}))

test('retry replaces an unavailable service result with a fresh ready result', async () => {
  const request = vi.fn()
    .mockResolvedValueOnce(Response.json({
      code: 100010, data: null, error: { type: 'SERVICE_UNAVAILABLE', fields: null },
      message: '数据库未就绪',
    }, { status: 503, headers: { 'x-request-id': 'failed-request' } }))
    .mockResolvedValueOnce(Response.json({
      code: 0, data: { status: 'ready' }, error: null, message: '成功',
    }, { headers: { 'x-request-id': 'recovered-request' } }))
  vi.stubGlobal('fetch', request)

  render(<StatusPage />)
  await screen.findByRole('heading', { name: '不可用' })
  expect(screen.getByText('failed-request')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: '重新检查' }))

  await screen.findByRole('heading', { name: '就绪' })
  expect(screen.getByText('recovered-request')).toBeTruthy()
  expect(screen.queryByText('failed-request')).toBeNull()
})
