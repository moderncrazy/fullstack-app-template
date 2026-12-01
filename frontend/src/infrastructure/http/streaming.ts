import { ApiTransportError, parseEnvelope } from './apiErrors.ts'

function streamFailure(response: Response, message: string): ApiTransportError {
  return new ApiTransportError('contract', message, response.status, response.headers.get('x-request-id'))
}

export async function verifyStreamResponse(response: Response, mediaType: string): Promise<Response> {
  if (!response.ok) {
    await parseEnvelope(response)
    throw streamFailure(response, '错误响应不符合契约')
  }
  if (response.status !== 200) throw streamFailure(response, '流式响应状态码不符合契约')
  const actual = response.headers.get('content-type')?.split(';')[0].trim().toLowerCase()
  if (actual !== mediaType.toLowerCase()) throw streamFailure(response, '响应媒体类型不符合契约')
  if (mediaType === 'text/event-stream' && !response.headers.get('cache-control')?.includes('no-cache')) {
    throw streamFailure(response, 'SSE 响应缺少 no-cache')
  }
  return response
}
