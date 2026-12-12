import { vi } from 'vitest'

/** Builds a fake fetch Response with a JSON body. */
export function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: (name) => (name.toLowerCase() === 'content-type' ? 'application/json' : null) },
    json: async () => body,
  }
}

/**
 * Installs a fake fetch that answers by "METHOD /path/".
 * Each route is a function (init) => response, or a list used in order.
 */
export function mockFetch(routes) {
  const calls = []
  const fetchMock = vi.fn(async (url, init = {}) => {
    const path = new URL(url).pathname.replace('/api/v1', '')
    const key = `${init.method || 'GET'} ${path}`
    calls.push({ key, init })
    const route = routes[key]
    if (!route) throw new Error(`Unexpected request: ${key}`)
    const handler = Array.isArray(route) ? route.shift() : route
    if (!handler) throw new Error(`No more responses for: ${key}`)
    return handler(init)
  })
  vi.stubGlobal('fetch', fetchMock)
  return { fetchMock, calls }
}

export const TEST_USER = {
  id: 7,
  email: 'asha@example.com',
  first_name: 'Asha',
  last_name: 'Gurung',
  date_joined: '2026-12-01T10:00:00+05:45',
}
