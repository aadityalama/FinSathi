/**
 * One function per backend endpoint. Pages call these instead of fetch().
 * The endpoint contracts are documented in DEVELOPMENT_PROGRESS.md, Section 6.
 */

import {
  apiRequest,
  clearAccessToken,
  refreshAccessToken,
  setAccessToken,
} from './client.js'

/** POST /auth/register/ — creates an account. It does not log the user in. */
export function register(payload) {
  return apiRequest('/auth/register/', { method: 'POST', body: payload })
}

/** POST /auth/login/ — keeps the access token in memory and returns the user. */
export async function login(email, password) {
  const data = await apiRequest('/auth/login/', {
    method: 'POST',
    body: { email, password },
    csrf: true,
  })
  setAccessToken(data.access)
  return data.user
}

/** POST /auth/logout/ — blacklists the refresh cookie on the server. */
export async function logout() {
  try {
    await apiRequest('/auth/logout/', { method: 'POST', csrf: true })
  } finally {
    clearAccessToken()
  }
}

/** GET /auth/me/ */
export function getMe() {
  return apiRequest('/auth/me/', { auth: true })
}

/** GET /dashboard/ */
export function getDashboard() {
  return apiRequest('/dashboard/', { auth: true })
}

/** POST /auth/change-password/ — the server then logs out every device. */
export async function changePassword(payload) {
  const data = await apiRequest('/auth/change-password/', {
    method: 'POST',
    body: payload,
    auth: true,
  })
  clearAccessToken()
  return data
}

/** POST /auth/forgot-password/ — always returns the same generic message. */
export function forgotPassword(email) {
  return apiRequest('/auth/forgot-password/', { method: 'POST', body: { email } })
}

/** POST /auth/reset-password/ — the server then logs out every device. */
export async function resetPassword(payload) {
  const data = await apiRequest('/auth/reset-password/', { method: 'POST', body: payload })
  clearAccessToken()
  return data
}

let restorePromise = null

/**
 * Called once when the app loads. If the browser still has a valid refresh
 * cookie, this gets a new access token and the user's profile.
 * Resolves to { user } on success or { user: null, error } otherwise.
 */
export function restoreSession() {
  if (!restorePromise) {
    restorePromise = (async () => {
      try {
        await refreshAccessToken()
        return { user: await getMe(), error: null }
      } catch (error) {
        clearAccessToken()
        // 401 simply means "not logged in"; anything else is worth showing.
        return { user: null, error: error.status === 401 ? null : error }
      }
    })().finally(() => {
      restorePromise = null
    })
  }
  return restorePromise
}
