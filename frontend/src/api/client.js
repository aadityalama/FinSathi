/**
 * FinSathi API client
 * ===================
 * Every request to the Django API goes through this file. It is the only
 * place that knows about tokens, so the rest of the app never handles them.
 *
 * Security rules this file follows:
 *  - The access token lives in a module variable (memory). It is NEVER written
 *    to localStorage or sessionStorage, so a page reload forgets it.
 *  - The refresh token is an HttpOnly cookie set by Django. JavaScript cannot
 *    read it; the browser sends it automatically because every request uses
 *    `credentials: "include"`.
 *  - Login, refresh and logout send the CSRF token in the X-CSRFToken header.
 *  - When a private request gets 401 (access token expired), we refresh the
 *    access token ONCE and retry the request ONCE. Parallel requests share a
 *    single refresh call so the refresh token is rotated only once.
 */

import { API_BASE_URL } from '../config.js'

let accessToken = null
let csrfToken = null
let csrfPromise = null
let refreshPromise = null
let sessionExpiredHandler = null

// ---------------------------------------------------------------------------
// Errors
// ---------------------------------------------------------------------------

/** An error with everything a form needs to show a helpful message. */
export class ApiError extends Error {
  constructor({ status, message, fieldErrors = {}, data = null }) {
    super(message)
    this.name = 'ApiError'
    this.status = status // 0 means the server could not be reached
    this.fieldErrors = fieldErrors // { email: "An account with this email..." }
    this.data = data
  }
}

const DEFAULT_MESSAGES = {
  0: 'Cannot reach the FinSathi server. Check your connection and that the backend is running.',
  400: 'Please check the form and try again.',
  401: 'Your session has expired. Please log in again.',
  403: 'You do not have permission to do that.',
  404: 'The requested resource was not found.',
  429: 'Too many attempts. Please wait a moment and try again.',
  500: 'Something went wrong on our side. Please try again shortly.',
}

/** Turns DRF's "Expected available in 42 seconds." into friendly text. */
export function friendlyThrottleMessage(detail) {
  const match = typeof detail === 'string' ? detail.match(/(\d+)\s*second/) : null
  if (!match) return DEFAULT_MESSAGES[429]
  const seconds = Number(match[1])
  if (seconds <= 90) {
    return `Too many attempts. Please wait ${seconds} seconds and try again.`
  }
  const minutes = Math.ceil(seconds / 60)
  return `Too many attempts. Please wait about ${minutes} minutes and try again.`
}

/**
 * Converts a DRF error response into an ApiError.
 *
 * DRF sends validation errors as { field: ["message", ...] } and general
 * errors as { detail: "message" }. Server errors (5xx) never show raw details.
 */
export function buildApiError(status, data) {
  const fieldErrors = {}
  let message = ''

  if (status < 500 && data && typeof data === 'object' && !Array.isArray(data)) {
    for (const [key, value] of Object.entries(data)) {
      const text = Array.isArray(value)
        ? value.filter((item) => typeof item === 'string').join(' ')
        : typeof value === 'string'
          ? value
          : ''
      if (!text) continue
      if (key === 'detail' || key === 'non_field_errors') {
        message = message || text
      } else {
        fieldErrors[key] = text
      }
    }
  }

  if (status === 429) {
    message = friendlyThrottleMessage(data?.detail)
  } else if (status === 403 && /csrf/i.test(message)) {
    message = 'Your security token has expired. Please refresh the page and try again.'
  } else if (status >= 500) {
    message = DEFAULT_MESSAGES[500]
  }

  if (!message) {
    message = Object.keys(fieldErrors).length
      ? 'Please correct the highlighted fields.'
      : DEFAULT_MESSAGES[status] || 'Something unexpected happened. Please try again.'
  }

  return new ApiError({ status, message, fieldErrors, data })
}

// ---------------------------------------------------------------------------
// Token helpers (memory only)
// ---------------------------------------------------------------------------

export function getAccessToken() {
  return accessToken
}

export function setAccessToken(token) {
  accessToken = token || null
}

export function clearAccessToken() {
  accessToken = null
}

/** Lets AuthContext react when the session can no longer be refreshed. */
export function setSessionExpiredHandler(handler) {
  sessionExpiredHandler = handler
  return () => {
    if (sessionExpiredHandler === handler) sessionExpiredHandler = null
  }
}

function expireSession() {
  accessToken = null
  if (sessionExpiredHandler) sessionExpiredHandler()
}

/** Only for automated tests: forget everything the client remembers. */
export function resetClientState() {
  accessToken = null
  csrfToken = null
  csrfPromise = null
  refreshPromise = null
  sessionExpiredHandler = null
}

// ---------------------------------------------------------------------------
// Low-level fetch
// ---------------------------------------------------------------------------

async function readJson(response) {
  const type = response.headers.get('content-type') || ''
  if (!type.includes('application/json')) return null
  try {
    return await response.json()
  } catch {
    return null
  }
}

async function send(path, { method = 'GET', body, headers = {} } = {}) {
  const init = {
    method,
    credentials: 'include', // send/receive the HttpOnly refresh cookie
    headers: { Accept: 'application/json', ...headers },
  }
  if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init)
  } catch {
    throw new ApiError({ status: 0, message: DEFAULT_MESSAGES[0] })
  }
  return { response, data: await readJson(response) }
}

// ---------------------------------------------------------------------------
// CSRF
// ---------------------------------------------------------------------------

/**
 * Gets a CSRF token from Django and keeps it in memory.
 * We use the JSON value because the page (port 5173) cannot read cookies
 * that belong to the API (port 8000) through document.cookie reliably.
 */
export function fetchCsrfToken({ force = false } = {}) {
  if (csrfToken && !force) return Promise.resolve(csrfToken)
  if (!csrfPromise) {
    csrfPromise = send('/auth/csrf/')
      .then(({ response, data }) => {
        if (!response.ok || !data?.csrfToken) throw buildApiError(response.status, data)
        csrfToken = data.csrfToken
        return csrfToken
      })
      .finally(() => {
        csrfPromise = null
      })
  }
  return csrfPromise
}

function isCsrfFailure(response, data) {
  return response.status === 403 && /csrf/i.test(data?.detail || '')
}

// ---------------------------------------------------------------------------
// Refresh
// ---------------------------------------------------------------------------

/**
 * Exchanges the HttpOnly refresh cookie for a new access token.
 * Django rotates the refresh cookie and blacklists the old one, so we must
 * never run two refreshes at the same time: every caller shares one promise.
 */
export function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = apiRequest('/auth/refresh/', { method: 'POST', csrf: true })
      .then((data) => {
        accessToken = data.access
        return data.access
      })
      .catch((error) => {
        if (error.status === 401) accessToken = null
        throw error
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

// ---------------------------------------------------------------------------
// Main request function
// ---------------------------------------------------------------------------

/**
 * Sends a request to the API.
 *
 * @param {string} path      e.g. "/auth/me/"
 * @param {object} options
 * @param {string} options.method  HTTP method (default GET)
 * @param {object} options.body    JSON body
 * @param {boolean} options.auth   add "Authorization: Bearer <access>" and auto-refresh on 401
 * @param {boolean} options.csrf   add the X-CSRFToken header
 */
export async function apiRequest(path, { method = 'GET', body, auth = false, csrf = false } = {}) {
  let tokenUsed = null

  const attempt = async () => {
    const headers = {}
    if (csrf) headers['X-CSRFToken'] = await fetchCsrfToken()
    tokenUsed = accessToken
    if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`
    return send(path, { method, body, headers })
  }

  let { response, data } = await attempt()

  // The CSRF token can rotate on the server. Get a fresh one and retry once.
  if (csrf && isCsrfFailure(response, data)) {
    await fetchCsrfToken({ force: true })
    ;({ response, data } = await attempt())
  }

  // Access token expired: refresh once, then retry the original request once.
  if (auth && response.status === 401) {
    const tokenAlreadyRenewed = accessToken && accessToken !== tokenUsed
    if (!tokenAlreadyRenewed) {
      try {
        await refreshAccessToken()
      } catch (error) {
        if (error.status === 401 || error.status === 403) {
          expireSession()
          throw buildApiError(401, null)
        }
        throw error // e.g. network error: keep the user signed in and show it
      }
    }
    ;({ response, data } = await attempt())
    if (response.status === 401) {
      expireSession()
    }
  }

  if (!response.ok) throw buildApiError(response.status, data)
  return data
}
