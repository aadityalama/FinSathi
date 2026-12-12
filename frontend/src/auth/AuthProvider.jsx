import { useCallback, useEffect, useMemo, useState } from 'react'
import * as authApi from '../api/auth.js'
import { clearAccessToken, setSessionExpiredHandler } from '../api/client.js'
import { AuthContext } from './context.js'

/**
 * Holds who is signed in.
 *
 * status:
 *   "loading"        — checking the refresh cookie after a page load
 *   "authenticated"  — user is signed in
 *   "anonymous"      — nobody is signed in
 *
 * flash: a one-time message for the login page, for example
 *        "You have been logged out." or "Your session has expired."
 *
 * signOutReason: "manual" after logout / password change, so we do not send
 *        the next person back to the previous user's page; "expired" when the
 *        session ran out, so the user returns where they were after logging in.
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState('loading')
  const [flash, setFlash] = useState(null)
  const [signOutReason, setSignOutReason] = useState(null)

  // Restore the session from the HttpOnly refresh cookie on first load.
  useEffect(() => {
    let active = true
    authApi.restoreSession().then(({ user: restoredUser, error }) => {
      if (!active) return
      if (restoredUser) {
        setUser(restoredUser)
        setStatus('authenticated')
      } else {
        setStatus('anonymous')
        if (error) setFlash({ type: 'error', text: error.message })
      }
    })
    return () => {
      active = false
    }
  }, [])

  // If a refresh fails in the middle of using the app, sign out locally.
  useEffect(() => {
    return setSessionExpiredHandler(() => {
      setUser(null)
      setStatus('anonymous')
      setSignOutReason('expired')
      setFlash({ type: 'warning', text: 'Your session has expired. Please log in again.' })
    })
  }, [])

  const login = useCallback(async (email, password) => {
    const loggedInUser = await authApi.login(email, password)
    setUser(loggedInUser)
    setStatus('authenticated')
    setSignOutReason(null)
    setFlash(null)
    return loggedInUser
  }, [])

  /** Ends the session in the browser without calling the server. */
  const endSession = useCallback((message = null) => {
    clearAccessToken()
    setUser(null)
    setStatus('anonymous')
    setSignOutReason('manual')
    setFlash(message)
  }, [])

  const logout = useCallback(async () => {
    try {
      await authApi.logout()
      endSession({ type: 'success', text: 'You have been logged out securely.' })
    } catch {
      endSession({
        type: 'warning',
        text: 'You were signed out on this device, but the server could not be reached to end the session.',
      })
    }
  }, [endSession])

  const refreshUser = useCallback(async () => {
    const freshUser = await authApi.getMe()
    setUser(freshUser)
    return freshUser
  }, [])

  const clearFlash = useCallback(() => setFlash(null), [])

  const value = useMemo(
    () => ({
      user,
      status,
      isAuthenticated: status === 'authenticated',
      isLoading: status === 'loading',
      flash,
      signOutReason,
      login,
      logout,
      endSession,
      refreshUser,
      setFlash,
      clearFlash,
    }),
    [user, status, flash, signOutReason, login, logout, endSession, refreshUser, clearFlash],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
