export async function requestHttp(url: string | URL, options: RequestInit, timeout: number): Promise<Response> {
  const timeoutSignal = AbortSignal.timeout(timeout)
  let signal = timeoutSignal
  if (options.signal) signal = AbortSignal.any([options.signal, timeoutSignal])
  return fetch(url, { ...options, signal })
}
