export async function api<T>(path: string, body?: unknown, timeout = 15000): Promise<T> {
  let response: Response
  try {
    response = await fetch('/api' + path, {
      ...(body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
      signal: AbortSignal.timeout(timeout),
    })
  } catch {
    throw new Error('The API could not be reached in time. Check the local server and refresh before retrying.')
  }
  const text = await response.text()
  let data: unknown
  try { data = text ? JSON.parse(text) : null } catch { throw new Error('The API returned an unexpected response (' + response.status + ').') }
  if (!response.ok) {
    const detail = (data as {detail?: unknown} | null)?.detail
    const message = typeof detail === 'string' ? detail : Array.isArray(detail)
      ? detail.map((item: {loc?: (string | number)[]; msg?: string}) => (item.loc?.slice(1).join('.') || 'Request') + ': ' + (item.msg || 'Invalid value')).join('; ')
      : 'Request failed (' + response.status + ')'
    throw new Error(message)
  }
  return data as T
}
