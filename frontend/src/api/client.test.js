import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { jsonResponse, mockFetch, TEST_USER } from '../test/helpers.js'
import * as auth from './auth.js'
import {
  apiRequest,
  buildApiError,
  friendlyThrottleMessage,
  getAccessToken,
  resetClientState,
  setAccessToken,
  setSessionExpiredHandler,
} from './client.js'

const csrfOk = () => jsonResponse(200, { csrfToken: 'csrf-1' })

describe('API client', () => {
  beforeEach(() => {
    resetClientState()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  it('sends credentials and the CSRF header on login, and keeps the token in memory only', async () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem')
    const { calls } = mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/login/': () => jsonResponse(200, { access: 'access-1', user: TEST_USER }),
    })

    const user = await auth.login('asha@example.com', 'secret-pass-123')

    expect(user).toEqual(TEST_USER)
    expect(getAccessToken()).toBe('access-1')
    const loginCall = calls.find((call) => call.key === 'POST /auth/login/')
    expect(loginCall.init.credentials).toBe('include')
    expect(loginCall.init.headers['X-CSRFToken']).toBe('csrf-1')
    expect(JSON.parse(loginCall.init.body)).toEqual({
      email: 'asha@example.com',
      password: 'secret-pass-123',
    })
    expect(setItem).not.toHaveBeenCalled()
    expect(window.localStorage.length).toBe(0)
    expect(window.sessionStorage.length).toBe(0)
  })

  it('adds the Bearer token to private requests', async () => {
    setAccessToken('access-1')
    const { calls } = mockFetch({ 'GET /auth/me/': () => jsonResponse(200, TEST_USER) })

    await apiRequest('/auth/me/', { auth: true })

    expect(calls[0].init.headers.Authorization).toBe('Bearer access-1')
  })

  it('refreshes once on 401 and retries the original request', async () => {
    setAccessToken('expired')
    const { calls } = mockFetch({
      'GET /auth/me/': [
        () => jsonResponse(401, { detail: 'Token is invalid or expired' }),
        (init) => {
          expect(init.headers.Authorization).toBe('Bearer fresh')
          return jsonResponse(200, TEST_USER)
        },
      ],
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'fresh' }),
    })

    const data = await apiRequest('/auth/me/', { auth: true })

    expect(data).toEqual(TEST_USER)
    expect(getAccessToken()).toBe('fresh')
    expect(calls.filter((call) => call.key === 'POST /auth/refresh/')).toHaveLength(1)
  })

  it('shares a single refresh between parallel requests', async () => {
    setAccessToken('expired')
    let releaseRefresh
    const refreshGate = new Promise((resolve) => {
      releaseRefresh = resolve
    })
    const { calls } = mockFetch({
      'GET /auth/me/': [
        () => jsonResponse(401, {}),
        () => jsonResponse(200, TEST_USER),
      ],
      'GET /dashboard/': [
        () => jsonResponse(401, {}),
        () => jsonResponse(200, { currency: 'NPR' }),
      ],
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': async () => {
        await refreshGate
        return jsonResponse(200, { access: 'fresh' })
      },
    })

    const both = Promise.all([
      apiRequest('/auth/me/', { auth: true }),
      apiRequest('/dashboard/', { auth: true }),
    ])
    await new Promise((resolve) => setTimeout(resolve, 0))
    releaseRefresh()
    const [me, dashboard] = await both

    expect(me).toEqual(TEST_USER)
    expect(dashboard).toEqual({ currency: 'NPR' })
    expect(calls.filter((call) => call.key === 'POST /auth/refresh/')).toHaveLength(1)
  })

  it('expires the session when refresh fails, without retrying forever', async () => {
    setAccessToken('expired')
    const onExpired = vi.fn()
    setSessionExpiredHandler(onExpired)
    const { calls } = mockFetch({
      'GET /auth/me/': () => jsonResponse(401, {}),
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(401, { detail: 'Refresh token is invalid or expired.' }),
    })

    await expect(apiRequest('/auth/me/', { auth: true })).rejects.toMatchObject({ status: 401 })

    expect(onExpired).toHaveBeenCalledTimes(1)
    expect(getAccessToken()).toBeNull()
    expect(calls.filter((call) => call.key === 'GET /auth/me/')).toHaveLength(1)
  })

  it('fetches a fresh CSRF token and retries once after a CSRF failure', async () => {
    const { calls } = mockFetch({
      'GET /auth/csrf/': [csrfOk, () => jsonResponse(200, { csrfToken: 'csrf-2' })],
      'POST /auth/logout/': [
        () => jsonResponse(403, { detail: 'CSRF verification failed.' }),
        (init) => {
          expect(init.headers['X-CSRFToken']).toBe('csrf-2')
          return jsonResponse(200, { detail: 'Logged out successfully.' })
        },
      ],
    })

    await auth.logout()

    expect(calls.filter((call) => call.key === 'POST /auth/logout/')).toHaveLength(2)
  })

  it('reports a friendly message when the server cannot be reached', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(apiRequest('/auth/register/', { method: 'POST', body: {} })).rejects.toMatchObject({
      status: 0,
      message: expect.stringContaining('Cannot reach the FinSathi server'),
    })
  })

  it('restoreSession returns null quietly when there is no refresh cookie', async () => {
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(401, { detail: 'Refresh token cookie is missing.' }),
    })

    await expect(auth.restoreSession()).resolves.toEqual({ user: null, error: null })
  })

  it('restoreSession returns the user when the refresh cookie is valid', async () => {
    mockFetch({
      'GET /auth/csrf/': csrfOk,
      'POST /auth/refresh/': () => jsonResponse(200, { access: 'restored' }),
      'GET /auth/me/': () => jsonResponse(200, TEST_USER),
    })

    await expect(auth.restoreSession()).resolves.toEqual({ user: TEST_USER, error: null })
    expect(getAccessToken()).toBe('restored')
  })

  it('clears the in-memory token after a password change', async () => {
    setAccessToken('access-1')
    mockFetch({
      'POST /auth/change-password/': () => jsonResponse(200, { detail: 'Password changed successfully.' }),
    })

    await auth.changePassword({ old_password: 'a', new_password: 'b', new_password_confirm: 'b' })

    expect(getAccessToken()).toBeNull()
  })
})

describe('buildApiError', () => {
  it('maps DRF field errors to form fields', () => {
    const error = buildApiError(400, {
      email: ['An account with this email already exists.'],
      password: ['This password is too short.', 'This password is too common.'],
    })
    expect(error.fieldErrors).toEqual({
      email: 'An account with this email already exists.',
      password: 'This password is too short. This password is too common.',
    })
    expect(error.message).toBe('Please correct the highlighted fields.')
  })

  it('uses the DRF detail message', () => {
    expect(buildApiError(401, { detail: 'Invalid email or password.' }).message).toBe(
      'Invalid email or password.',
    )
  })

  it('never shows raw server error details', () => {
    const error = buildApiError(500, { detail: 'Traceback (most recent call last)…' })
    expect(error.message).toBe('Something went wrong on our side. Please try again shortly.')
  })

  it('explains CSRF failures in plain language', () => {
    expect(buildApiError(403, { detail: 'CSRF verification failed.' }).message).toMatch(
      /security token has expired/,
    )
  })

  it('turns throttle details into friendly waiting times', () => {
    expect(friendlyThrottleMessage('Request was throttled. Expected available in 42 seconds.')).toBe(
      'Too many attempts. Please wait 42 seconds and try again.',
    )
    expect(friendlyThrottleMessage('Request was throttled. Expected available in 3000 seconds.')).toBe(
      'Too many attempts. Please wait about 50 minutes and try again.',
    )
  })
})
